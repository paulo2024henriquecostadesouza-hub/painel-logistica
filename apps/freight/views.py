import logging

import httpx
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsAdminUser
from .models import FreightQuote
from .serializers import (
    FreightQuoteHistorySerializer,
    FreightQuoteRequestSerializer,
    FreightQuoteResponseSerializer,
)
from .services import FreightService

logger = logging.getLogger(__name__)


class FreightQuoteCreateView(APIView):
    """
    POST /api/freight/quotes/
    Calcula frete via Correios e retorna opções com margem aplicada.
    O preço base (custo real) não é retornado ao cliente.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = FreightQuoteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            quotes = FreightService.calculate_quotes(
                user=request.user,
                **serializer.validated_data,
            )
        except httpx.HTTPStatusError as e:
            logger.error('Correios API erro: %s', e)
            return Response(
                {'detail': 'Erro ao consultar Correios. Tente novamente.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except Exception:
            logger.exception('Erro inesperado ao calcular frete')
            return Response(
                {'detail': 'Erro interno ao calcular frete.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if not quotes:
            return Response(
                {'detail': 'Nenhuma opção de frete disponível para este trecho.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            FreightQuoteResponseSerializer(quotes, many=True).data,
            status=status.HTTP_200_OK,
        )


class FreightQuoteHistoryView(generics.ListAPIView):
    """GET /api/freight/quotes/history/ — histórico de cotações do usuário."""
    serializer_class = FreightQuoteResponseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FreightQuote.objects.filter(user=self.request.user).order_by('-created_at')


class FreightQuoteAdminDetailView(generics.RetrieveAPIView):
    """GET /api/freight/quotes/{id}/admin/ — detalhes com base_price (admin only)."""
    serializer_class = FreightQuoteHistorySerializer
    permission_classes = [IsAdminUser]
    queryset = FreightQuote.objects.all()
