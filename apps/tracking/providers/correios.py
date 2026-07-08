import base64
import logging
from datetime import datetime
from typing import List

import httpx
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.tracking.models import Shipment
from .base import TrackingEventData, TrackingProvider

logger = logging.getLogger(__name__)

AUTH_URL = 'https://api.correios.com.br/token/v1/autentica/cartaopostagem'
SRO_URL = 'https://api.correios.com.br/sro/v1/objetos'

# Mesmo cache key do freight provider — mesmas credenciais Correios
CACHE_KEY = 'correios_auth_token'

# Mapeamento dos códigos de evento Correios para status internos
STATUS_MAP = {
    'BDE': Shipment.Status.DELIVERED,
    'BDI': Shipment.Status.IN_TRANSIT,
    'BDR': Shipment.Status.IN_TRANSIT,
    'CAR': Shipment.Status.IN_TRANSIT,
    'CDO': Shipment.Status.IN_TRANSIT,
    'CTE': Shipment.Status.IN_TRANSIT,
    'LDI': Shipment.Status.IN_TRANSIT,
    'OEC': Shipment.Status.OUT_FOR_DELIVERY,
    'PO':  Shipment.Status.POSTED,
    'BPLN': Shipment.Status.POSTED,
    'RO':  Shipment.Status.IN_TRANSIT,
    'BLQ': Shipment.Status.EXCEPTION,
    'EST': Shipment.Status.EXCEPTION,
    'REC': Shipment.Status.RETURNED,
}


class CorreiosTrackingProvider(TrackingProvider):
    """
    Integração com o SRO (Sistema de Rastreamento de Objetos) dos Correios.
    Documentação: https://cws.correios.com.br/apidoc
    """

    def _get_token(self) -> str:
        token = cache.get(CACHE_KEY)
        if token:
            return token

        credentials = base64.b64encode(
            f'{settings.CORREIOS_USUARIO}:{settings.CORREIOS_SENHA}'.encode()
        ).decode()

        try:
            response = httpx.post(
                AUTH_URL,
                headers={'Authorization': f'Basic {credentials}'},
                timeout=10,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            logger.error('Correios auth falhou: %s', e)
            raise

        token = response.json()['token']
        cache.set(CACHE_KEY, token, timeout=3300)
        return token

    def get_events(self, tracking_code: str) -> List[TrackingEventData]:
        token = self._get_token()

        try:
            response = httpx.get(
                f'{SRO_URL}/{tracking_code}',
                params={'resultado': 'U', 'ultimoEvento': 'false'},
                headers={'Authorization': f'Bearer {token}'},
                timeout=15,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                cache.delete(CACHE_KEY)
            logger.error('Correios SRO erro para %s: %s', tracking_code, e)
            raise

        objetos = response.json().get('objetos', [])
        if not objetos:
            return []

        events = []
        for raw_event in objetos[0].get('eventos', []):
            unidade = raw_event.get('unidade', {})
            endereco = unidade.get('endereco', {})

            parts = [unidade.get('nome', '')]
            if endereco.get('cidade'):
                parts.append(f"{endereco['cidade']}/{endereco.get('uf', '')}")
            location = ' — '.join(p for p in parts if p)

            dt_str = raw_event.get('dtHrCriado', '')
            try:
                event_dt = datetime.fromisoformat(dt_str)
                if timezone.is_naive(event_dt):
                    event_dt = timezone.make_aware(event_dt)
            except (ValueError, TypeError):
                event_dt = timezone.now()
                logger.warning('Correios: formato de data inválido: %s', dt_str)

            events.append(TrackingEventData(
                status_code=raw_event.get('codigo', ''),
                description=raw_event.get('descricao', ''),
                location=location,
                event_datetime=event_dt,
                raw_data=raw_event,
            ))

        return events

    def map_status(self, status_code: str) -> str:
        return STATUS_MAP.get(status_code, Shipment.Status.IN_TRANSIT)
