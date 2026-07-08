import base64
import logging
from decimal import Decimal
from typing import List

import httpx
from django.conf import settings
from django.core.cache import cache

from .base import FreightOption, FreightProvider

logger = logging.getLogger(__name__)

AUTH_URL = 'https://api.correios.com.br/token/v1/autentica/cartaopostagem'
FREIGHT_URL = 'https://api.correios.com.br/preco/v1/nacional'

# Códigos de serviço Correios suportados no MVP
SERVICES = {
    '04510': 'PAC',
    '04014': 'SEDEX',
}

CACHE_KEY = 'correios_auth_token'


class CorreiosFreightProvider(FreightProvider):
    """
    Integração com a API v2 dos Correios para cálculo de frete.
    Autenticação por Cartão de Postagem (contrato).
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
            logger.error('Correios auth falhou: %s %s', e.response.status_code, e.response.text)
            raise

        token = response.json()['token']
        # Tokens Correios têm validade de ~60 min; cache por 55 min
        cache.set(CACHE_KEY, token, timeout=3300)
        logger.info('Correios: token obtido com sucesso.')
        return token

    def calculate(
        self,
        origin_zip: str,
        destination_zip: str,
        weight_g: int,
        length_cm: int,
        width_cm: int,
        height_cm: int,
    ) -> List[FreightOption]:
        token = self._get_token()

        clean_origin = origin_zip.replace('-', '').replace(' ', '')
        clean_dest = destination_zip.replace('-', '').replace(' ', '')

        payload = {
            'idLote': '1',
            'parametrosProduto': [
                {
                    'coProduto': code,
                    'nuContrato': settings.CORREIOS_CONTRATO,
                    'psObjeto': str(weight_g),
                    'tpObjeto': '2',      # 2 = pacote/caixa
                    'comprimento': str(length_cm),
                    'largura': str(width_cm),
                    'altura': str(height_cm),
                    'cepOrigem': clean_origin,
                    'cepDestino': clean_dest,
                    'vlDeclarado': '0',
                }
                for code in SERVICES
            ],
        }

        try:
            response = httpx.post(
                FREIGHT_URL,
                headers={
                    'Authorization': f'Bearer {token}',
                    'Content-Type': 'application/json',
                },
                json=payload,
                timeout=15,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            # Token expirado: limpa cache e levanta para o caller retry
            if e.response.status_code == 401:
                cache.delete(CACHE_KEY)
            logger.error('Correios freight erro %s: %s', e.response.status_code, e.response.text)
            raise

        results = []
        for item in response.json().get('parametrosProduto', []):
            if item.get('txErro'):
                logger.warning('Correios: erro no serviço %s — %s', item['coProduto'], item['txErro'])
                continue

            results.append(FreightOption(
                service_code=item['coProduto'],
                service_name=SERVICES.get(item['coProduto'], item['coProduto']),
                base_price=Decimal(str(item.get('pcFinal', '0'))),
                estimated_days=int(item.get('prazoEntrega', 0)),
                raw_data=item,
            ))

        return results
