"""Vistas de inmuebles: búsqueda con mapa, detalle, crear/editar/eliminar."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import InmuebleForm, validar_fotos_subidas
from .models import DISTRITOS_LIMA, Foto, Inmueble
from .services import (aplicar_filtros, marcar_expirada,
                       publicaciones_activas)

PAGINA_RESULTADOS = 12


# ---------------------------------------------------------------------------
# Búsqueda pública (página completa + fragmento HTMX)
# ---------------------------------------------------------------------------
def buscar(request):
    """
    Página de búsqueda: mapa Leaflet + filtros + resultados.

    Si la petición viene de HTMX (cambio de filtro o paginación) devuelve
    solo el fragmento con los resultados; si es directa, la página completa.
    """
    queryset = aplicar_filtros(publicaciones_activas(), request.GET)
    paginator = Paginator(queryset, PAGINA_RESULTADOS)
    pagina = paginator.get_page(request.GET.get('page'))

    # Parámetros actuales (sin page) para enlaces de paginación.
    parametros = request.GET.copy()
    parametros.pop('page', None)

    contexto = {
        'page_obj': pagina,
        'querystring': parametros.urlencode(),
        'total_resultados': paginator.count,
        'distritos': DISTRITOS_LIMA,
    }
    if request.headers.get('HX-Request'):
        return render(request, 'properties/fragments/resultados.html', contexto)
    return render(request, 'properties/mapa.html', contexto)


def geojson(request):
    """
    Endpoint para el mapa: solo publicaciones activas y no expiradas,
    con coordenadas PÚBLICAS (desplazadas ~150 m).
    """
    queryset = aplicar_filtros(publicaciones_activas(), request.GET)
    features = []
    for inmueble in queryset:
        features.append({
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [
                    float(inmueble.longitud_publica),
                    float(inmueble.latitud_publica),
                ],
            },
            'properties': {
                'id': inmueble.pk,
                'titulo': inmueble.titulo,
                'precio': float(inmueble.precio),
                'operacion': inmueble.tipo_operacion,
                'tipo': inmueble.get_tipo_inmueble_display(),
                'distrito': inmueble.distrito,
                'habitaciones': inmueble.habitaciones,
                'url': f'/inmuebles/{inmueble.pk}/',
            },
        })
    return JsonResponse({'type': 'FeatureCollection', 'features': features})


# ---------------------------------------------------------------------------
# Detalle
# ---------------------------------------------------------------------------
def detalle(request, pk):
    """Ficha pública del inmueble (o privada si el dueño la consulta)."""
    inmueble = get_object_or_404(
        Inmueble.objects.select_related('propietario'), pk=pk,
    )
    es_dueno = request.user.is_authenticated and (
        inmueble.propietario_id == request.user.pk
    )
    es_admin = request.user.is_authenticated and request.user.es_admin

    if not (inmueble.esta_publicamente_visible or es_dueno or es_admin):
        raise Http404('Publicación no disponible.')

    # Expiración perezosa: si ya venció, se actualiza al verla.
    if inmueble.esta_vencida:
        marcar_expirada(inmueble)
        inmueble.refresh_from_db()

    return render(request, 'properties/detalle.html', {
        'inmueble': inmueble,
        'fotos': list(inmueble.fotos.all()),
        'es_dueno': es_dueno,
    })


# ---------------------------------------------------------------------------
# Panel del arrendador
# ---------------------------------------------------------------------------
@login_required
def mis_publicaciones(request):
    """Lista de todas las publicaciones del usuario con sus estados."""
    inmuebles = (
        Inmueble.objects.filter(propietario=request.user)
        .prefetch_related('fotos')
    )
    return render(request, 'properties/mis_publicaciones.html', {
        'inmuebles': inmuebles,
    })


@login_required
def crear(request):
    """Crea un inmueble en estado 'borrador' (sin costo)."""
    if request.method == 'POST':
        form = InmuebleForm(request.POST)
        archivos, error = validar_fotos_subidas(request.FILES.getlist('fotos'))
        if form.is_valid() and not error:
            inmueble = form.save(commit=False)
            inmueble.propietario = request.user
            inmueble.estado = Inmueble.Estado.BORRADOR
            inmueble.save()
            for indice, archivo in enumerate(archivos):
                Foto.objects.create(
                    inmueble=inmueble, imagen=archivo, orden=indice,
                )
            messages.success(
                request,
                'Inmueble guardado como borrador. Cuando quieras publicarlo, '
                'realiza el pago correspondiente desde "Mis publicaciones".',
            )
            return redirect('properties:mis-publicaciones')
        if error:
            messages.error(request, error)
    else:
        form = InmuebleForm()
    return render(request, 'properties/formulario.html', {
        'form': form, 'es_edicion': False,
    })


@login_required
def editar(request, pk):
    """Edita un inmueble propio (se bloquea mientras está en verificación)."""
    inmueble = get_object_or_404(Inmueble, pk=pk, propietario=request.user)
    if inmueble.estado == Inmueble.Estado.PENDIENTE_VERIFICACION:
        messages.warning(
            request,
            'No se puede editar mientras el pago está en verificación.',
        )
        return redirect('properties:mis-publicaciones')

    if request.method == 'POST':
        form = InmuebleForm(request.POST, instance=inmueble)
        archivos, error = validar_fotos_subidas(request.FILES.getlist('fotos'))
        if form.is_valid() and not error:
            form.save()
            for indice, archivo in enumerate(archivos):
                Foto.objects.create(
                    inmueble=inmueble, imagen=archivo,
                    orden=inmueble.fotos.count() + indice,
                )
            # Eliminar las fotos marcadas con casilla.
            for foto_id in request.POST.getlist('fotos_eliminar'):
                Foto.objects.filter(
                    pk=foto_id, inmueble=inmueble,
                ).delete()
            messages.success(request, 'Cambios guardados correctamente.')
            return redirect('properties:mis-publicaciones')
        if error:
            messages.error(request, error)
    else:
        form = InmuebleForm(instance=inmueble)
    return render(request, 'properties/formulario.html', {
        'form': form, 'es_edicion': True, 'inmueble': inmueble,
    })


@login_required
def eliminar(request, pk):
    """Elimina un borrador (o algo expirado/rechazado) propio."""
    inmueble = get_object_or_404(Inmueble, pk=pk, propietario=request.user)
    if request.method == 'POST':
        if inmueble.estado in (
            Inmueble.Estado.BORRADOR, Inmueble.Estado.EXPIRADA,
            Inmueble.Estado.RECHAZADA,
        ):
            titulo = inmueble.titulo
            inmueble.delete()
            messages.success(request, f'Se eliminó "{titulo}".')
        else:
            messages.error(
                request,
                'Solo se pueden eliminar borradores, expirados o rechazados.',
            )
    return redirect('properties:mis-publicaciones')
