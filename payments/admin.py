from django.contrib import admin

from .models import Pago


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('referencia', 'usuario', 'inmueble', 'monto', 'estado',
                    'voucher_subido_en', 'verificado_en')
    list_filter = ('estado', 'concepto')
    search_fields = ('referencia', 'usuario__username',
                     'inmueble__titulo')
    readonly_fields = ('creado_en', 'voucher_subido_en', 'verificado_en')
    date_hierarchy = 'creado_en'
