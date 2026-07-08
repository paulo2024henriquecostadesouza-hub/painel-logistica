import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, verbose_name='E-mail')
    full_name = models.CharField(max_length=150, verbose_name='Nome completo')
    document = models.CharField(max_length=18, blank=True, verbose_name='CPF/CNPJ')
    phone = models.CharField(max_length=20, blank=True, verbose_name='Telefone')
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.PROTECT,
        related_name='users',
        verbose_name='Tenant',
    )
    is_admin = models.BooleanField(default=False, verbose_name='É admin?')
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    # Campo reservado para 2FA (backlog — não habilitado no MVP)
    totp_secret = models.CharField(max_length=32, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        verbose_name = 'Usuário'
        verbose_name_plural = 'Usuários'
        indexes = [
            models.Index(fields=['tenant', 'email']),
        ]

    def __str__(self):
        return self.email
