from django.urls import path
from . import views

app_name = 'freight'

urlpatterns = [
    path('quotes/', views.FreightQuoteCreateView.as_view(), name='quote-create'),
    path('quotes/history/', views.FreightQuoteHistoryView.as_view(), name='quote-history'),
    path('quotes/<uuid:pk>/admin/', views.FreightQuoteAdminDetailView.as_view(), name='quote-admin-detail'),
]
