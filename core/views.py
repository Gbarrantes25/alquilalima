"""Vistas compartidas: portada, chequeo de salud y tarea de expiración."""
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from properties.models import Inmueble
from properties.services import expirar_publicaciones_vencidas, publicaciones_activas


def home(request):
    """Portada: estadísticas simples + últimas publicaciones activas."""
    activas = publicaciones_activas()
    ultimas = activas.order_by('-fecha_activacion', '-fecha_creacion')[:6]
    contexto = {
        'total_activas': activas.count(),
        'distritos_cubiertos': activas.values('distrito').distinct().count(),
        'ultimas': ultimas,
    }
    return render(request, 'core/home.html', contexto)


@require_GET
def salud(request):
    """Endpoint de salud que Render/Railway usan como health check."""
    return JsonResponse({'estado': 'ok'})


@require_GET
def cron_expirar(request):
    """
    Marca como 'expirada' toda publicación activa que pasó su fecha de fin.

    Protegido con token para llamarlo gratis desde cron-job.org:
        GET /cron/expirar/?token=<CRON_TOKEN>
    También se puede ejecutar manualmente:
        python manage.py expirar_publicaciones
    """
    token = request.GET.get('token', '')
    if not settings.CRON_TOKEN or token != settings.CRON_TOKEN:
        return JsonResponse({'error': 'token inválido'}, status=403)
    cantidad = expirar_publicaciones_vencidas()
    return JsonResponse({'expiradas': cantidad})
