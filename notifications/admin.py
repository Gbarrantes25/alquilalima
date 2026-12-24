from django.contrib import admin

from .models import Notificacion


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'usuario', 'leida', 'creado_en')
    list_filter = ('leida',)
    search_fields = ('titulo', 'mensaje', 'usuario__username')
    date_hierarchy = 'creado_en'
