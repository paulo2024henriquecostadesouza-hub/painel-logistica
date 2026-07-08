"""
Tasks Celery do app wallet.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def verify_wallet_integrity_task(self, wallet_id: str):
    """Verifica integridade do cached_balance vs ledger. Agendar via Celery Beat."""
    from .services import WalletService
    try:
        result = WalletService.verify_integrity(wallet_id)
        if not result['match']:
            logger.error('Integridade falhou para wallet=%s: %s', wallet_id, result)
        return result
    except Exception as exc:
        logger.exception('Erro ao verificar integridade da wallet=%s', wallet_id)
        raise self.retry(exc=exc, countdown=60)


@shared_task
def verify_all_wallet_integrity():
    """
    Celery Beat: verifica integridade de todas as carteiras.
    Roda diariamente às 02:00 conforme CELERY_BEAT_SCHEDULE.
    """
    from .models import Wallet
    wallet_ids = list(Wallet.objects.values_list('id', flat=True))
    for wallet_id in wallet_ids:
        verify_wallet_integrity_task.delay(str(wallet_id))
    logger.info('Integridade: %d carteiras enfileiradas para verificação.', len(wallet_ids))
    return {'dispatched': len(wallet_ids)}


@shared_task
def notify_deposit_confirmed(user_id: str, amount: str):
    """Notifica o usuário que o depósito foi confirmado."""
    from django.contrib.auth import get_user_model
    from django.core.mail import send_mail
    from django.conf import settings

    User = get_user_model()
    try:
        user = User.objects.get(id=user_id)
        send_mail(
            subject='Depósito confirmado',
            message=f'Olá {user.full_name},\n\nSeu depósito de R$ {amount} foi confirmado com sucesso.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
    except Exception:
        logger.exception('Falha ao notificar depósito para user=%s', user_id)
