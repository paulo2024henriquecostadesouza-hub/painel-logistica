import logging

from django.db import transaction
from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .providers.asaas import AsaasProvider
from .services import WebhookAlreadyProcessed, handle_asaas_webhook

logger = logging.getLogger(__name__)


@method_decorator(transaction.non_atomic_requests, name='dispatch')
class AsaasWebhookView(APIView):
    """
    Endpoint público para receber webhooks do Asaas.

    Notas de segurança:
    - Não usa autenticação JWT (token próprio do Asaas via header)
    - @non_atomic_requests: gerencia transações manualmente para poder
      salvar o WebhookEvent.error_log mesmo quando o processamento falha
    - Rate limit por IP como proteção básica
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(ratelimit(key='ip', rate='60/m', method='POST', block=True))
    def post(self, request):
        provider = AsaasProvider()

        if not provider.validate_webhook_signature(request):
            logger.warning(
                'Asaas webhook rejeitado: assinatura inválida. IP=%s',
                request.META.get('REMOTE_ADDR'),
            )
            return Response({'detail': 'Unauthorized'}, status=status.HTTP_401_UNAUTHORIZED)

        payload = request.data
        event_id, event_type = provider.parse_webhook_event(payload)

        if not event_id:
            logger.warning('Asaas webhook sem event_id. payload=%s', payload)
            return Response({'detail': 'Missing event id'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            handle_asaas_webhook(event_id=event_id, event_type=event_type, payload=payload)

        except WebhookAlreadyProcessed:
            logger.info('Webhook %s já processado — retornando 200 (idempotência OK).', event_id)

        except Exception:
            logger.exception('Erro ao processar webhook Asaas event_id=%s', event_id)
            return Response(
                {'detail': 'Erro interno ao processar webhook.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response({'detail': 'ok'}, status=status.HTTP_200_OK)
