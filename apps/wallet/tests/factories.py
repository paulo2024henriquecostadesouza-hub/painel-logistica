import factory
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta


class TenantFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'tenants.Tenant'

    name = factory.Sequence(lambda n: f'Tenant {n}')
    slug = factory.Sequence(lambda n: f'tenant-{n}')
    is_active = True


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'accounts.User'

    email = factory.Sequence(lambda n: f'user{n}@example.com')
    full_name = 'Test User'
    tenant = factory.SubFactory(TenantFactory)
    is_active = True

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        password = kwargs.pop('password', 'testpass123')
        return model_class.objects.create_user(password=password, **kwargs)


class WalletFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'wallet.Wallet'

    user = factory.SubFactory(UserFactory)
    tenant = factory.LazyAttribute(lambda o: o.user.tenant)
    cached_balance = Decimal('0.00')


class LedgerEntryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'wallet.LedgerEntry'

    wallet = factory.SubFactory(WalletFactory)
    entry_type = 'CREDIT'
    reason = 'PIX_DEPOSIT'
    amount = Decimal('100.00')
    balance_after = Decimal('100.00')
    reference_id = factory.Sequence(lambda n: f'ref_{n}')
