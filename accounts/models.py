from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


class Usuario(AbstractUser):
    """Usuario de la plataforma: arrendatario, arrendador o administrador."""

    class Rol(models.TextChoices):
        ARRENDATARIO = 'arrendatario', 'Arrendatario (busca donde vivir)'
        ARRENDADOR = 'arrendador', 'Arrendador (publica inmuebles)'
        ADMIN = 'admin', 'Administrador'

    rol = models.CharField(
        'rol', max_length=20, choices=Rol.choices, default=Rol.ARRENDATARIO,
    )
    telefono = models.CharField(
        'teléfono (WhatsApp)', max_length=15, blank=True,
        validators=[
            RegexValidator(
                r'^[0-9+\s-]{6,15}$',
                'Ingresa un teléfono válido, ej: 987 654 321.',
            )
        ],
        help_text='Con este número te contactarán los interesados.',
    )
    dni = models.CharField(
        'DNI', max_length=8, blank=True,
        validators=[
            RegexValidator(r'^\d{8}$', 'El DNI debe tener 8 dígitos.')
        ],
    )
    foto_perfil = models.ImageField(
        'foto de perfil', upload_to='perfiles/%Y/%m/', blank=True, null=True,
    )

    class Meta:
        verbose_name = 'usuario'
        verbose_name_plural = 'usuarios'

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def es_admin(self):
        """Accede a paneles de verificación (superusuario o rol admin)."""
        return self.is_superuser or self.rol == self.Rol.ADMIN

    @property
    def whatsapp(self):
        """Enlace de WhatsApp con prefijo de Perú (51), sin espacios ni +."""
        if not self.telefono:
            return ''
        digitos = ''.join(c for c in self.telefono if c.isdigit())
        if digitos.startswith('51'):
            return f'https://wa.me/{digitos}'
        return f'https://wa.me/51{digitos}'
