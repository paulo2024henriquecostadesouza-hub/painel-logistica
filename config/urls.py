from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # REST API
    path('api/auth/', include('apps.accounts.urls')),
    path('api/wallet/', include('apps.wallet.urls')),
    path('api/payments/', include('apps.payments.urls')),
    path('api/freight/', include('apps.freight.urls')),
    path('api/tracking/', include('apps.tracking.urls')),

    # Web panel (session auth)
    path('', include('apps.panel.urls', namespace='panel')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
