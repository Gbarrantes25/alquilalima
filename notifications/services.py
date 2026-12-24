"""Helpers para crear notificaciones desde cualquier app."""
from django.db.models import Q

from .models import Notificacion


def crear_notificacion(usuario, titulo, mensaje, url=''):
    """Crea la notificación y la devuelve."""
    return Notificacion.objects.create(
        usuario=usuario, titulo=titulo, mensaje=mensaje, url=url,
    )


def notificar_equipo_admin(titulo, mensaje, url=''):
    """Avisa a todos los administradores (rol admin o superusuario)."""
    from accounts.models import Usuario
    admins = Usuario.objects.filter(Q(rol='admin') | Q(is_superuser=True))
    for admin in admins:
        crear_notificacion(admin, titulo, mensaje, url)
