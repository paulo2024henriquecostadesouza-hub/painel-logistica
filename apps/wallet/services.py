"""
Serviços de carteira — toda operação financeira passa por aqui.

Regras de ouro:
  1. select_for_update() antes de qualquer leitura de saldo que preceda um write
  2. transaction.atomic() em cada operação de débito/crédito
  3. Nunca fazer UPDATE em cached_balance sem criar o LedgerEntry correspondente
"""
import logging
from decimal import Decimal

from django.db import transaction

from .models import LedgerEntry, Wallet

logger = logging.getLogger(__name__)


class InsufficientBalanceError(Exception):
    pass


class WalletService:

    @staticmethod
    @transaction.atomic
    def credit(
        wallet_id: str,
        amount: Decimal,
        reason: str,
        reference_id: str = '',
        description: str = '',
        metadata: dict | None = None,
        created_by=None,
    ) -> LedgerEntry:
        """
        Credita saldo na carteira de forma atômica e auditável.
        Usa select_for_update para evitar race conditions em recargas simultâneas.
        """
        if amount <= Decimal('0'):
            raise ValueError(f'Amount deve ser positivo. Recebido: {amount}')

        wallet = Wallet.objects.select_for_update().get(id=wallet_id)
        new_balance = wallet.cached_balance + amount

        entry = LedgerEntry.objects.create(
            wallet=wallet,
            entry_type=LedgerEntry.EntryType.CREDIT,
            reason=reason,
            amount=amount,
            balance_after=new_balance,
            description=description,
            reference_id=reference_id,
            metadata=metadata or {},
            created_by=created_by,
        )

        wallet.cached_balance = new_balance
        wallet.save(update_fields=['cached_balance', 'updated_at'])

        logger.info(
            'CREDIT wallet=%s amount=%s reason=%s ref=%s new_balance=%s',
            wallet_id, amount, reason, reference_id, new_balance,
        )
        return entry

    @staticmethod
    @transaction.atomic
    def debit(
        wallet_id: str,
        amount: Decimal,
        reason: str,
        reference_id: str = '',
        description: str = '',
        metadata: dict | None = None,
        created_by=None,
    ) -> LedgerEntry:
        """
        Debita saldo da carteira de forma atômica.
        Lança InsufficientBalanceError se saldo insuficiente.
        """
        if amount <= Decimal('0'):
            raise ValueError(f'Amount deve ser positivo. Recebido: {amount}')

        wallet = Wallet.objects.select_for_update().get(id=wallet_id)

        if wallet.cached_balance < amount:
            raise InsufficientBalanceError(
                f'Saldo insuficiente. Disponível: R${wallet.cached_balance}, '
                f'Solicitado: R${amount}'
            )

        new_balance = wallet.cached_balance - amount

        entry = LedgerEntry.objects.create(
            wallet=wallet,
            entry_type=LedgerEntry.EntryType.DEBIT,
            reason=reason,
            amount=amount,
            balance_after=new_balance,
            description=description,
            reference_id=reference_id,
            metadata=metadata or {},
            created_by=created_by,
        )

        wallet.cached_balance = new_balance
        wallet.save(update_fields=['cached_balance', 'updated_at'])

        logger.info(
            'DEBIT wallet=%s amount=%s reason=%s ref=%s new_balance=%s',
            wallet_id, amount, reason, reference_id, new_balance,
        )
        return entry

    @staticmethod
    def verify_integrity(wallet_id: str) -> dict:
        """
        Verifica se cached_balance bate com o somatório real do ledger.
        Usar em tasks periódicas de auditoria.
        """
        wallet = Wallet.objects.get(id=wallet_id)
        true_balance = wallet.get_true_balance()
        match = wallet.cached_balance == true_balance
        if not match:
            logger.error(
                'INTEGRITY MISMATCH wallet=%s cached=%s ledger=%s',
                wallet_id, wallet.cached_balance, true_balance,
            )
        return {
            'wallet_id': str(wallet_id),
            'cached_balance': wallet.cached_balance,
            'ledger_balance': true_balance,
            'match': match,
        }
