from decimal import Decimal
from rest_framework import serializers
from .models import Wallet, LedgerEntry


class WalletBalanceSerializer(serializers.ModelSerializer):
    balance = serializers.DecimalField(
        source='cached_balance', max_digits=12, decimal_places=2, read_only=True
    )
    owner_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = Wallet
        fields = ['id', 'owner_email', 'balance', 'updated_at']


class LedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LedgerEntry
        fields = [
            'id', 'entry_type', 'reason', 'amount',
            'balance_after', 'description', 'reference_id', 'created_at',
        ]
        read_only_fields = fields


class DepositSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('10.00'),
        max_value=Decimal('50000.00'),
    )
