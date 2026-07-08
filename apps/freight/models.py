import uuid
from decimal import Decimal
from django.db import models


class FreightMargin(models.Model):
    """
    Configuração de margem de lucro no frete.
    Prioridade: regra específica por usuário > regra global do tenant.
    user=NULL significa regra global para o tenant.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='freight_margins')
    user = models.ForeignKey(
        'accounts.User',
        null=True, blank=True,
        on_delete=models.CASCADE,
        related_name='freight_margins',
        help_text='Deixar vazio para regra global do tenant.',
    )
    markup_percent = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal('0.00'),
        help_text='Ex: 15.00 = 15% sobre o preço base',
    )
    markup_fixed = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        help_text='Valor fixo adicional em reais',
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('tenant', 'user')]
        verbose_name = 'Margem de Frete'
        verbose_name_plural = 'Margens de Frete'

    def __str__(self):
        scope = self.user.email if self.user else 'global'
        return f'Margem {self.markup_percent}% + R${self.markup_fixed} ({scope})'

    def apply(self, base_price: Decimal) -> Decimal:
        return (base_price * (1 + self.markup_percent / 100)) + self.markup_fixed


class FreightQuote(models.Model):
    """Cotação de frete com registro de margem aplicada para auditoria."""

    class Provider(models.TextChoices):
        CORREIOS = 'CORREIOS', 'Correios'
        VIPP = 'VIPP', 'ViPP'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='freight_quotes')
    provider = models.CharField(max_length=20, choices=Provider.choices)
    service_code = models.CharField(max_length=20, help_text='Ex: 04510 (PAC), 04014 (SEDEX)')
    origin_zip = models.CharField(max_length=9)
    destination_zip = models.CharField(max_length=9)
    weight_kg = models.DecimalField(max_digits=8, decimal_places=3)
    length_cm = models.DecimalField(max_digits=6, decimal_places=1)
    width_cm = models.DecimalField(max_digits=6, decimal_places=1)
    height_cm = models.DecimalField(max_digits=6, decimal_places=1)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, help_text='Preço bruto da API')
    margin_applied = models.DecimalField(max_digits=6, decimal_places=2, help_text='Margem % aplicada')
    final_price = models.DecimalField(max_digits=10, decimal_places=2, help_text='Preço cobrado ao cliente')
    estimated_days = models.PositiveSmallIntegerField()
    expires_at = models.DateTimeField()
    raw_response = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Cotação de Frete'
        verbose_name_plural = 'Cotações de Frete'
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['origin_zip', 'destination_zip']),
        ]

    def __str__(self):
        return f'Quote({self.service_code} R${self.final_price})'
