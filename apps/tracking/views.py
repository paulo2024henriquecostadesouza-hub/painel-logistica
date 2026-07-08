import logging

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Shipment
from .serializers import ShipmentCreateSerializer, ShipmentSerializer
from .services import TrackingService
from .tasks import update_shipment_task

logger = logging.getLogger(__name__)


class ShipmentListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/tracking/shipments/       — lista remessas do usuário
    POST /api/tracking/shipments/       — registra nova remessa para rastreio
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ShipmentCreateSerializer
        return ShipmentSerializer

    def get_queryset(self):
        return (
            Shipment.objects
            .filter(user=self.request.user)
            .prefetch_related('events')
            .order_by('-created_at')
        )

    def create(self, request, *args, **kwargs):
        serializer = ShipmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        tracking_code = serializer.validated_data['tracking_code']
        freight_quote_id = serializer.validated_data.get('freight_quote_id')

        freight_quote = None
        if freight_quote_id:
            from apps.freight.models import FreightQuote
            try:
                freight_quote = FreightQuote.objects.get(id=freight_quote_id, user=request.user)
            except FreightQuote.DoesNotExist:
                pass

        shipment = TrackingService.register_shipment(
            user=request.user,
            tracking_code=tracking_code,
            freight_quote=freight_quote,
        )

        # Dispara busca de eventos imediatamente em background
        update_shipment_task.delay(str(shipment.id))

        return Response(ShipmentSerializer(shipment).data, status=status.HTTP_201_CREATED)


class ShipmentDetailView(generics.RetrieveAPIView):
    """GET /api/tracking/shipments/{id}/ — detalhes + histórico de eventos."""
    serializer_class = ShipmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Shipment.objects.filter(user=self.request.user).prefetch_related('events')


class ShipmentRefreshView(APIView):
    """
    POST /api/tracking/shipments/{id}/refresh/
    Força atualização de rastreio agora (fora do ciclo de polling).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            shipment = Shipment.objects.get(id=pk, user=request.user)
        except Shipment.DoesNotExist:
            return Response({'detail': 'Remessa não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        try:
            result = TrackingService.update_shipment(str(shipment.id))
        except Exception:
            logger.exception('Erro ao forçar atualização de tracking para shipment=%s', pk)
            return Response(
                {'detail': 'Erro ao consultar transportadora.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        shipment.refresh_from_db()
        return Response({
            'new_events': result['new_events'],
            'current_status': result['current_status'],
            'shipment': ShipmentSerializer(shipment).data,
        })
