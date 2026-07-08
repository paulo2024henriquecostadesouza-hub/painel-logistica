import uuid
from decimal import Decimal
from django.db import models
from django.db.models import Sum, Case, When, F
from django.db.models.functions import Coalesce


class Wallet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        'accounts.User', on_delete=models.PROTECT, related_name='wallet'
    )
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT)
    # Cache calculado para performance — fonte da verdade é o ledger
    cached_balance = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Carteira'
        verbose_name_plural = 'Carteiras'

    def __str__(self):
        return f'Wallet({self.user.email}) — R$ {self.cached_balance}'

    def get_true_balance(self) -> Decimal:
        """Recalcula o saldo somando todo o ledger. Usar apenas para verificação de integridade."""
        result = self.entries.aggregate(
            total=Coalesce(
                Sum(
                    Case(
                        When(entry_type=LedgerEntry.EntryType.CREDIT, then=F('amount')),
                        When(entry_type=LedgerEntry.EntryType.DEBIT, then=-F('amount')),
                        output_field=models.DecimalField(),
                    )
                ),
                Decimal('0.00'),
                output_field=models.DecimalField(),
            )
        )
        return result['total']


class LedgerEntry(models.Model):
    """
    Registro contábil imutável. Cada linha é um fato permanente.
    NUNCA atualizar ou deletar registros desta tabela.
    """

    class EntryType(models.TextChoices):
        CREDIT = 'CREDIT', 'Crédito'
        DEBIT = 'DEBIT', 'Débito'

    class Reason(models.TextChoices):
        PIX_DEPOSIT = 'PIX_DEPOSIT', 'Depósito Pix'
        FREIGHT_PAYMENT = 'FREIGHT_PAYMENT', 'Pagamento de Frete'
        REFUND = 'REFUND', 'Estorno'
        ADMIN_ADJUSTMENT = 'ADMIN_ADJUSTMENT', 'Ajuste Administrativo'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, related_name='entries')
    entry_type = models.CharField(max_length=10, choices=EntryType.choices)
    reason = models.CharField(max_length=30, choices=Reason.choices)
    # amount sempre positivo — entry_type define se crédito ou débito
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    # Snapshot do saldo após esta operação (auditoria rápida)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.TextField(blank=True)
    reference_id = models.CharField(max_length=120, blank=True, db_index=True)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        'accounts.User',
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
    )

    class Meta:
        verbose_name = 'Entrada de Ledger'
        verbose_name_plural = 'Entradas de Ledger'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['wallet', '-created_at']),
            models.Index(fields=['reference_id']),
            models.Index(fields=['reason', '-created_at']),
        ]

    def __str__(self):
        return f'{self.entry_type} R${self.amount} ({self.reason})'

    def save(self, *args, **kwargs):
        if self.pk and LedgerEntry.objects.filter(pk=self.pk).exists():
            raise PermissionError('LedgerEntry é imutável — registros do ledger não podem ser atualizados.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError('LedgerEntry é imutável — registros do ledger não podem ser deletados.')
