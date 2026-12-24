"""
Lógica del flujo de pago Yape (PDF §4).

Regla de oro: toda transición de estado pasa por aquí, dentro de
`transaction.atomic` y con `select_for_update`, para que nunca se active
una publicación dos veces ni se verifique un pago ya procesado.
"""
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from notifications.services import crear_notificacion, notificar_equipo_admin
from properties.models import Inmueble
from properties.services import calcular_precio_publicacion
from .models import Pago

#: Alfabeto sin caracteres ambiguos (sin 0/O, 1/I) para referencias.
ALFABETO = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
PREFIJO = 'PUB-'


def generar_referencia():
    """Genera una referencia única tipo PUB-8F3K9A."""
    for _ in range(30):
        codigo = PREFIJO + ''.join(secrets.choice(ALFABETO) for _ in range(6))
        if not Pago.objects.filter(referencia=codigo).exists():
            return codigo
    raise RuntimeError('No se pudo generar una referencia única.')


@transaction.atomic
def iniciar_pago_publicacion(inmueble, usuario):
    """
    Crea (o reutiliza) el pago de publicación de un inmueble.

    Estados permitidos del inmueble: borrador, rechazada o expirada
    (republicación). Devuelve el Pago con la referencia Yape a mostrar.
    """
    inmueble = Inmueble.objects.select_for_update().get(pk=inmueble.pk)

    if inmueble.propietario_id != usuario.pk:
        raise PermissionDenied('Este inmueble no te pertenece.')

    # Si ya hay un pago en curso para este inmueble, se continúa con él.
    pago_en_curso = Pago.objects.filter(
        inmueble=inmueble,
        estado__in=(Pago.Estado.PENDIENTE, Pago.Estado.ENVIADO),
    ).first()
    if pago_en_curso is not None:
        return pago_en_curso

    if inmueble.estado not in (
        Inmueble.Estado.BORRADOR, Inmueble.Estado.RECHAZADA,
        Inmueble.Estado.EXPIRADA,
    ):
        raise ValidationError(
            'El inmueble no necesita pago en este momento (revisa su estado).'
        )

    monto = calcular_precio_publicacion(
        inmueble.tipo_operacion, inmueble.tipo_inmueble,
    )
    pago = Pago.objects.create(
        usuario=usuario,
        inmueble=inmueble,
        concepto=Pago.Concepto.PUBLICACION,
        referencia=generar_referencia(),
        monto=monto,
    )
    inmueble.estado = Inmueble.Estado.PENDIENTE_PAGO
    inmueble.save(update_fields=['estado'])

    crear_notificacion(
        usuario,
        'Publicación pendiente de pago',
        f'Paga S/ {monto} por Yape con la referencia {pago.referencia} '
        'y sube la captura para activar tu publicación por '
        f'{settings.DIAS_ACTIVOS} días.',
        url=reverse('payments:detalle', args=[pago.referencia]),
    )
    return pago


@transaction.atomic
def registrar_voucher(pago, usuario, archivo):
    """Adjunta la captura Yape y pone el pago/inmueble en verificación."""
    pago = Pago.objects.select_for_update().select_related(
        'inmueble', 'usuario',
    ).get(pk=pago.pk)

    if pago.usuario_id != usuario.pk:
        raise PermissionDenied('Este pago no te pertenece.')
    if pago.estado != Pago.Estado.PENDIENTE:
        raise ValidationError('Este pago ya fue enviado o procesado.')

    pago.voucher = archivo
    pago.estado = Pago.Estado.ENVIADO
    pago.voucher_subido_en = timezone.now()
    pago.save()

    inmueble = Inmueble.objects.select_for_update().get(pk=pago.inmueble_id)
    inmueble.estado = Inmueble.Estado.PENDIENTE_VERIFICACION
    inmueble.save(update_fields=['estado'])

    notificar_equipo_admin(
        'Nuevo comprobante para verificar',
        f'{usuario} subió el voucher del pago {pago.referencia} '
        f'(S/ {pago.monto}) por "{inmueble.titulo}".',
        url=reverse('payments:panel'),
    )
    return pago


@transaction.atomic
def verificar_pago(pago, admin, aprobar, nota=''):
    """
    Decisión del administrador sobre un voucher.

    Si se aprueba: pago -> verificado, inmueble -> activa durante
    DIAS_ACTIVOS (15 por defecto). Si se rechaza: pago -> rechazado
    (con motivo) e inmueble -> rechazada.
    """
    pago = Pago.objects.select_for_update().select_related(
        'inmueble', 'usuario',
    ).get(pk=pago.pk)

    if pago.estado != Pago.Estado.ENVIADO:
        raise ValidationError('Este pago ya fue procesado.')

    inmueble = Inmueble.objects.select_for_update().get(pk=pago.inmueble_id)
    ahora = timezone.now()

    pago.verificado_por = admin
    pago.verificado_en = ahora
    pago.nota_verificacion = nota

    if aprobar:
        pago.estado = Pago.Estado.VERIFICADO
        pago.save()
        inmueble.estado = Inmueble.Estado.ACTIVA
        inmueble.fecha_activacion = ahora
        inmueble.fecha_expiracion = ahora + timedelta(
            days=settings.DIAS_ACTIVOS,
        )
        inmueble.save(update_fields=[
            'estado', 'fecha_activacion', 'fecha_expiracion',
        ])
        crear_notificacion(
            pago.usuario,
            'Tu publicación está activa',
            f'"{inmueble.titulo}" aparece ahora en la búsqueda por '
            f'{settings.DIAS_ACTIVOS} días '
            f'(hasta el {inmueble.fecha_expiracion:%d/%m/%Y}).',
            url=reverse('properties:detalle', args=[inmueble.pk]),
        )
    else:
        pago.estado = Pago.Estado.RECHAZADO
        pago.save()
        inmueble.estado = Inmueble.Estado.RECHAZADA
        inmueble.save(update_fields=['estado'])
        crear_notificacion(
            pago.usuario,
            'Tu pago fue rechazado',
            f'El comprobante del pago {pago.referencia} no pasó la '
            f'verificación. Motivo: {nota or "sin detalle"}. '
            'Puedes iniciar un nuevo pago desde "Mis publicaciones".',
            url=reverse('payments:detalle', args=[pago.referencia]),
        )
    return pago
