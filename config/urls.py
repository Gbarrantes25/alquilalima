"""Rutas principales del proyecto AlquilaLima."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'AlquilaLima · Administración'
admin.site.site_title = 'AlquilaLima'
admin.site.index_title = 'Panel de administración'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('cuentas/', include('accounts.urls')),
    path('inmuebles/', include('properties.urls')),
    path('pagos/', include('payments.urls')),
    path('notificaciones/', include('notifications.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
