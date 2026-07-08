from django.urls import path
from . import views

app_name = 'wallet'

urlpatterns = [
    path('balance/', views.WalletBalanceView.as_view(), name='balance'),
    path('statement/', views.LedgerEntryListView.as_view(), name='statement'),
    path('deposits/', views.DepositCreateView.as_view(), name='deposit'),
]
