import uuid
from django.db import models


class PaymentOrder(models.Model):
    """Ordem de pagamento gerada para o cliente (ex: cobrança PIX no Asaas)."""

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pendente'
        PAID = 'PAID', 'Pago'
        CANCELLED = 'CANCELLED', 'Cancelado'
        EXPIRED = 'EXPIRED', 'Expirado'

    class Provider(models.TextChoices):
        ASAAS = 'ASAAS', 'Asaas'
        MERCADOPAGO = 'MERCADOPAGO', 'Mercado Pago'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(
        'wallet.Wallet', on_delete=models.PROTECT, related_name='payment_orders'
    )
    provider = models.CharField(max_length=20, choices=Provider.choices)
    external_id = models.CharField(max_length=120, unique=True, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    pix_qr_code = models.TextField(blank=True)
    pix_copy_paste = models.TextField(blank=True)
    expires_at = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Ordem de Pagamento'
        verbose_name_plural = 'Ordens de Pagamento'
        indexes = [
            models.Index(fields=['status', 'expires_at']),
            models.Index(fields=['wallet', '-created_at']),
        ]

    def __str__(self):
        return f'Order({self.provider} R${self.amount} {self.status})'


class WebhookEvent(models.Model):
    """
    Tabela de idempotência para eventos recebidos dos gateways.
    unique_together (provider, event_id) garante no banco que o mesmo
    evento nunca será processado duas vezes, mesmo sob carga concorrente.
    """
    event_id = models.CharField(max_length=120)
    provider = models.CharField(max_length=20)
    event_type = models.CharField(max_length=60)
    payload = models.JSONField()
    processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    error_log = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('provider', 'event_id')]
        verbose_name = 'Evento de Webhook'
        verbose_name_plural = 'Eventos de Webhook'
        indexes = [
            models.Index(fields=['provider', 'processed']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return f'Webhook({self.provider} {self.event_type} processed={self.processed})'
