from django.contrib import admin
from .models import FreightMargin, FreightQuote


@admin.register(FreightMargin)
class FreightMarginAdmin(admin.ModelAdmin):
    list_display = ['tenant', 'user', 'markup_percent', 'markup_fixed', 'is_active']
    list_filter = ['tenant', 'is_active']
    search_fields = ['user__email']


@admin.register(FreightQuote)
class FreightQuoteAdmin(admin.ModelAdmin):
    list_display = ['user', 'service_code', 'origin_zip', 'destination_zip', 'final_price', 'created_at']
    search_fields = ['user__email', 'origin_zip', 'destination_zip']
    list_filter = ['provider', 'service_code']
    readonly_fields = ['id', 'base_price', 'margin_applied', 'raw_response', 'created_at']
