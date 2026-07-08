"""
Fixtures compartilhadas entre todos os apps de teste.
"""
import pytest
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta


@pytest.fixture
def tenant(db):
    from apps.tenants.models import Tenant
    return Tenant.objects.create(name='Tenant Teste', slug='tenant-teste', is_active=True)


@pytest.fixture
def user(db, tenant):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    return User.objects.create_user(
        email='cliente@teste.com',
        password='testpass123',
        full_name='Cliente Teste',
        tenant=tenant,
    )


@pytest.fixture
def admin_user(db, tenant):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    return User.objects.create_user(
        email='admin@teste.com',
        password='testpass123',
        full_name='Admin Teste',
        tenant=tenant,
        is_admin=True,
        is_staff=True,
    )


@pytest.fixture
def wallet(db, user):
    from apps.wallet.models import Wallet
    return Wallet.objects.create(user=user, tenant=user.tenant)


@pytest.fixture
def payment_order(db, wallet):
    from apps.payments.models import PaymentOrder
    return PaymentOrder.objects.create(
        wallet=wallet,
        provider=PaymentOrder.Provider.ASAAS,
        external_id='pay_fixture_001',
        amount=Decimal('150.00'),
        expires_at=timezone.now() + timedelta(hours=24),
    )
