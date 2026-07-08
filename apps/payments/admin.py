from django.contrib import admin
from .models import PaymentOrder, WebhookEvent


@admin.register(PaymentOrder)
class PaymentOrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'wallet', 'provider', 'amount', 'status', 'created_at', 'paid_at']
    search_fields = ['wallet__user__email', 'external_id']
    list_filter = ['provider', 'status']
    readonly_fields = ['id', 'external_id', 'pix_qr_code', 'pix_copy_paste', 'created_at', 'updated_at']

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ['event_id', 'provider', 'event_type', 'processed', 'created_at']
    search_fields = ['event_id']
    list_filter = ['provider', 'processed']
    readonly_fields = ['event_id', 'provider', 'event_type', 'payload', 'processed_at', 'created_at']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
