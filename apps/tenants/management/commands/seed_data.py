"""
Popula o banco com dados fictícios realistas para demonstração.
Seguro para reexecutar — usa get_or_create onde possível.
"""
import random
import uuid
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone


CLIENTES = [
    {"full_name": "Maria Aparecida Santos",  "email": "maria.santos@email.com",   "document": "123.456.789-01", "phone": "(11) 9 8765-4321"},
    {"full_name": "João Pedro Oliveira",      "email": "joao.oliveira@email.com",  "document": "234.567.890-12", "phone": "(21) 9 7654-3210"},
    {"full_name": "Ana Carolina Lima",        "email": "ana.lima@email.com",       "document": "345.678.901-23", "phone": "(31) 9 6543-2109"},
    {"full_name": "Carlos Eduardo Pereira",   "email": "carlos.pereira@email.com", "document": "456.789.012-34", "phone": "(41) 9 5432-1098"},
    {"full_name": "Fernanda Costa Souza",     "email": "fernanda.souza@email.com", "document": "567.890.123-45", "phone": "(51) 9 4321-0987"},
]

TRACKING_CODES = [
    ("SX123456789BR", "DELIVERED"),
    ("PA987654321BR", "IN_TRANSIT"),
    ("SX111222333BR", "OUT_FOR_DELIVERY"),
    ("PA444555666BR", "POSTED"),
    ("SX777888999BR", "EXCEPTION"),
    ("PA000111222BR", "IN_TRANSIT"),
]

EVENTOS_POR_STATUS = {
    "DELIVERED": [
        ("POSTED",           "Objeto postado",                       "São Paulo / SP"),
        ("IN_TRANSIT",       "Objeto em trânsito - por favor aguarde", "Campinas / SP"),
        ("IN_TRANSIT",       "Objeto em trânsito - por favor aguarde", "Rio de Janeiro / RJ"),
        ("OUT_FOR_DELIVERY", "Objeto saiu para entrega ao destinatário", "Rio de Janeiro / RJ"),
        ("DELIVERED",        "Objeto entregue ao destinatário",       "Rio de Janeiro / RJ"),
    ],
    "IN_TRANSIT": [
        ("POSTED",       "Objeto postado",                         "Curitiba / PR"),
        ("IN_TRANSIT",   "Objeto em trânsito - por favor aguarde", "São Paulo / SP"),
        ("IN_TRANSIT",   "Objeto em trânsito - por favor aguarde", "Belo Horizonte / MG"),
    ],
    "OUT_FOR_DELIVERY": [
        ("POSTED",           "Objeto postado",                          "Fortaleza / CE"),
        ("IN_TRANSIT",       "Objeto em trânsito - por favor aguarde",  "Recife / PE"),
        ("OUT_FOR_DELIVERY", "Objeto saiu para entrega ao destinatário", "Recife / PE"),
    ],
    "POSTED": [
        ("POSTED", "Objeto postado", "Porto Alegre / RS"),
    ],
    "EXCEPTION": [
        ("POSTED",     "Objeto postado",                          "Manaus / AM"),
        ("IN_TRANSIT", "Objeto em trânsito - por favor aguarde",  "Belém / PA"),
        ("EXCEPTION",  "Endereço insuficiente — objeto aguardando retirada", "Belém / PA"),
    ],
}

ROTAS_FRETE = [
    {"origin": "01310100", "destination": "20040020", "service": "04014", "name": "SEDEX", "base": "38.50", "final": "44.28", "days": 2},
    {"origin": "01310100", "destination": "20040020", "service": "04510", "name": "PAC",   "base": "22.10", "final": "25.42", "days": 7},
    {"origin": "80010000", "destination": "01310100", "service": "04014", "name": "SEDEX", "base": "32.90", "final": "37.84", "days": 3},
    {"origin": "80010000", "destination": "01310100", "service": "04510", "name": "PAC",   "base": "18.40", "final": "21.16", "days": 8},
    {"origin": "30112000", "destination": "60140120", "service": "04014", "name": "SEDEX", "base": "44.20", "final": "50.83", "days": 4},
    {"origin": "30112000", "destination": "60140120", "service": "04510", "name": "PAC",   "base": "25.60", "final": "29.44", "days": 9},
    {"origin": "69005010", "destination": "01310100", "service": "04014", "name": "SEDEX", "base": "78.90", "final": "90.74", "days": 5},
    {"origin": "69005010", "destination": "01310100", "service": "04510", "name": "PAC",   "base": "45.30", "final": "52.10", "days": 12},
]


class Command(BaseCommand):
    help = 'Popula banco com dados fictícios para demonstração'

    def handle(self, *args, **options):
        from apps.tenants.models import Tenant
        from apps.accounts.models import User
        from apps.wallet.models import Wallet, LedgerEntry
        from apps.payments.models import PaymentOrder, WebhookEvent
        from apps.freight.models import FreightQuote, FreightMargin
        from apps.tracking.models import Shipment, TrackingEvent

        tenant = Tenant.objects.filter(is_active=True).order_by('created_at').first()
        admin = User.objects.filter(is_staff=True).first()

        self.stdout.write('Criando clientes...')
        users = []
        for data in CLIENTES:
            user, created = User.objects.get_or_create(
                email=data['email'],
                defaults={
                    'full_name': data['full_name'],
                    'document': data['document'],
                    'phone': data['phone'],
                    'tenant': tenant,
                    'is_active': True,
                },
            )
            if created:
                user.set_password('senha123')
                user.save()
                Wallet.objects.get_or_create(user=user, defaults={'tenant': tenant})
                self.stdout.write(f'  + {user.email}')
            users.append(user)

        self.stdout.write('Criando movimentações na carteira...')
        now = timezone.now()

        for user in users:
            wallet = user.wallet
            balance = Decimal('0.00')

            deposits = [
                (Decimal('500.00'), 'Depósito Pix - Cartão Nubank', -30),
                (Decimal('350.00'), 'Depósito Pix - Picpay',        -22),
                (Decimal('200.00'), 'Depósito Pix - Inter',         -15),
                (Decimal('120.00'), 'Depósito Pix - C6 Bank',        -7),
            ]
            debits = [
                (Decimal('38.50'), 'SEDEX — SP para RJ',  -28),
                (Decimal('22.10'), 'PAC — SP para MG',    -20),
                (Decimal('44.20'), 'SEDEX — MG para CE',  -12),
                (Decimal('18.40'), 'PAC — PR para SP',     -5),
            ]

            with transaction.atomic():
                # Créditos de depósito
                for amount, desc, days_ago in deposits:
                    if LedgerEntry.objects.filter(
                        wallet=wallet, amount=amount, description=desc
                    ).exists():
                        continue
                    balance += amount
                    entry = LedgerEntry(
                        wallet=wallet,
                        entry_type=LedgerEntry.EntryType.CREDIT,
                        reason=LedgerEntry.Reason.PIX_DEPOSIT,
                        amount=amount,
                        balance_after=balance,
                        description=desc,
                        reference_id=f'PIX-{uuid.uuid4().hex[:12].upper()}',
                        created_by=admin,
                    )
                    # Bypass save() para permitir created_at retroativo via bulk
                    LedgerEntry.objects.bulk_create([entry])
                    # Ajusta created_at diretamente
                    LedgerEntry.objects.filter(
                        wallet=wallet, description=desc, balance_after=balance
                    ).update(created_at=now + timedelta(days=days_ago))

                # Débitos de frete
                for amount, desc, days_ago in debits:
                    if balance < amount:
                        continue
                    if LedgerEntry.objects.filter(
                        wallet=wallet, amount=amount, description=desc
                    ).exists():
                        continue
                    balance -= amount
                    entry = LedgerEntry(
                        wallet=wallet,
                        entry_type=LedgerEntry.EntryType.DEBIT,
                        reason=LedgerEntry.Reason.FREIGHT_PAYMENT,
                        amount=amount,
                        balance_after=balance,
                        description=desc,
                        reference_id=f'FRT-{uuid.uuid4().hex[:12].upper()}',
                        created_by=admin,
                    )
                    LedgerEntry.objects.bulk_create([entry])
                    LedgerEntry.objects.filter(
                        wallet=wallet, description=desc, balance_after=balance
                    ).update(created_at=now + timedelta(days=days_ago))

                wallet.cached_balance = balance
                wallet.save(update_fields=['cached_balance', 'updated_at'])

        self.stdout.write('Criando ordens de pagamento...')
        for i, user in enumerate(users[:3]):
            wallet = user.wallet
            ext_id = f'pay_{uuid.uuid4().hex[:20]}'

            # 1 ordem PAID
            paid_at = now - timedelta(days=random.randint(5, 25))
            PaymentOrder.objects.get_or_create(
                external_id=f'seed-paid-{user.id}',
                defaults={
                    'wallet': wallet,
                    'provider': 'ASAAS',
                    'amount': Decimal(str(random.choice([150, 200, 350, 500]))),
                    'status': 'PAID',
                    'pix_qr_code': '',
                    'pix_copy_paste': f'00020126580014BR.GOV.BCB.PIX0136{uuid.uuid4()}5204000053039865802BR5913Logistica Demo6008Sao Paulo62070503***6304ABCD',
                    'expires_at': paid_at + timedelta(hours=1),
                    'paid_at': paid_at,
                },
            )

            # 1 ordem PENDING (apenas primeiro usuário)
            if i == 0:
                PaymentOrder.objects.get_or_create(
                    external_id=f'seed-pending-{user.id}',
                    defaults={
                        'wallet': wallet,
                        'provider': 'ASAAS',
                        'amount': Decimal('250.00'),
                        'status': 'PENDING',
                        'pix_qr_code': '',
                        'pix_copy_paste': f'00020126580014BR.GOV.BCB.PIX0136{uuid.uuid4()}5204000053039865802BR5913Logistica Demo6008Sao Paulo62070503***6304XYZW',
                        'expires_at': now + timedelta(hours=23),
                        'paid_at': None,
                    },
                )

            # 1 ordem EXPIRED
            PaymentOrder.objects.get_or_create(
                external_id=f'seed-expired-{user.id}',
                defaults={
                    'wallet': wallet,
                    'provider': 'ASAAS',
                    'amount': Decimal('100.00'),
                    'status': 'EXPIRED',
                    'pix_qr_code': '',
                    'pix_copy_paste': '',
                    'expires_at': now - timedelta(hours=2),
                    'paid_at': None,
                },
            )

        self.stdout.write('Criando cotações de frete...')
        # Distribui as rotas entre os usuários
        for idx, rota in enumerate(ROTAS_FRETE):
            user = users[idx % len(users)]
            days_ago = (len(ROTAS_FRETE) - idx) * 3

            quote, created = FreightQuote.objects.get_or_create(
                user=user,
                service_code=rota['service'],
                origin_zip=rota['origin'],
                destination_zip=rota['destination'],
                defaults={
                    'provider': 'CORREIOS',
                    'service_code': rota['service'],
                    'weight_kg': Decimal(str(random.choice(['0.300', '0.500', '1.000', '2.500']))),
                    'length_cm': Decimal('20.0'),
                    'width_cm': Decimal('15.0'),
                    'height_cm': Decimal('10.0'),
                    'base_price': Decimal(rota['base']),
                    'margin_applied': Decimal('15.00'),
                    'final_price': Decimal(rota['final']),
                    'estimated_days': rota['days'],
                    'expires_at': now + timedelta(days=1),
                    'raw_response': {'coProduto': rota['service'], 'pcFinal': rota['final']},
                },
            )
            if created:
                FreightQuote.objects.filter(pk=quote.pk).update(
                    created_at=now - timedelta(days=days_ago)
                )

        self.stdout.write('Criando remessas e eventos de rastreio...')
        all_users = list(users)
        for idx, (code, final_status) in enumerate(TRACKING_CODES):
            user = all_users[idx % len(all_users)]

            shipment, created = Shipment.objects.get_or_create(
                tracking_code=code,
                defaults={
                    'user': user,
                    'current_status': final_status,
                    'last_checked_at': now - timedelta(hours=random.randint(1, 48)),
                },
            )

            if not created:
                continue

            eventos = EVENTOS_POR_STATUS.get(final_status, [])
            base_dt = now - timedelta(days=random.randint(3, 20))

            for i, (status, desc, location) in enumerate(eventos):
                event_dt = base_dt + timedelta(hours=i * random.randint(12, 36))
                TrackingEvent.objects.get_or_create(
                    shipment=shipment,
                    event_datetime=event_dt,
                    status=status,
                    defaults={
                        'description': desc,
                        'location': location,
                        'raw_data': {'status': status, 'location': location},
                    },
                )

            self.stdout.write(f'  + {code} ({final_status}, {len(eventos)} eventos)')

        self.stdout.write(self.style.SUCCESS('\nSeed concluído!'))
        self.stdout.write(f'  Clientes:  {len(users)}')
        self.stdout.write(f'  Remessas:  {len(TRACKING_CODES)}')
        self.stdout.write(f'  Cotações:  {len(ROTAS_FRETE)}')
        self.stdout.write('\nSenha de todos os clientes: senha123')
