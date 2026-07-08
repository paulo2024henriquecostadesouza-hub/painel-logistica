from django.contrib import admin
from .models import Shipment, TrackingEvent


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ['tracking_code', 'user', 'current_status', 'last_checked_at', 'created_at']
    search_fields = ['tracking_code', 'user__email']
    list_filter = ['current_status']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(TrackingEvent)
class TrackingEventAdmin(admin.ModelAdmin):
    list_display = ['shipment', 'status', 'location', 'event_datetime', 'created_at']
    search_fields = ['shipment__tracking_code']
    list_filter = ['status']
    readonly_fields = ['id', 'created_at', 'raw_data']

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
