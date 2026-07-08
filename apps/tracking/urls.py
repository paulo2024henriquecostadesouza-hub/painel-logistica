from django.urls import path
from . import views

app_name = 'tracking'

urlpatterns = [
    path('shipments/', views.ShipmentListCreateView.as_view(), name='shipment-list-create'),
    path('shipments/<uuid:pk>/', views.ShipmentDetailView.as_view(), name='shipment-detail'),
    path('shipments/<uuid:pk>/refresh/', views.ShipmentRefreshView.as_view(), name='shipment-refresh'),
]
