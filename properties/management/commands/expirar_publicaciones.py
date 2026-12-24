"""Marca como expiradas las publicaciones activas vencidas (tarea de cron)."""
from django.core.management.base import BaseCommand

from properties.services import expirar_publicaciones_vencidas


class Command(BaseCommand):
    help = ('Pasa a "expirada" toda publicación activa cuya fecha de '
            'expiración ya pasó, y notifica a su propietario.')

    def handle(self, *args, **options):
        cantidad = expirar_publicaciones_vencidas()
        if cantidad:
            self.stdout.write(self.style.SUCCESS(
                f'Se expiraron {cantidad} publicaciones.'
            ))
        else:
            self.stdout.write('No había publicaciones vencidas.')
