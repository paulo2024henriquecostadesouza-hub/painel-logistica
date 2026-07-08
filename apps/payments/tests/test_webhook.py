"""
Testes do handler de webhook Asaas.
Cobrem: idempotência, crédito correto, dupla proteção contra crédito duplicado
e tratamento de eventos desconhecidos.
"""
import pytest
from decimal import Decimal
from unittest.mock import patch
from django.utils import timezone
from datetime import timedelta

from apps.payments.models import PaymentOrder, WebhookEvent
from apps.payments.services import WebhookAlreadyProcessed, handle_asaas_webhook
from apps.wallet.models import LedgerEntry


@pytest.fixture
def order(wallet):
    """PaymentOrder pendente pronto para ser confirmado via webhook."""
    return PaymentOrder.objects.create(
        wallet=wallet,
        provider=PaymentOrder.Provider.ASAAS,
        external_id='pay_wh_test_001',
        amount=Decimal('200.00'),
        expires_at=timezone.now() + timedelta(hours=24),
    )


def _payment_received_payload(external_id: str, event_id: str) -> dict:
    return {
        'id': event_id,
        'event': 'PAYMENT_RECEIVED',
        'payment': {'id': external_id},
    }


# ──────────────────── Cenário happy-path ────────────────────────

@pytest.mark.django_db
class TestWebhookHappyPath:

    def test_credits_wallet_on_payment_received(self, wallet, order):
        payload = _payment_received_payload(order.external_id, 'evt_001')
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_001', 'PAYMENT_RECEIVED', payload)

        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('200.00')

    def test_creates_credit_ledger_entry(self, wallet, order):
        payload = _payment_received_payload(order.external_id, 'evt_002')
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_002', 'PAYMENT_RECEIVED', payload)

        entry = wallet.entries.first()
        assert entry.entry_type == LedgerEntry.EntryType.CREDIT
        assert entry.reason == LedgerEntry.Reason.PIX_DEPOSIT
        assert entry.amount == Decimal('200.00')
        assert entry.reference_id == order.external_id

    def test_marks_order_as_paid(self, wallet, order):
        payload = _payment_received_payload(order.external_id, 'evt_003')
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_003', 'PAYMENT_RECEIVED', payload)

        order.refresh_from_db()
        assert order.status == PaymentOrder.Status.PAID
        assert order.paid_at is not None

    def test_marks_webhook_event_as_processed(self, wallet, order):
        payload = _payment_received_payload(order.external_id, 'evt_004')
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_004', 'PAYMENT_RECEIVED', payload)

        event = WebhookEvent.objects.get(event_id='evt_004')
        assert event.processed is True
        assert event.processed_at is not None


# ──────────────────── Idempotência ────────────────────────────────

@pytest.mark.django_db
class TestWebhookIdempotency:

    def test_duplicate_event_raises_already_processed(self, wallet, order):
        payload = _payment_received_payload(order.external_id, 'evt_005')
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_005', 'PAYMENT_RECEIVED', payload)

        with pytest.raises(WebhookAlreadyProcessed):
            handle_asaas_webhook('evt_005', 'PAYMENT_RECEIVED', payload)

    def test_wallet_credited_only_once_on_duplicate(self, wallet, order):
        payload = _payment_received_payload(order.external_id, 'evt_006')
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_006', 'PAYMENT_RECEIVED', payload)

        try:
            handle_asaas_webhook('evt_006', 'PAYMENT_RECEIVED', payload)
        except WebhookAlreadyProcessed:
            pass

        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('200.00')
        assert wallet.entries.count() == 1


# ──────────────────── Segunda camada: order já PAID ───────────────

@pytest.mark.django_db
class TestWebhookDoublePaymentProtection:

    def test_already_paid_order_does_not_double_credit(self, wallet, order):
        # Simula estado pré-corrompido: order PAID mas WebhookEvent novo
        order.status = PaymentOrder.Status.PAID
        order.paid_at = timezone.now()
        order.save()
        wallet.cached_balance = Decimal('200.00')
        wallet.save()

        payload = _payment_received_payload(order.external_id, 'evt_007')
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_007', 'PAYMENT_RECEIVED', payload)

        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('200.00')
        assert wallet.entries.count() == 0  # nenhuma nova entrada criada


# ──────────────────── Eventos ignorados ───────────────────────────

@pytest.mark.django_db
class TestWebhookUnknownEvents:

    def test_unknown_event_type_does_not_credit(self, wallet):
        payload = {'id': 'evt_008', 'event': 'PAYMENT_CREATED'}
        handle_asaas_webhook('evt_008', 'PAYMENT_CREATED', payload)

        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('0.00')

    def test_unknown_event_still_marked_processed(self, wallet):
        payload = {'id': 'evt_009', 'event': 'PAYMENT_OVERDUE'}
        handle_asaas_webhook('evt_009', 'PAYMENT_OVERDUE', payload)

        event = WebhookEvent.objects.get(event_id='evt_009')
        assert event.processed is True

    def test_nonexistent_payment_id_does_not_raise(self, wallet):
        payload = {
            'id': 'evt_010',
            'event': 'PAYMENT_RECEIVED',
            'payment': {'id': 'pay_que_nao_existe'},
        }
        # Não deve levantar exceção — apenas loga warning e marca como processed
        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            handle_asaas_webhook('evt_010', 'PAYMENT_RECEIVED', payload)

        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('0.00')


# ──────────────────── Assinatura do webhook ──────────────────────

@pytest.mark.django_db
class TestWebhookSignatureValidation:

    def test_invalid_signature_returns_401(self, client):
        response = client.post(
            '/api/payments/webhooks/asaas/',
            data={'id': 'evt_x', 'event': 'PAYMENT_RECEIVED'},
            content_type='application/json',
        )
        assert response.status_code == 401

    def test_valid_signature_returns_200(self, client, wallet, order, settings):
        settings.ASAAS_WEBHOOK_TOKEN = 'token-secreto'
        payload = _payment_received_payload(order.external_id, 'evt_011')

        with patch('apps.wallet.tasks.notify_deposit_confirmed.delay'):
            response = client.post(
                '/api/payments/webhooks/asaas/',
                data=payload,
                content_type='application/json',
                HTTP_ASAAS_ACCESS_TOKEN='token-secreto',
            )

        assert response.status_code == 200
