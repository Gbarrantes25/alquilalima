from django.conf import settings
from django.db import models


class Notificacion(models.Model):
    """Aviso dentro de la plataforma (sin e-mail en el MVP)."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notificaciones',
        verbose_name='usuario',
    )
    titulo = models.CharField('título', max_length=120)
    mensaje = models.TextField('mensaje')
    url = models.CharField(
        'enlace', max_length=300, blank=True,
        help_text='Ruta interna a la que lleva la notificación.',
    )
    leida = models.BooleanField('leída', default=False)
    creado_en = models.DateTimeField('creada', auto_now_add=True)

    class Meta:
        verbose_name = 'notificación'
        verbose_name_plural = 'notificaciones'
        ordering = ['-creado_en']

    def __str__(self):
        return f'{self.titulo} · {self.usuario}'
