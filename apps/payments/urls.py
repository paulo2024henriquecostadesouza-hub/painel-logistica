from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('webhooks/asaas/', views.AsaasWebhookView.as_view(), name='asaas-webhook'),
]
