"""
Tasks Celery do app payments.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def expire_pending_orders():
    """
    Celery Beat: marca como EXPIRED as ordens PENDING cujo expires_at já passou.
    Roda a cada 30 minutos conforme CELERY_BEAT_SCHEDULE.
    """
    from django.utils import timezone
    from .models import PaymentOrder

    expired_count = PaymentOrder.objects.filter(
        status=PaymentOrder.Status.PENDING,
        expires_at__lt=timezone.now(),
    ).update(status=PaymentOrder.Status.EXPIRED)

    logger.info('Payments: %d ordens expiradas marcadas como EXPIRED.', expired_count)
    return {'expired': expired_count}
