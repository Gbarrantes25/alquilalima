from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Pago(models.Model):
    """
    Pago manual por Yape para activar una publicación 15 días.

    Flujo: se crea con referencia única -> el usuario paga por Yape ->
    sube la captura del voucher -> un administrador verifica -> la
    publicación se activa (o se rechaza con motivo).
    """

    class Concepto(models.TextChoices):
        PUBLICACION = 'publicacion', 'Publicación de inmueble'

    class Estado(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente de voucher'
        ENVIADO = 'enviado', 'Voucher enviado'
        VERIFICADO = 'verificado', 'Verificado'
        RECHAZADO = 'rechazado', 'Rechazado'

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE, related_name='pagos', verbose_name='usuario',
    )
    inmueble = models.ForeignKey(
        'properties.Inmueble',
        on_delete=models.CASCADE, related_name='pagos', verbose_name='inmueble',
    )
    concepto = models.CharField(
        'concepto', max_length=20,
        choices=Concepto.choices, default=Concepto.PUBLICACION,
    )
    referencia = models.CharField(
        'referencia', max_length=12, unique=True, db_index=True,
        help_text='Código único que el usuario escribe en su Yape, ej: PUB-8F3K9A.',
    )
    monto = models.DecimalField(
        'monto (S/)', max_digits=10, decimal_places=2,
        validators=[MinValueValidator(1)],
    )
    voucher = models.ImageField(
        'voucher (captura Yape)', upload_to='vouchers/%Y/%m/',
        blank=True, null=True,
    )
    estado = models.CharField(
        'estado', max_length=12, choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    creado_en = models.DateTimeField('creado', auto_now_add=True)
    voucher_subido_en = models.DateTimeField('voucher subido', blank=True, null=True)
    verificado_en = models.DateTimeField('verificado', blank=True, null=True)
    verificado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL, related_name='pagos_verificados',
        blank=True, null=True, verbose_name='verificado por',
    )
    nota_verificacion = models.TextField(
        'nota de verificación', blank=True,
        help_text='Motivo del rechazo o comentario del administrador.',
    )

    class Meta:
        verbose_name = 'pago'
        verbose_name_plural = 'pagos'
        ordering = ['-creado_en']

    def __str__(self):
        return f'{self.referencia} · S/ {self.monto} · {self.get_estado_display()}'
