"""Lógica de negocio de inmuebles (precios de publicación, privacidad, filtros)."""
import math
import random
from datetime import timedelta
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from notifications.services import crear_notificacion
from .models import Inmueble


# ---------------------------------------------------------------------------
# Tarifas de publicación (PDF: S/20 cuarto/depto, S/100 casa, S/200 venta)
# ---------------------------------------------------------------------------
def calcular_precio_publicacion(tipo_operacion, tipo_inmueble):
    """Tarifa única según operación y tipo de inmueble."""
    if tipo_operacion == Inmueble.Operacion.VENTA:
        return Decimal('200.00')
    if tipo_inmueble == Inmueble.Tipo.CASA:
        return Decimal('100.00')
    return Decimal('20.00')


# ---------------------------------------------------------------------------
# Privacidad de ubicación
# ---------------------------------------------------------------------------
def desplazar_coordenadas(latitud, longitud, metros=150):
    """
    Devuelve coordenadas desplazadas al azar dentro de un radio de ~`metros`.

    El mapa público usa estas coordenadas: nadie ve la puerta exacta del
    inmueble, solo la manzana aproximada.
    """
    angulo = random.uniform(0, 2 * math.pi)
    # Radio con distribución uniforme sobre el disco (más denso al centro).
    radio = metros * math.sqrt(random.random())
    delta_lat = radio / 111_320.0
    delta_lng = radio / (
        111_320.0 * math.cos(math.radians(float(latitud)))
    )
    lat = float(latitud) + delta_lat * math.sin(angulo)
    lng = float(longitud) + delta_lng * math.cos(angulo)
    return round(lat, 6), round(lng, 6)


# ---------------------------------------------------------------------------
# Consultas públicas
# ---------------------------------------------------------------------------
def publicaciones_activas():
    """Solo lo que debe ver el público: activa y aún no expirada."""
    return Inmueble.objects.filter(
        estado=Inmueble.Estado.ACTIVA,
        fecha_expiracion__gt=timezone.now(),
    )


def aplicar_filtros(queryset, parametros):
    """Filtra un queryset de inmuebles según los GET de búsqueda."""
    texto = (parametros.get('q') or '').strip()
    if texto:
        queryset = queryset.filter(
            Q(titulo__icontains=texto) | Q(descripcion__icontains=texto)
        )

    distrito = (parametros.get('distrito') or '').strip()
    if distrito:
        queryset = queryset.filter(distrito=distrito)

    operacion = (parametros.get('operacion') or '').strip()
    if operacion in Inmueble.Operacion.values:
        queryset = queryset.filter(tipo_operacion=operacion)

    tipo = (parametros.get('tipo') or '').strip()
    if tipo in Inmueble.Tipo.values:
        queryset = queryset.filter(tipo_inmueble=tipo)

    try:
        precio_min = float(parametros.get('precio_min') or '')
        queryset = queryset.filter(precio__gte=precio_min)
    except (TypeError, ValueError):
        pass

    try:
        precio_max = float(parametros.get('precio_max') or '')
        queryset = queryset.filter(precio__lte=precio_max)
    except (TypeError, ValueError):
        pass

    try:
        habitaciones_min = int(parametros.get('habitaciones_min') or '')
        queryset = queryset.filter(habitaciones__gte=habitaciones_min)
    except (TypeError, ValueError):
        pass

    try:
        banos_min = int(parametros.get('banos_min') or '')
        queryset = queryset.filter(banos__gte=banos_min)
    except (TypeError, ValueError):
        pass

    return queryset.distinct()


# ---------------------------------------------------------------------------
# Expiración (enfoque "perezoso" + tarea programada)
# ---------------------------------------------------------------------------
def marcar_expirada(inmueble):
    """Pasa un inmueble activo vencido a 'expirada' y avisa al dueño."""
    inmueble.estado = Inmueble.Estado.EXPIRADA
    inmueble.save(update_fields=['estado'])
    crear_notificacion(
        inmueble.propietario,
        'Tu publicación expiró',
        f'"{inmueble.titulo}" ya no aparece en la búsqueda. '
        'Puedes republicarla desde "Mis publicaciones" realizando un nuevo pago.',
        url='/inmuebles/mis-publicaciones/',
    )
    return inmueble


def expirar_publicaciones_vencidas():
    """Cron: pasa a 'expirada' todas las activas con fecha pasada."""
    vencidas = Inmueble.objects.filter(
        estado=Inmueble.Estado.ACTIVA,
        fecha_expiracion__lte=timezone.now(),
    ).select_related('propietario')
    for inmueble in vencidas:
        marcar_expirada(inmueble)
    return vencidas.count()
