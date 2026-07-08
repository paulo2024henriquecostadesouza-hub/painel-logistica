from django.urls import path
from . import views

app_name = 'panel'

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('cadastro/', views.RegisterView.as_view(), name='register'),

    # Carteira
    path('carteira/', views.WalletView.as_view(), name='wallet'),
    path('carteira/deposito/', views.DepositView.as_view(), name='deposit'),

    # Frete
    path('frete/', views.FreightView.as_view(), name='freight'),

    # Rastreio
    path('rastreio/', views.TrackingView.as_view(), name='tracking'),
    path('rastreio/<uuid:pk>/', views.ShipmentDetailView.as_view(), name='shipment-detail'),
]
