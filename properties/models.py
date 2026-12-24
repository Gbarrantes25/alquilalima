from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

#: Distritos de Lima Metropolitana y Callao cubiertos por la plataforma.
DISTRITOS_LIMA = [
    'Ancón', 'Ate', 'Barranco', 'Bellavista', 'Breña', 'Callao',
    'Carabayllo', 'Cercado de Lima', 'Chaclacayo', 'Chorrillos', 'Comas',
    'El Agustino', 'Independencia', 'Jesús María', 'La Molina',
    'La Perla', 'La Victoria', 'Lince', 'Los Olivos', 'Magdalena del Mar',
    'Miraflores', 'Pueblo Libre', 'Puente Piedra', 'Rímac', 'San Borja',
    'San Isidro', 'San Juan de Lurigancho', 'San Juan de Miraflores',
    'San Luis', 'San Martín de Porres', 'Santa Anita', 'Santiago de Surco',
    'Surquillo', 'Ventanilla', 'Villa El Salvador',
    'Villa María del Triunfo',
]


class Inmueble(models.Model):
    """
    Inmueble publicado por un arrendador.

    Ciclo de vida (campo `estado`):
      borrador -> pendiente_pago -> pendiente_verificacion -> activa
                                                             -> expirada
                                        (rechazo)          -> rechazada
    La ubicación exacta nunca se muestra al público: se guardan
    coordenadas "públicas" desplazadas ~150 m (ver services.py).
    """

    class Operacion(models.TextChoices):
        ALQUILER = 'alquiler', 'Alquiler'
        VENTA = 'venta', 'Venta'

    class Tipo(models.TextChoices):
        HABITACION = 'habitacion', 'Habitación'
        DEPARTAMENTO = 'departamento', 'Departamento'
        CASA = 'casa', 'Casa'

    class Estado(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        PENDIENTE_PAGO = 'pendiente_pago', 'Pendiente de pago'
        PENDIENTE_VERIFICACION = 'pendiente_verificacion', 'En verificación'
        ACTIVA = 'activa', 'Activa'
        EXPIRADA = 'expirada', 'Expirada'
        RECHAZADA = 'rechazada', 'Rechazada'

    propietario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='inmuebles',
        verbose_name='propietario',
    )
    titulo = models.CharField('título', max_length=120)
    descripcion = models.TextField('descripción')

    tipo_operacion = models.CharField(
        'operación', max_length=12,
        choices=Operacion.choices, default=Operacion.ALQUILER,
    )
    tipo_inmueble = models.CharField(
        'tipo de inmueble', max_length=14,
        choices=Tipo.choices, default=Tipo.DEPARTAMENTO,
    )
    precio = models.DecimalField(
        'precio (S/)', max_digits=10, decimal_places=2,
        help_text='Mensual si es alquiler; total si es venta.',
    )

    distrito = models.CharField(
        'distrito', max_length=40,
        choices=[(d, d) for d in DISTRITOS_LIMA],
    )
    direccion_referencia = models.CharField(
        'referencia de dirección', max_length=200,
        help_text='Solo una referencia vaga, ej: "Alt. Cdra. 12 Av. Arequipa". '
                  'La dirección exacta la compartes por chat con los interesados.',
    )

    # Ubicación exacta (privada) y pública (desplazada ~150 m).
    latitud = models.DecimalField(
        'latitud', max_digits=9, decimal_places=6,
        validators=[MinValueValidator(-18.5), MaxValueValidator(-0.5)],
    )
    longitud = models.DecimalField(
        'longitud', max_digits=9, decimal_places=6,
        validators=[MinValueValidator(-82.0), MaxValueValidator(-68.0)],
    )
    latitud_publica = models.DecimalField(
        'latitud pública', max_digits=9, decimal_places=6, blank=True, null=True,
    )
    longitud_publica = models.DecimalField(
        'longitud pública', max_digits=9, decimal_places=6, blank=True, null=True,
    )

    habitaciones = models.PositiveSmallIntegerField('habitaciones', default=1)
    banos = models.PositiveSmallIntegerField('baños', default=1)
    area_m2 = models.PositiveSmallIntegerField(
        'área (m²)', default=0, help_text='0 si no aplica.',
    )
    estacionamientos = models.PositiveSmallIntegerField(
        'estacionamientos', default=0,
    )
    acepta_mascotas = models.BooleanField('acepta mascotas', default=False)

    estado = models.CharField(
        'estado', max_length=25, choices=Estado.choices,
        default=Estado.BORRADOR,
    )
    fecha_creacion = models.DateTimeField('creado', auto_now_add=True)
    fecha_activacion = models.DateTimeField('activado', blank=True, null=True)
    fecha_expiracion = models.DateTimeField(
        'expira', blank=True, null=True,
        help_text='Fecha en que la publicación deja de estar activa.',
    )

    class Meta:
        verbose_name = 'inmueble'
        verbose_name_plural = 'inmuebles'
        ordering = ['-fecha_creacion']
        indexes = [
            models.Index(fields=['estado', 'fecha_expiracion']),
            models.Index(fields=['distrito']),
        ]

    def __str__(self):
        return f'{self.titulo} ({self.distrito})'

    def save(self, *args, **kwargs):
        # Calcula UNA sola vez las coordenadas públicas (privacidad: ~150 m).
        if self.latitud and self.longitud and not self.latitud_publica:
            from .services import desplazar_coordenadas
            lat_pub, lng_pub = desplazar_coordenadas(self.latitud, self.longitud)
            self.latitud_publica = lat_pub
            self.longitud_publica = lng_pub
        super().save(*args, **kwargs)

    # ------------------------------------------------------------------
    # Propiedades de conveniencia para plantillas
    # ------------------------------------------------------------------
    @property
    def primera_foto(self):
        return self.fotos.first()

    @property
    def esta_vencida(self):
        return (
            self.estado == self.Estado.ACTIVA
            and self.fecha_expiracion is not None
            and self.fecha_expiracion <= timezone.now()
        )

    @property
    def dias_restantes(self):
        if self.estado != self.Estado.ACTIVA or not self.fecha_expiracion:
            return None
        diferencia = self.fecha_expiracion - timezone.now()
        return max(diferencia.days, 0)

    @property
    def precio_mostrar(self):
        """S/ 850/mes para alquiler; S/ 95,000 para venta."""
        if self.tipo_operacion == self.Operacion.VENTA:
            return f'S/ {self.precio:,.0f}'
        return f'S/ {self.precio:,.0f}/mes'

    @property
    def esta_publicamente_visible(self):
        return (
            self.estado == self.Estado.ACTIVA
            and self.fecha_expiracion is not None
            and self.fecha_expiracion > timezone.now()
        )


class Foto(models.Model):
    """Fotografía del inmueble (máx. 8 por publicación, 5 MB por foto)."""

    inmueble = models.ForeignKey(
        Inmueble, on_delete=models.CASCADE, related_name='fotos',
        verbose_name='inmueble',
    )
    imagen = models.ImageField('imagen', upload_to='inmuebles/%Y/%m/')
    orden = models.PositiveSmallIntegerField('orden', default=0)
    creada_en = models.DateTimeField('creada', auto_now_add=True)

    class Meta:
        verbose_name = 'foto'
        verbose_name_plural = 'fotos'
        ordering = ['orden', 'id']

    def __str__(self):
        return f'Foto {self.orden} de {self.inmueble}'
