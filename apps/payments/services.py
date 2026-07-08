"""
Serviços de pagamento:
  - create_pix_deposit: cria PaymentOrder e cobrança no gateway
  - handle_asaas_webhook: processa eventos do Asaas com idempotência
"""
import logging
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import PaymentOrder, WebhookEvent

logger = logging.getLogger(__name__)


class WebhookAlreadyProcessed(Exception):
    pass


def create_pix_deposit(wallet, user, amount: Decimal) -> PaymentOrder:
    """
    Cria uma cobrança PIX via Asaas e persiste o PaymentOrder.
    Não credita saldo — isso acontece apenas após confirmação via webhook.
    """
    from .providers.asaas import AsaasProvider

    provider = AsaasProvider()
    due_date = (timezone.now() + timezone.timedelta(hours=24)).date()

    pix_data = provider.create_pix_charge(
        customer_name=user.full_name,
        customer_email=user.email,
        customer_cpf=user.document,
        amount=amount,
        description=f'Recarga de saldo — {user.email}',
        due_date=due_date,
    )

    order = PaymentOrder.objects.create(
        wallet=wallet,
        provider=PaymentOrder.Provider.ASAAS,
        external_id=pix_data['id'],
        amount=amount,
        pix_qr_code=pix_data.get('qr_code', ''),
        pix_copy_paste=pix_data.get('copy_paste', ''),
        expires_at=timezone.now() + timezone.timedelta(hours=24),
    )
    logger.info('PaymentOrder criado: %s para wallet=%s amount=%s', order.id, wallet.id, amount)
    return order


def handle_asaas_webhook(event_id: str, event_type: str, payload: dict) -> None:
    """
    Processa evento do Asaas com garantia de idempotência.

    Fluxo:
      1. get_or_create WebhookEvent pelo (provider, event_id) — unique no banco
      2. Se já processado: levanta WebhookAlreadyProcessed (caller retorna 200)
      3. Processa o evento dentro de transação atômica
      4. Marca WebhookEvent como processed=True
    """
    webhook_event, created = WebhookEvent.objects.get_or_create(
        provider='ASAAS',
        event_id=event_id,
        defaults={
            'event_type': event_type,
            'payload': payload,
            'processed': False,
        },
    )

    if not created and webhook_event.processed:
        raise WebhookAlreadyProcessed(f'Evento {event_id} já processado.')

    try:
        if event_type == 'PAYMENT_RECEIVED':
            _process_payment_received(payload, webhook_event)
        else:
            logger.info('Asaas webhook evento ignorado: %s', event_type)

        webhook_event.processed = True
        webhook_event.processed_at = timezone.now()
        webhook_event.save(update_fields=['processed', 'processed_at'])

    except WebhookAlreadyProcessed:
        raise
    except Exception as exc:
        webhook_event.error_log = str(exc)
        webhook_event.save(update_fields=['error_log'])
        raise


@transaction.atomic
def _process_payment_received(payload: dict, webhook_event: WebhookEvent) -> None:
    """
    Confirma pagamento e credita saldo na carteira.
    Roda dentro de transaction.atomic com select_for_update no PaymentOrder.
    """
    from apps.wallet.models import LedgerEntry
    from apps.wallet.services import WalletService
    from apps.wallet.tasks import notify_deposit_confirmed

    # Extrai ID externo do pagamento do payload do Asaas
    external_id = (
        payload.get('payment', {}).get('id')
        or payload.get('id', '')
    )

    try:
        order = PaymentOrder.objects.select_for_update().get(external_id=external_id)
    except PaymentOrder.DoesNotExist:
        logger.warning('PaymentOrder não encontrado para external_id=%s', external_id)
        return

    # Segunda camada de proteção contra duplo crédito
    if order.status == PaymentOrder.Status.PAID:
        logger.warning('PaymentOrder %s já estava PAID — idempotência garantida.', order.id)
        return

    order.status = PaymentOrder.Status.PAID
    order.paid_at = timezone.now()
    order.save(update_fields=['status', 'paid_at', 'updated_at'])

    WalletService.credit(
        wallet_id=str(order.wallet_id),
        amount=order.amount,
        reason=LedgerEntry.Reason.PIX_DEPOSIT,
        reference_id=order.external_id,
        description=f'Depósito Pix via Asaas — {order.external_id}',
        metadata={
            'webhook_event_id': str(webhook_event.id),
            'provider': 'ASAAS',
            'payment_id': external_id,
        },
    )

    # Dispara notificação após commit — transaction.on_commit garante que
    # o task só roda depois que o crédito estiver persistido no banco
    transaction.on_commit(
        lambda: notify_deposit_confirmed.delay(
            str(order.wallet.user_id),
            str(order.amount),
        )
    )

    logger.info(
        'Depósito confirmado: order=%s wallet=%s amount=%s',
        order.id, order.wallet_id, order.amount,
    )
