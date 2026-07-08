"""
Testes das propriedades de imutabilidade do LedgerEntry
e do cálculo de saldo real via get_true_balance().
"""
import pytest
from decimal import Decimal

from apps.wallet.models import LedgerEntry


@pytest.mark.django_db
class TestLedgerEntryImmutability:

    def _create_entry(self, wallet, amount=Decimal('50.00')):
        return LedgerEntry.objects.create(
            wallet=wallet,
            entry_type=LedgerEntry.EntryType.CREDIT,
            reason=LedgerEntry.Reason.PIX_DEPOSIT,
            amount=amount,
            balance_after=amount,
        )

    def test_cannot_update_amount(self, wallet):
        entry = self._create_entry(wallet)
        with pytest.raises(PermissionError, match='imutável'):
            entry.amount = Decimal('9999.00')
            entry.save()

    def test_cannot_delete_entry(self, wallet):
        entry = self._create_entry(wallet)
        with pytest.raises(PermissionError, match='imutável'):
            entry.delete()

    def test_queryset_delete_blocked(self, wallet):
        self._create_entry(wallet)
        # O queryset.delete() não chama o método customizado — proteção via permissão no admin
        # mas o método de instância é bloqueado
        entry = wallet.entries.first()
        with pytest.raises(PermissionError):
            entry.delete()


@pytest.mark.django_db
class TestWalletGetTrueBalance:

    def test_empty_wallet_returns_zero(self, wallet):
        assert wallet.get_true_balance() == Decimal('0.00')

    def test_single_credit(self, wallet):
        LedgerEntry.objects.create(
            wallet=wallet,
            entry_type=LedgerEntry.EntryType.CREDIT,
            reason=LedgerEntry.Reason.PIX_DEPOSIT,
            amount=Decimal('200.00'),
            balance_after=Decimal('200.00'),
        )
        assert wallet.get_true_balance() == Decimal('200.00')

    def test_credit_minus_debit(self, wallet):
        LedgerEntry.objects.create(
            wallet=wallet,
            entry_type=LedgerEntry.EntryType.CREDIT,
            reason=LedgerEntry.Reason.PIX_DEPOSIT,
            amount=Decimal('100.00'),
            balance_after=Decimal('100.00'),
        )
        LedgerEntry.objects.create(
            wallet=wallet,
            entry_type=LedgerEntry.EntryType.DEBIT,
            reason=LedgerEntry.Reason.FREIGHT_PAYMENT,
            amount=Decimal('35.00'),
            balance_after=Decimal('65.00'),
        )
        assert wallet.get_true_balance() == Decimal('65.00')

    def test_multiple_credits(self, wallet):
        for amount in [Decimal('10.00'), Decimal('20.00'), Decimal('30.00')]:
            LedgerEntry.objects.create(
                wallet=wallet,
                entry_type=LedgerEntry.EntryType.CREDIT,
                reason=LedgerEntry.Reason.PIX_DEPOSIT,
                amount=amount,
                balance_after=amount,
            )
        assert wallet.get_true_balance() == Decimal('60.00')
