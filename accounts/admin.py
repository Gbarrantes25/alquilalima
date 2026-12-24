from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ('username', 'email', 'rol', 'telefono', 'dni',
                    'is_active', 'date_joined')
    list_filter = ('rol', 'is_active', 'is_superuser')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'dni')
    fieldsets = UserAdmin.fieldsets + (
        ('Datos de la plataforma', {
            'fields': ('rol', 'telefono', 'dni', 'foto_perfil'),
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Datos de la plataforma', {
            'fields': ('rol', 'telefono', 'dni'),
        }),
    )
