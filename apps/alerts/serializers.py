from rest_framework import serializers
from django.core.exceptions import ValidationError

from apps.alerts.models import Alert
from apps.catalog.serializers import CanonicalProductSearchSerializer


class AlertSerializer(serializers.ModelSerializer):
    canonical_product_detail = CanonicalProductSearchSerializer(source='canonical_product', read_only=True)

    class Meta:
        model = Alert
        fields = ('id', 'canonical_product', 'canonical_product_detail', 'target_price',
                  'is_active', 'triggered_at', 'created_at', 'token')
        read_only_fields = ('is_active', 'triggered_at', 'created_at', 'token')

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class AnonymousAlertSerializer(serializers.ModelSerializer):
    """Crea alertas sin necesidad de cuenta — solo email + producto + precio."""
    canonical_product_detail = CanonicalProductSearchSerializer(source='canonical_product', read_only=True)

    class Meta:
        model = Alert
        fields = ('id', 'email', 'canonical_product', 'canonical_product_detail',
                  'target_price', 'is_active', 'triggered_at', 'created_at', 'token')
        read_only_fields = ('is_active', 'triggered_at', 'created_at', 'token')

    def validate(self, data):
        email = data.get('email', '').strip()
        if not email:
            raise serializers.ValidationError({'email': 'El email es obligatorio para alertas sin cuenta.'})
        return data

    def create(self, validated_data):
        # Enviar email de confirmación tras crear
        alert = super().create(validated_data)
        try:
            from apps.alerts.email import send_alert_confirmation
            send_alert_confirmation(alert)
        except Exception:
            pass
        return alert


class AlertManageSerializer(serializers.ModelSerializer):
    """Serializer para ver/gestionar una alerta por token (sin login)."""
    canonical_product_detail = CanonicalProductSearchSerializer(source='canonical_product', read_only=True)

    class Meta:
        model = Alert
        fields = ('id', 'email', 'canonical_product_detail', 'target_price',
                  'is_active', 'triggered_at', 'created_at')
        read_only_fields = fields

