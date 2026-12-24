"""Variables disponibles en TODAS las plantillas (número Yape, campana...)."""
from django.conf import settings


def plataforma(request):
    contexto = {
        'YAPE_NUMERO': settings.YAPE_NUMERO,
        'YAPE_NOMBRE': settings.YAPE_NOMBRE,
    }
    usuario = request.user
    if usuario.is_authenticated:
        from notifications.models import Notificacion
        contexto['notificaciones_no_leidas'] = (
            Notificacion.objects.filter(usuario=usuario, leida=False).count()
        )
    else:
        contexto['notificaciones_no_leidas'] = 0
    return contexto
