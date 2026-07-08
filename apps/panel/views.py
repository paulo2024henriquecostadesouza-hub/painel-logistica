import logging

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import FormView, TemplateView

from apps.freight.models import FreightQuote
from apps.tracking.models import Shipment
from apps.wallet.models import LedgerEntry

from .forms import (
    DepositForm,
    FreightQuoteForm,
    LoginForm,
    RegisterForm,
    ShipmentTrackForm,
)

logger = logging.getLogger(__name__)
User = get_user_model()


def _get_or_create_wallet(user):
    from apps.wallet.models import Wallet
    wallet, _ = Wallet.objects.get_or_create(
        user=user,
        defaults={'tenant': user.tenant},
    )
    return wallet


# ─────────────────── Auth ───────────────────────────────────────

class LoginView(View):
    template_name = 'panel/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('panel:dashboard')
        return render(request, self.template_name, {'form': LoginForm()})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
            )
            if user:
                login(request, user)
                return redirect(request.GET.get('next', 'panel:dashboard'))
            form.add_error(None, 'E-mail ou senha inválidos.')
        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    def post(self, request):
        logout(request)
        return redirect('panel:login')


class RegisterView(View):
    template_name = 'panel/register.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('panel:dashboard')
        return render(request, self.template_name, {'form': RegisterForm()})

    def post(self, request):
        form = RegisterForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {'form': form})

        if User.objects.filter(email=form.cleaned_data['email']).exists():
            form.add_error('email', 'Este e-mail já está cadastrado.')
            return render(request, self.template_name, {'form': form})

        from apps.tenants.models import Tenant
        from apps.wallet.models import Wallet

        tenant = Tenant.objects.filter(is_active=True).order_by('created_at').first()
        user = User.objects.create_user(
            email=form.cleaned_data['email'],
            password=form.cleaned_data['password'],
            full_name=form.cleaned_data['full_name'],
            document=form.cleaned_data.get('document', ''),
            phone=form.cleaned_data.get('phone', ''),
            tenant=tenant,
        )
        Wallet.objects.create(user=user, tenant=tenant)
        login(request, user)
        messages.success(request, f'Bem-vindo(a), {user.full_name}!')
        return redirect('panel:dashboard')


# ─────────────────── Dashboard ──────────────────────────────────

class DashboardView(LoginRequiredMixin, TemplateView):
    login_url = '/login/'
    template_name = 'panel/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        wallet = _get_or_create_wallet(self.request.user)
        ctx['wallet'] = wallet
        ctx['recent_entries'] = wallet.entries.select_related('created_by').order_by('-created_at')[:5]
        ctx['active_shipments'] = (
            Shipment.objects.filter(user=self.request.user)
            .exclude(current_status__in=[Shipment.Status.DELIVERED, Shipment.Status.RETURNED])
            .order_by('-created_at')[:3]
        )
        ctx['recent_quotes'] = (
            FreightQuote.objects.filter(user=self.request.user).order_by('-created_at')[:3]
        )
        return ctx


# ─────────────────── Wallet ─────────────────────────────────────

class WalletView(LoginRequiredMixin, TemplateView):
    login_url = '/login/'
    template_name = 'panel/wallet.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        wallet = _get_or_create_wallet(self.request.user)
        ctx['wallet'] = wallet
        # Filtro por tipo
        entry_type = self.request.GET.get('tipo')
        qs = wallet.entries.order_by('-created_at')
        if entry_type in (LedgerEntry.EntryType.CREDIT, LedgerEntry.EntryType.DEBIT):
            qs = qs.filter(entry_type=entry_type)
        ctx['entries'] = qs[:50]
        ctx['entry_type_filter'] = entry_type
        return ctx


class DepositView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'panel/deposit.html'

    def get(self, request):
        return render(request, self.template_name, {'form': DepositForm()})

    def post(self, request):
        form = DepositForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {'form': form})

        from apps.payments.services import create_pix_deposit

        try:
            order = create_pix_deposit(
                wallet=_get_or_create_wallet(request.user),
                user=request.user,
                amount=form.cleaned_data['amount'],
            )
            return render(request, self.template_name, {
                'form': form,
                'order': order,
            })
        except Exception:
            logger.exception('Falha ao criar depósito Pix para user=%s', request.user.id)
            messages.error(request, 'Erro ao gerar cobrança Pix. Tente novamente.')
            return render(request, self.template_name, {'form': form})


# ─────────────────── Frete ──────────────────────────────────────

class FreightView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'panel/freight.html'

    def _base_context(self, request):
        return {
            'recent_quotes': FreightQuote.objects.filter(
                user=request.user
            ).order_by('-created_at')[:10],
        }

    def get(self, request):
        return render(request, self.template_name, {
            'form': FreightQuoteForm(),
            **self._base_context(request),
        })

    def post(self, request):
        form = FreightQuoteForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {
                'form': form, **self._base_context(request),
            })

        from apps.freight.services import FreightService
        import httpx

        try:
            quotes = FreightService.calculate_quotes(
                user=request.user,
                **form.cleaned_data,
            )
            if not quotes:
                messages.warning(request, 'Nenhuma opção de frete disponível para este trecho.')
            return render(request, self.template_name, {
                'form': form,
                'quotes': quotes,
                **self._base_context(request),
            })
        except httpx.HTTPStatusError:
            messages.error(request, 'Erro ao consultar os Correios. Tente novamente.')
        except Exception:
            logger.exception('Erro ao calcular frete para user=%s', request.user.id)
            messages.error(request, 'Erro interno ao calcular frete.')

        return render(request, self.template_name, {'form': form, **self._base_context(request)})


# ─────────────────── Rastreio ────────────────────────────────────

class TrackingView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'panel/tracking.html'

    def get(self, request):
        return render(request, self.template_name, {
            'form': ShipmentTrackForm(),
            'shipments': Shipment.objects.filter(user=request.user).order_by('-created_at'),
        })

    def post(self, request):
        form = ShipmentTrackForm(request.POST)
        if form.is_valid():
            from apps.tracking.services import TrackingService
            from apps.tracking.tasks import update_shipment_task

            shipment = TrackingService.register_shipment(
                user=request.user,
                tracking_code=form.cleaned_data['tracking_code'],
            )
            update_shipment_task.delay(str(shipment.id))
            messages.success(request, f'Rastreio {shipment.tracking_code} adicionado!')
            return redirect('panel:tracking')

        return render(request, self.template_name, {
            'form': form,
            'shipments': Shipment.objects.filter(user=request.user).order_by('-created_at'),
        })


class ShipmentDetailView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'panel/tracking_detail.html'

    def get(self, request, pk):
        try:
            shipment = (
                Shipment.objects
                .filter(id=pk, user=request.user)
                .prefetch_related('events')
                .get()
            )
        except Shipment.DoesNotExist:
            messages.error(request, 'Remessa não encontrada.')
            return redirect('panel:tracking')

        return render(request, self.template_name, {'shipment': shipment})

    def post(self, request, pk):
        """Força atualização de rastreio."""
        try:
            shipment = Shipment.objects.get(id=pk, user=request.user)
        except Shipment.DoesNotExist:
            return redirect('panel:tracking')

        from apps.tracking.services import TrackingService
        try:
            result = TrackingService.update_shipment(str(shipment.id))
            if result['new_events']:
                messages.success(request, f'{result["new_events"]} novo(s) evento(s) encontrado(s).')
            else:
                messages.info(request, 'Nenhum evento novo no momento.')
        except Exception:
            messages.error(request, 'Erro ao consultar transportadora.')

        return redirect('panel:shipment-detail', pk=pk)
