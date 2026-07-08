"""
Tasks Celery do app tracking.
Agendadas via CELERY_BEAT_SCHEDULE em config/settings/base.py.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def update_all_active_shipments():
    """
    Celery Beat: dispara update individual para cada remessa ativa.
    Roda a cada 15 minutos conforme CELERY_BEAT_SCHEDULE.
    """
    from .models import Shipment

    ids = list(
        Shipment.objects
        .exclude(current_status__in=[Shipment.Status.DELIVERED, Shipment.Status.RETURNED])
        .values_list('id', flat=True)
    )

    for shipment_id in ids:
        update_shipment_task.delay(str(shipment_id))

    logger.info('Tracking: %d remessas ativas enfileiradas para atualização.', len(ids))
    return {'dispatched': len(ids)}


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def update_shipment_task(self, shipment_id: str):
    """Atualiza eventos de rastreio de uma remessa específica."""
    from .services import TrackingService

    try:
        result = TrackingService.update_shipment(shipment_id)
        return result
    except Exception as exc:
        logger.exception('Erro ao rastrear shipment=%s', shipment_id)
        raise self.retry(exc=exc)
