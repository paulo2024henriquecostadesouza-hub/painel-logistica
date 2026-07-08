import uuid
from django.db import models


class Tenant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, verbose_name='Nome')
    slug = models.SlugField(unique=True, help_text='Identificador único (ex: minha-empresa)')
    domain = models.CharField(
        max_length=253, blank=True,
        help_text='Subdomínio ou domínio customizado (ex: clientes.minhaempresa.com.br)',
    )
    logo = models.ImageField(upload_to='tenants/logos/', blank=True)
    primary_color = models.CharField(max_length=7, default='#1a73e8', help_text='Cor primária em hex')
    secondary_color = models.CharField(max_length=7, default='#fbbc04', help_text='Cor secundária em hex')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Tenant'
        verbose_name_plural = 'Tenants'

    def __str__(self):
        return self.name
