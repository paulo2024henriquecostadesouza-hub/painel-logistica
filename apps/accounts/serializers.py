from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['email', 'full_name', 'document', 'phone', 'password']

    def create(self, validated_data):
        password = validated_data.pop('password')

        from apps.tenants.models import Tenant
        tenant = Tenant.objects.filter(is_active=True).order_by('created_at').first()
        if not tenant:
            raise serializers.ValidationError('Nenhum tenant ativo encontrado.')

        user = User(**validated_data, tenant=tenant)
        user.set_password(password)
        user.save()

        # Cria carteira automaticamente junto com o usuário
        from apps.wallet.models import Wallet
        Wallet.objects.create(user=user, tenant=tenant)

        return user


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'document', 'phone', 'is_admin', 'created_at']
        read_only_fields = ['id', 'email', 'is_admin', 'created_at']
