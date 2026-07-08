from rest_framework import serializers
from .models import Shipment, TrackingEvent


class TrackingEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrackingEvent
        fields = ['id', 'status', 'description', 'location', 'event_datetime', 'created_at']
        read_only_fields = fields


class ShipmentSerializer(serializers.ModelSerializer):
    events = TrackingEventSerializer(many=True, read_only=True)
    freight_quote_id = serializers.UUIDField(source='freight_quote.id', read_only=True, allow_null=True)

    class Meta:
        model = Shipment
        fields = [
            'id', 'tracking_code', 'current_status',
            'freight_quote_id', 'last_checked_at', 'created_at', 'events',
        ]
        read_only_fields = ['id', 'current_status', 'last_checked_at', 'created_at', 'events']


class ShipmentCreateSerializer(serializers.Serializer):
    tracking_code = serializers.CharField(max_length=30)
    freight_quote_id = serializers.UUIDField(required=False, allow_null=True)

    def validate_tracking_code(self, value):
        return value.strip().upper()
