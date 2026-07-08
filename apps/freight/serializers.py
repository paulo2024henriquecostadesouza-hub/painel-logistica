from decimal import Decimal
from rest_framework import serializers
from .models import FreightQuote, FreightMargin


class FreightQuoteRequestSerializer(serializers.Serializer):
    origin_zip = serializers.CharField(max_length=9)
    destination_zip = serializers.CharField(max_length=9)
    weight_kg = serializers.DecimalField(max_digits=8, decimal_places=3, min_value=Decimal('0.050'))
    length_cm = serializers.DecimalField(max_digits=6, decimal_places=1, min_value=Decimal('1'))
    width_cm = serializers.DecimalField(max_digits=6, decimal_places=1, min_value=Decimal('1'))
    height_cm = serializers.DecimalField(max_digits=6, decimal_places=1, min_value=Decimal('1'))

    def validate_origin_zip(self, value):
        return value.replace('-', '').replace(' ', '')

    def validate_destination_zip(self, value):
        return value.replace('-', '').replace(' ', '')


class FreightQuoteResponseSerializer(serializers.ModelSerializer):
    """Serializer de saída — NÃO expõe base_price ao cliente."""
    service_name = serializers.SerializerMethodField()

    class Meta:
        model = FreightQuote
        fields = [
            'id', 'service_code', 'service_name',
            'final_price', 'estimated_days', 'expires_at', 'created_at',
        ]
        read_only_fields = fields

    def get_service_name(self, obj):
        names = {'04510': 'PAC', '04014': 'SEDEX'}
        return names.get(obj.service_code, obj.service_code)


class FreightQuoteHistorySerializer(serializers.ModelSerializer):
    """Histórico para admin — expõe base_price e margin_applied."""
    class Meta:
        model = FreightQuote
        fields = [
            'id', 'service_code', 'origin_zip', 'destination_zip',
            'weight_kg', 'base_price', 'margin_applied', 'final_price',
            'estimated_days', 'expires_at', 'created_at',
        ]
        read_only_fields = fields


class FreightMarginSerializer(serializers.ModelSerializer):
    class Meta:
        model = FreightMargin
        fields = ['id', 'markup_percent', 'markup_fixed', 'is_active']
