"""Vistas del flujo de pago: iniciar, subir voucher, panel de verificación."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from properties.models import Inmueble
from .forms import VoucherForm
from .models import Pago
from .services import (iniciar_pago_publicacion, registrar_voucher,
                       verificar_pago)


def solo_admin(vista):
    """Decorator: permite el acceso solo a administradores."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.es_admin):
            raise PermissionDenied('Sección reservada a administradores.')
        return vista(request, *args, **kwargs)
    return envoltura


# ---------------------------------------------------------------------------
# Arrendador
# ---------------------------------------------------------------------------
@login_required
def iniciar(request, inmueble_id):
    """POST: crea (o retoma) el pago de publicación de un inmueble."""
    if request.method != 'POST':
        return redirect('properties:mis-publicaciones')
    inmueble = get_object_or_404(Inmueble, pk=inmueble_id,
                                 propietario=request.user)
    try:
        pago = iniciar_pago_publicacion(inmueble, request.user)
    except ValidationError as error:
        messages.error(request, error.message)
        return redirect('properties:mis-publicaciones')
    return redirect('payments:detalle', pago.referencia)


@login_required
def detalle(request, referencia):
    """Página Yape: monto, número, referencia única y subida del voucher."""
    pago = get_object_or_404(
        Pago.objects.select_related('inmueble', 'usuario'),
        referencia=referencia,
    )
    if pago.usuario_id != request.user.pk and not request.user.es_admin:
        raise PermissionDenied('Este pago no te pertenece.')

    form = VoucherForm()
    if request.method == 'POST' and pago.estado == Pago.Estado.PENDIENTE:
        form = VoucherForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                registrar_voucher(pago, request.user,
                                  form.cleaned_data['voucher'])
                messages.success(
                    request,
                    'Comprobante recibido. Un administrador lo verificará '
                    'en menos de 24 horas.',
                )
                return redirect('payments:detalle', pago.referencia)
            except ValidationError as error:
                form.add_error(None, error.message)
    return render(request, 'payments/pagar.html', {
        'pago': pago, 'form': form,
    })


@login_required
def historial(request):
    """Historial de pagos del usuario."""
    pagos = Pago.objects.filter(usuario=request.user).select_related('inmueble')
    paginator = Paginator(pagos, 15)
    pagina = paginator.get_page(request.GET.get('page'))
    return render(request, 'payments/historial.html', {'page_obj': pagina})


# ---------------------------------------------------------------------------
# Administrador
# ---------------------------------------------------------------------------
@solo_admin
def panel(request):
    """Bandeja de verificación: vouchers enviados esperando decisión."""
    pendientes = (
        Pago.objects.filter(estado=Pago.Estado.ENVIADO)
        .select_related('inmueble', 'usuario')
        .order_by('voucher_subido_en')
    )
    recientes = (
        Pago.objects.filter(estado__in=(Pago.Estado.VERIFICADO,
                                        Pago.Estado.RECHAZADO))
        .select_related('inmueble', 'usuario')
        .order_by('-verificado_en')[:20]
    )
    return render(request, 'payments/panel_admin.html', {
        'pendientes': pendientes,
        'recientes': recientes,
    })


@solo_admin
def procesar(request, pago_id):
    """POST del panel: verificar y activar, o rechazar con motivo."""
    if request.method != 'POST':
        return redirect('payments:panel')
    pago = get_object_or_404(Pago, pk=pago_id)
    aprobar = request.POST.get('decision') == 'aprobar'
    nota = (request.POST.get('nota') or '').strip()
    if not aprobar and not nota:
        messages.error(
            request,
            'Para rechazar escribe el motivo en el campo de nota.',
        )
        return redirect('payments:panel')
    try:
        verificar_pago(pago, request.user, aprobar, nota)
    except ValidationError as error:
        messages.error(request, error.message)
        return redirect('payments:panel')

    if aprobar:
        messages.success(
            request,
            f'Pago {pago.referencia} verificado: "{pago.inmueble.titulo}" '
            'queda activo 15 días.',
        )
    else:
        messages.info(request, f'Pago {pago.referencia} rechazado.')
    return redirect('payments:panel')
