def tenant_context(request):
    """Injeta o tenant atual em todos os templates."""
    tenant = getattr(request, 'tenant', None)
    if tenant is None and hasattr(request, 'user') and request.user.is_authenticated:
        tenant = getattr(request.user, 'tenant', None)
    return {'tenant': tenant}
