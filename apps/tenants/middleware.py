class TenantMiddleware:
    """
    Injeta request.tenant em cada request.
    Prioridade: usuário autenticado > domínio do host > primeiro tenant ativo.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = self._resolve_tenant(request)
        return self.get_response(request)

    @staticmethod
    def _resolve_tenant(request):
        from apps.tenants.models import Tenant

        # 1. Usuário autenticado tem tenant definido
        if hasattr(request, 'user') and request.user.is_authenticated:
            return getattr(request.user, 'tenant', None)

        # 2. Tenta casar pelo domínio/subdomínio
        host = request.get_host().split(':')[0]
        tenant = Tenant.objects.filter(domain=host, is_active=True).first()
        if tenant:
            return tenant

        # 3. Fallback: primeiro tenant ativo (single-tenant no MVP)
        return Tenant.objects.filter(is_active=True).order_by('created_at').first()
