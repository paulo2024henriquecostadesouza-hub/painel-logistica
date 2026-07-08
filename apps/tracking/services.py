import logging

from django.utils import timezone

from .models import Shipment, TrackingEvent

logger = logging.getLogger(__name__)


class TrackingService:

    @staticmethod
    def update_shipment(shipment_id: str) -> dict:
        """
        Busca os eventos mais recentes do transportador e persiste os novos.
        Retorna um dict com a quantidade de novos eventos e o status atual.
        """
        from .providers.correios import CorreiosTrackingProvider

        shipment = Shipment.objects.select_related('user').get(id=shipment_id)
        provider = CorreiosTrackingProvider()

        events = provider.get_events(shipment.tracking_code)
        new_count = 0

        for event_data in events:
            _, created = TrackingEvent.objects.get_or_create(
                shipment=shipment,
                event_datetime=event_data.event_datetime,
                status=event_data.status_code,
                defaults={
                    'description': event_data.description,
                    'location': event_data.location,
                    'raw_data': event_data.raw_data,
                },
            )
            if created:
                new_count += 1

        if events:
            new_status = provider.map_status(events[0].status_code)
            shipment.current_status = new_status
            logger.info(
                'Tracking atualizado: %s → %s (%d novos eventos)',
                shipment.tracking_code, new_status, new_count,
            )

        shipment.last_checked_at = timezone.now()
        shipment.save(update_fields=['current_status', 'last_checked_at', 'updated_at'])

        return {'new_events': new_count, 'current_status': shipment.current_status}

    @staticmethod
    def register_shipment(user, tracking_code: str, freight_quote=None) -> Shipment:
        """Registra uma nova remessa para rastreamento."""
        shipment, created = Shipment.objects.get_or_create(
            user=user,
            tracking_code=tracking_code,
            defaults={'freight_quote': freight_quote},
        )
        if created:
            logger.info('Remessa registrada: %s para user=%s', tracking_code, user.id)
        return shipment
