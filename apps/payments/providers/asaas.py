import logging
from datetime import date
from decimal import Decimal

import httpx
from django.conf import settings

from .base import PaymentProvider

logger = logging.getLogger(__name__)

SANDBOX_URL = 'https://sandbox.asaas.com/api/v3'
PROD_URL = 'https://www.asaas.com/api/v3'


class AsaasProvider(PaymentProvider):
    """
    Integração com Asaas para cobranças PIX.
    Documentação: https://docs.asaas.com/reference
    """

    def __init__(self):
        self.api_key = settings.ASAAS_API_KEY
        self.base_url = SANDBOX_URL if settings.DEBUG else PROD_URL
        self._headers = {
            'access_token': self.api_key,
            'Content-Type': 'application/json',
        }

    def _get(self, path: str, params: dict | None = None) -> dict:
        response = httpx.get(
            f'{self.base_url}{path}',
            params=params or {},
            headers=self._headers,
            timeout=15,
        )
        response.raise_for_status()
        return response.json()

    def _post(self, path: str, json: dict) -> dict:
        response = httpx.post(
            f'{self.base_url}{path}',
            json=json,
            headers=self._headers,
            timeout=15,
        )
        response.raise_for_status()
        return response.json()

    def _get_or_create_customer(self, name: str, email: str, cpf_cnpj: str) -> str:
        """Busca ou cria o customer no Asaas, retornando o customer ID externo."""
        data = self._get('/customers', params={'email': email})
        if data.get('data'):
            return data['data'][0]['id']

        customer = self._post('/customers', {
            'name': name,
            'email': email,
            'cpfCnpj': cpf_cnpj.replace('.', '').replace('-', '').replace('/', ''),
        })
        logger.info('Asaas customer criado: %s', customer['id'])
        return customer['id']

    def create_pix_charge(
        self,
        customer_name: str,
        customer_email: str,
        customer_cpf: str,
        amount: Decimal,
        description: str,
        due_date: date,
    ) -> dict:
        customer_id = self._get_or_create_customer(customer_name, customer_email, customer_cpf)

        payment = self._post('/payments', {
            'customer': customer_id,
            'billingType': 'PIX',
            'value': float(amount),
            'dueDate': due_date.strftime('%Y-%m-%d'),
            'description': description,
        })
        logger.info('Asaas payment criado: %s', payment['id'])

        qr = self._get(f'/payments/{payment["id"]}/pixQrCode')

        return {
            'id': payment['id'],
            'qr_code': qr.get('encodedImage', ''),
            'copy_paste': qr.get('payload', ''),
        }

    def validate_webhook_signature(self, request) -> bool:
        token = request.headers.get('asaas-access-token', '')
        return bool(token and token == settings.ASAAS_WEBHOOK_TOKEN)

    def parse_webhook_event(self, payload: dict) -> tuple[str, str]:
        event_id = payload.get('id', '')
        event_type = payload.get('event', '')
        return event_id, event_type
