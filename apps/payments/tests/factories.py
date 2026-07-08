import factory
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta


class PaymentOrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'payments.PaymentOrder'

    wallet = factory.SubFactory('apps.wallet.tests.factories.WalletFactory')
    provider = 'ASAAS'
    external_id = factory.Sequence(lambda n: f'pay_factory_{n:04d}')
    amount = Decimal('100.00')
    status = 'PENDING'
    expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(hours=24))


class WebhookEventFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'payments.WebhookEvent'

    event_id = factory.Sequence(lambda n: f'evt_factory_{n:04d}')
    provider = 'ASAAS'
    event_type = 'PAYMENT_RECEIVED'
    payload = factory.LazyAttribute(lambda o: {'id': o.event_id, 'event': o.event_type})
    processed = False
