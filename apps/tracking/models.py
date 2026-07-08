import uuid
from django.db import models


class Shipment(models.Model):
    """Remessa vinculada a um usuário e opcionalmente a uma cotação de frete."""

    class Status(models.TextChoices):
        POSTED = 'POSTED', 'Postado'
        IN_TRANSIT = 'IN_TRANSIT', 'Em Trânsito'
        OUT_FOR_DELIVERY = 'OUT_FOR_DELIVERY', 'Saiu para Entrega'
        DELIVERED = 'DELIVERED', 'Entregue'
        RETURNED = 'RETURNED', 'Devolvido'
        EXCEPTION = 'EXCEPTION', 'Exceção/Problema'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='shipments')
    tracking_code = models.CharField(max_length=30, db_index=True, verbose_name='Código de rastreio')
    freight_quote = models.ForeignKey(
        'freight.FreightQuote', null=True, blank=True, on_delete=models.SET_NULL
    )
    current_status = models.CharField(
        max_length=25, choices=Status.choices, default=Status.POSTED
    )
    last_checked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Remessa'
        verbose_name_plural = 'Remessas'
        indexes = [
            models.Index(fields=['current_status', 'last_checked_at']),
            models.Index(fields=['user', '-created_at']),
        ]

    def __str__(self):
        return f'Shipment({self.tracking_code} — {self.current_status})'


class TrackingEvent(models.Model):
    """
    Evento de rastreio imutável.
    unique_together evita duplicatas mesmo em polling consecutivo.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name='events')
    status = models.CharField(max_length=25)
    description = models.TextField()
    location = models.CharField(max_length=200, blank=True)
    event_datetime = models.DateTimeField(verbose_name='Data/hora do evento no transportador')
    created_at = models.DateTimeField(auto_now_add=True)
    raw_data = models.JSONField(default=dict)

    class Meta:
        ordering = ['-event_datetime']
        unique_together = [('shipment', 'event_datetime', 'status')]
        verbose_name = 'Evento de Rastreio'
        verbose_name_plural = 'Eventos de Rastreio'

    def __str__(self):
        return f'{self.status} @ {self.location} ({self.event_datetime:%d/%m/%Y %H:%M})'
