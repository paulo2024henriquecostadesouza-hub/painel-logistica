from django.contrib import admin
from .models import LedgerEntry, Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['user', 'tenant', 'cached_balance', 'created_at']
    search_fields = ['user__email']
    list_filter = ['tenant']
    readonly_fields = ['id', 'cached_balance', 'created_at', 'updated_at']

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ['wallet', 'entry_type', 'reason', 'amount', 'balance_after', 'reference_id', 'created_at']
    search_fields = ['wallet__user__email', 'reference_id']
    list_filter = ['entry_type', 'reason']
    # Todos os campos são somente leitura — ledger é imutável
    readonly_fields = [f.name for f in LedgerEntry._meta.get_fields() if hasattr(f, 'name')]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
