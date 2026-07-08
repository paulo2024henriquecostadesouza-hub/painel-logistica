from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email é obrigatório.')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_admin', True)
        extra_fields.setdefault('is_active', True)

        if not extra_fields.get('tenant'):
            from apps.tenants.models import Tenant
            tenant, _ = Tenant.objects.get_or_create(
                slug='default',
                defaults={'name': 'Default Tenant'},
            )
            extra_fields['tenant'] = tenant

        return self.create_user(email, password, **extra_fields)
