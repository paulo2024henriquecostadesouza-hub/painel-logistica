from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'full_name', 'tenant', 'is_admin', 'is_active', 'created_at']
    list_filter = ['is_admin', 'is_active', 'tenant']
    search_fields = ['email', 'full_name', 'document']
    ordering = ['-created_at']
    readonly_fields = ['id', 'created_at', 'updated_at']

    fieldsets = (
        (None, {'fields': ('id', 'email', 'password')}),
        ('Dados pessoais', {'fields': ('full_name', 'document', 'phone')}),
        ('Configurações', {'fields': ('tenant', 'is_admin', 'is_active', 'is_staff', 'is_superuser')}),
        ('Datas', {'fields': ('created_at', 'updated_at', 'last_login')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'tenant', 'password1', 'password2'),
        }),
    )
