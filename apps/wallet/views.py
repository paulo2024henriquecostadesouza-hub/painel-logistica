import logging
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .models import LedgerEntry
from .serializers import DepositSerializer, LedgerEntrySerializer, WalletBalanceSerializer

logger = logging.getLogger(__name__)


class DepositThrottle(UserRateThrottle):
    scope = 'deposit'


class WalletBalanceView(generics.RetrieveAPIView):
    serializer_class = WalletBalanceSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user.wallet


class LedgerEntryListView(generics.ListAPIView):
    serializer_class = LedgerEntrySerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['entry_type', 'reason']

    def get_queryset(self):
        return (
            LedgerEntry.objects
            .filter(wallet=self.request.user.wallet)
            .order_by('-created_at')
        )


class DepositCreateView(APIView):
    """
    Inicia uma recarga via Pix.
    Cria um PaymentOrder e retorna QR Code + código copia-cola.
    O crédito só é liberado após confirmação via webhook do gateway.
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [DepositThrottle]

    def post(self, request):
        serializer = DepositSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data['amount']

        # Import aqui para evitar circular import entre wallet e payments
        from apps.payments.services import create_pix_deposit

        try:
            order = create_pix_deposit(
                wallet=request.user.wallet,
                user=request.user,
                amount=amount,
            )
        except Exception:
            logger.exception('Falha ao criar depósito Pix para user=%s', request.user.id)
            return Response(
                {'detail': 'Erro ao criar cobrança Pix. Tente novamente.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                'order_id': str(order.id),
                'amount': str(amount),
                'pix_qr_code': order.pix_qr_code,
                'pix_copy_paste': order.pix_copy_paste,
                'expires_at': order.expires_at.isoformat(),
                'status': order.status,
            },
            status=status.HTTP_201_CREATED,
        )
