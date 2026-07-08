"""
Testes do WalletService — crédito, débito, integridade e idempotência.
Cobrem as garantias financeiras mais críticas do sistema.
"""
import pytest
from decimal import Decimal

from apps.wallet.models import LedgerEntry
from apps.wallet.services import InsufficientBalanceError, WalletService


# ─────────────────────────── Credit ────────────────────────────

@pytest.mark.django_db
class TestWalletServiceCredit:

    def test_credit_increases_cached_balance(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('100.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('100.00')

    def test_credit_creates_one_ledger_entry(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('50.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        assert wallet.entries.count() == 1

    def test_credit_entry_has_correct_type(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('50.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        entry = wallet.entries.first()
        assert entry.entry_type == LedgerEntry.EntryType.CREDIT

    def test_credit_balance_after_is_cumulative(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('30.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        WalletService.credit(str(wallet.id), Decimal('70.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('100.00')
        entries = list(wallet.entries.order_by('created_at'))
        assert entries[0].balance_after == Decimal('30.00')
        assert entries[1].balance_after == Decimal('100.00')

    def test_credit_stores_reference_id(self, wallet):
        WalletService.credit(
            str(wallet.id), Decimal('10.00'),
            LedgerEntry.Reason.PIX_DEPOSIT, reference_id='asaas_pay_001',
        )
        assert wallet.entries.first().reference_id == 'asaas_pay_001'

    def test_credit_zero_raises_value_error(self, wallet):
        with pytest.raises(ValueError):
            WalletService.credit(str(wallet.id), Decimal('0'), LedgerEntry.Reason.PIX_DEPOSIT)

    def test_credit_negative_raises_value_error(self, wallet):
        with pytest.raises(ValueError):
            WalletService.credit(str(wallet.id), Decimal('-10.00'), LedgerEntry.Reason.PIX_DEPOSIT)


# ─────────────────────────── Debit ─────────────────────────────

@pytest.mark.django_db
class TestWalletServiceDebit:

    def test_debit_decreases_balance(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('100.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        WalletService.debit(str(wallet.id), Decimal('30.00'), LedgerEntry.Reason.FREIGHT_PAYMENT)
        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('70.00')

    def test_debit_creates_debit_entry(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('100.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        WalletService.debit(str(wallet.id), Decimal('30.00'), LedgerEntry.Reason.FREIGHT_PAYMENT)
        debit_entry = wallet.entries.filter(entry_type=LedgerEntry.EntryType.DEBIT).first()
        assert debit_entry is not None
        assert debit_entry.amount == Decimal('30.00')
        assert debit_entry.balance_after == Decimal('70.00')

    def test_debit_raises_if_insufficient_balance(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('10.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        with pytest.raises(InsufficientBalanceError):
            WalletService.debit(str(wallet.id), Decimal('50.00'), LedgerEntry.Reason.FREIGHT_PAYMENT)

    def test_balance_unchanged_after_failed_debit(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('10.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        try:
            WalletService.debit(str(wallet.id), Decimal('50.00'), LedgerEntry.Reason.FREIGHT_PAYMENT)
        except InsufficientBalanceError:
            pass
        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('10.00')
        assert wallet.entries.count() == 1  # só o crédito inicial

    def test_debit_exact_balance_succeeds(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('50.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        WalletService.debit(str(wallet.id), Decimal('50.00'), LedgerEntry.Reason.FREIGHT_PAYMENT)
        wallet.refresh_from_db()
        assert wallet.cached_balance == Decimal('0.00')


# ─────────────────────────── Integridade ───────────────────────

@pytest.mark.django_db
class TestWalletIntegrityVerification:

    def test_integrity_match_after_credit(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('100.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        result = WalletService.verify_integrity(str(wallet.id))
        assert result['match'] is True
        assert result['cached_balance'] == result['ledger_balance']

    def test_integrity_match_after_credit_and_debit(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('200.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        WalletService.debit(str(wallet.id), Decimal('80.00'), LedgerEntry.Reason.FREIGHT_PAYMENT)
        result = WalletService.verify_integrity(str(wallet.id))
        assert result['match'] is True

    def test_integrity_detects_mismatch(self, wallet):
        WalletService.credit(str(wallet.id), Decimal('100.00'), LedgerEntry.Reason.PIX_DEPOSIT)
        # Corrompe manualmente o cache
        wallet.cached_balance = Decimal('999.00')
        wallet.save(update_fields=['cached_balance'])

        result = WalletService.verify_integrity(str(wallet.id))
        assert result['match'] is False
        assert result['cached_balance'] == Decimal('999.00')
        assert result['ledger_balance'] == Decimal('100.00')
