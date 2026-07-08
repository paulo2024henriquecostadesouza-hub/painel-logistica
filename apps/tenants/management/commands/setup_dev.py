"""
python manage.py setup_dev

Cria dados iniciais para desenvolvimento:
  - Tenant padrão
  - Usuário admin
  - Usuário cliente com carteira
  - Margem de frete global de exemplo (15%)
"""
from decimal import Decimal
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Configura dados iniciais para ambiente de desenvolvimento'

    def handle(self, *args, **options):
        from apps.tenants.models import Tenant
        from apps.freight.models import FreightMargin
        from django.contrib.auth import get_user_model
        from apps.wallet.models import Wallet

        User = get_user_model()

        # 1. Tenant padrão
        tenant, created = Tenant.objects.get_or_create(
            slug='default',
            defaults={
                'name': 'Logística Demo',
                'primary_color': '#1a73e8',
                'secondary_color': '#fbbc04',
                'is_active': True,
            },
        )
        self.stdout.write(f'Tenant: {tenant.name} ({"criado" if created else "já existe"})')

        # 2. Admin
        if not User.objects.filter(email='admin@logistica.com').exists():
            admin = User.objects.create_superuser(
                email='admin@logistica.com',
                password='admin123',
                full_name='Administrador',
                tenant=tenant,
            )
            self.stdout.write(f'Admin criado: {admin.email}')
        else:
            self.stdout.write('Admin: já existe')

        # 3. Cliente de teste
        if not User.objects.filter(email='cliente@teste.com').exists():
            client = User.objects.create_user(
                email='cliente@teste.com',
                password='teste123',
                full_name='Cliente Teste',
                document='123.456.789-00',
                phone='(11) 99999-9999',
                tenant=tenant,
            )
            Wallet.objects.get_or_create(user=client, defaults={'tenant': tenant})
            self.stdout.write(f'Cliente criado: {client.email}')
        else:
            self.stdout.write('Cliente: já existe')

        # 4. Margem global de frete (15%)
        margin, created = FreightMargin.objects.get_or_create(
            tenant=tenant,
            user=None,
            defaults={
                'markup_percent': Decimal('15.00'),
                'markup_fixed': Decimal('0.00'),
                'is_active': True,
            },
        )
        self.stdout.write(
            f'Margem global de frete: {margin.markup_percent}% '
            f'({"criada" if created else "já existe"})'
        )

        self.stdout.write(self.style.SUCCESS('\nSetup concluído!'))
        self.stdout.write('  Admin:   admin@logistica.com  / admin123')
        self.stdout.write('  Cliente: cliente@teste.com    / teste123')
        self.stdout.write('  Painel:  http://localhost:8000')
        self.stdout.write('  Admin:   http://localhost:8000/admin/')
