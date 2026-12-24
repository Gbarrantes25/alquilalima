from django.contrib import admin

from .models import Foto, Inmueble


class FotoInline(admin.TabularInline):
    model = Foto
    extra = 0


@admin.register(Inmueble)
class InmuebleAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'propietario', 'distrito', 'tipo_operacion',
                    'tipo_inmueble', 'precio', 'estado', 'fecha_expiracion')
    list_filter = ('estado', 'distrito', 'tipo_operacion', 'tipo_inmueble')
    search_fields = ('titulo', 'descripcion', 'propietario__username')
    date_hierarchy = 'fecha_creacion'
    inlines = [FotoInline]
    readonly_fields = ('fecha_creacion', 'fecha_activacion',
                       'fecha_expiracion')
