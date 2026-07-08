from rest_framework.permissions import BasePermission


class IsAdminUser(BasePermission):
    """Apenas usuários com is_admin=True."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class IsSameTenant(BasePermission):
    """Garante que o objeto pertence ao mesmo tenant do usuário autenticado."""
    def has_object_permission(self, request, view, obj):
        tenant = getattr(obj, 'tenant', None)
        if tenant is None and hasattr(obj, 'user'):
            tenant = getattr(obj.user, 'tenant', None)
        if tenant is None and hasattr(obj, 'wallet'):
            tenant = getattr(obj.wallet.user, 'tenant', None)
        return tenant == request.user.tenant


class IsOwner(BasePermission):
    """Apenas o próprio dono do objeto."""
    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, 'user', None)
        return owner == request.user
