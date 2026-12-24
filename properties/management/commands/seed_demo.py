"""
Carga datos de demostración para probar la plataforma en local:
usuarios, ~20 publicaciones activas con fotos, y un pago con voucher
pendiente de verificación para probar el panel de administración.

Uso:  python manage.py seed_demo

Usuarios creados (contraseñas solo para demo, cámbialas):
  admin / admin123           -> administrador
  rosa / demo1234            -> arrendadora con publicaciones
  carlos / demo1234          -> arrendatario
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from io import BytesIO
from PIL import Image, ImageDraw

from accounts.models import Usuario
from payments.models import Pago
from properties.models import Foto, Inmueble

# (distrito, latitud, longitud) aproximadas de Lima Metropolitana.
ZONAS = [
    ('Miraflores', -12.121, -77.030),
    ('San Isidro', -12.098, -77.034),
    ('Barranco', -12.146, -77.020),
    ('Santiago de Surco', -12.135, -76.990),
    ('La Molina', -12.070, -76.940),
    ('San Borja', -12.055, -76.999),
    ('Jesús María', -12.077, -77.045),
    ('Lince', -12.085, -77.030),
    ('Magdalena del Mar', -12.092, -77.072),
    ('San Miguel', -12.077, -77.090),
    ('Pueblo Libre', -12.068, -77.095),
    ('Callao', -12.055, -77.118),
    ('La Victoria', -12.065, -77.015),
    ('Cercado de Lima', -12.046, -77.028),
    ('San Luis', -12.075, -76.995),
    ('San Martín de Porres', -12.010, -77.070),
    ('Los Olivos', -11.975, -77.070),
    ('Ate', -12.043, -76.918),
    ('Santa Anita', -12.043, -76.960),
    ('San Juan de Lurigancho', -11.980, -77.005),
    ('Chorrillos', -12.168, -77.025),
    ('Villa El Salvador', -12.205, -76.960),
]

TITULOS = [
    'Habitación amoblada con baño privado',
    'Departamento luminoso cerca al parque',
    'Casa familiar con jardín',
    'Mini departamento independiente',
    'Habitación en casa de familia',
    'Departamento amoblado listo para mudanza',
    'Casa de dos pisos con cochera',
    'Depa studio para profesional',
    'Habitación con servicios incluidos',
    'Departamento con vista al mar',
    'Casa en condominio con áreas comunes',
    'Ático con terraza privada',
]

DESCRIPCIONES = [
    'Ambiente tranquilo y seguro, a media cuadra del transporte público. '
    'Incluye agua, luz e internet. Ideal para estudiante o profesional.',
    'Recién pintado y con acabados modernos. Cocina equipada, dormitorio '
    'con closet empotrado y área de lavado independiente.',
    'Casa amplia en zona residencial. Portón eléctrico, patio con parrilla '
    'y cuarto de servicio. Cerca de colegios y mercados.',
    'Independiente, con entrada propia y medidores separados. Se pide '
    'garantía o depósito de un mes. Se acepta contrato por 12 meses.',
    'Ambiente completo en segundo piso, con derecho a cocina y lavandería. '
    'Zona con cámaras de vigilancia 24 horas.',
    'Vista panorámica, pisos de porcelanato y acabados de primera. '
    'El edificio cuenta con ascensor y conserjería.',
]

COLORES = [
    (127, 168, 201), (169, 197, 164), (232, 184, 127), (216, 162, 162),
    (179, 162, 209), (159, 195, 201), (201, 168, 185), (190, 201, 127),
]


def generar_foto(color, texto):
    """Genera una imagen decorativa de relleno para la demo."""
    imagen = Image.new('RGB', (800, 533), color)
    dibujo = ImageDraw.Draw(imagen)
    oscuro = tuple(max(c - 45, 0) for c in color)
    # Silueta simple de casa.
    dibujo.polygon([(340, 180), (400, 130), (460, 180)], fill=oscuro)
    dibujo.rectangle([330, 180, 470, 290], fill=oscuro)
    dibujo.rectangle([385, 230, 415, 290], fill=color)
    dibujo.text((24, 490), texto, fill=(30, 30, 30))
    dibujo.rectangle([0, 513, 800, 533], fill=oscuro)
    buffer = BytesIO()
    imagen.save(buffer, format='JPEG', quality=82)
    buffer.seek(0)
    return buffer


def generar_voucher(referencia, monto):
    """Genera una captura de pago simulada para probar la verificación."""
    imagen = Image.new('RGB', (400, 700), (255, 255, 255))
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rectangle([0, 0, 400, 90], fill=(107, 45, 111))  # morado Yape
    dibujo.text((30, 36), 'Yape', fill=(255, 255, 255))
    dibujo.text((30, 140), f'Operacion exitosa', fill=(60, 60, 60))
    dibujo.text((30, 190), f'Monto: S/ {monto}', fill=(60, 60, 60))
    dibujo.text((30, 240), f'Concepto: {referencia}', fill=(60, 60, 60))
    dibujo.rectangle([30, 300, 370, 305], fill=(220, 220, 220))
    dibujo.text((30, 330), 'DEMO - reemplaza por una captura real', fill=(150, 150, 150))
    buffer = BytesIO()
    imagen.save(buffer, format='JPEG', quality=85)
    buffer.seek(0)
    return buffer


class Command(BaseCommand):
    help = 'Carga datos de demostración (usuarios, inmuebles, pagos).'

    def handle(self, *args, **options):
        if Inmueble.objects.exists():
            self.stdout.write(self.style.WARNING(
                'Ya existen inmuebles: no se cargó nada (usa flush para reiniciar).'
            ))
            return

        azar = random.Random(7)

        # --- Usuarios -------------------------------------------------
        admin = Usuario.objects.create_superuser(
            username='admin', email='admin@demo.pe', password='admin123',
            first_name='Admin', rol='admin', telefono='999888777',
        )
        rosa = Usuario.objects.create_user(
            username='rosa', password='demo1234', first_name='Rosa',
            last_name='Quispe', email='rosa@demo.pe', rol='arrendador',
            telefono='987654321', dni='40123456',
        )
        Usuario.objects.create_user(
            username='carlos', password='demo1234', first_name='Carlos',
            last_name='Mendoza', email='carlos@demo.pe', rol='arrendatario',
        )

        ahora = timezone.now()
        creadas = 0

        # --- 20 publicaciones activas ---------------------------------
        for indice in range(20):
            distrito, lat, lng = ZONAS[indice % len(ZONAS)]
            tipo = ['departamento', 'habitacion', 'casa'][indice % 3]
            operacion = 'venta' if indice % 7 == 6 else 'alquiler'

            if tipo == 'habitacion':
                precio = Decimal(azar.randrange(350, 900, 50))
                habitaciones, banos, area = 1, 1, azar.randrange(12, 20)
            elif operacion == 'venta':
                precio = Decimal(azar.randrange(95, 320, 5)) * 1000
                habitaciones, banos, area = 3, 2, azar.randrange(90, 160)
            else:
                precio = Decimal(azar.randrange(1200, 4500, 100))
                habitaciones, banos, area = 3, 2, azar.randrange(70, 120)

            inmueble = Inmueble.objects.create(
                propietario=rosa,
                titulo=TITULOS[indice % len(TITULOS)],
                descripcion=DESCRIPCIONES[indice % len(DESCRIPCIONES)],
                tipo_operacion=operacion,
                tipo_inmueble=tipo,
                precio=precio,
                distrito=distrito,
                direccion_referencia=f'Alt. Cdra. {azar.randint(2, 40)} de av. principal',
                latitud=str(round(lat + azar.uniform(-0.008, 0.008), 6)),
                longitud=str(round(lng + azar.uniform(-0.008, 0.008), 6)),
                habitaciones=habitaciones,
                banos=banos,
                area_m2=area,
                estacionamientos=0 if tipo == 'habitacion' else azar.randint(0, 2),
                acepta_mascotas=azar.choice([True, False]),
                estado=Inmueble.Estado.ACTIVA,
                fecha_activacion=ahora - timedelta(days=azar.randint(0, 8)),
                fecha_expiracion=ahora + timedelta(days=azar.randint(3, 15)),
            )

            color = COLORES[indice % len(COLORES)]
            contenido = generar_foto(color, distrito)
            Foto.objects.create(
                inmueble=inmueble, orden=0,
                imagen=ContentFile(contenido.read(),
                                   name=f'demo-{indice:02d}.jpg'),
            )
            # Pago verificado asociado (historial realista).
            from payments.services import generar_referencia
            Pago.objects.create(
                usuario=rosa, inmueble=inmueble,
                referencia=generar_referencia(),
                monto=Decimal('200.00') if operacion == 'venta' else (
                    Decimal('100.00') if tipo == 'casa' else Decimal('20.00')),
                estado=Pago.Estado.VERIFICADO,
                voucher_subido_en=ahora - timedelta(days=10),
                verificado_en=ahora - timedelta(days=9),
                verificado_por=admin,
            )
            creadas += 1

        # --- Casos de prueba del flujo --------------------------------
        # 1) Borrador sin pagar.
        Inmueble.objects.create(
            propietario=rosa,
            titulo='Borrador: depa en Jesús María (sin pagar)',
            descripcion='Ejemplo de anuncio guardado que aún no se publica.',
            tipo_operacion='alquiler', tipo_inmueble='departamento',
            precio=Decimal('1500'), distrito='Jesús María',
            direccion_referencia='Cerca al Parque de la Exposición',
            latitud='-12.077', longitud='-77.045',
            estado=Inmueble.Estado.BORRADOR,
        )
        # 2) Expirada (para probar "Republicar").
        Inmueble.objects.create(
            propietario=rosa,
            titulo='Expirada: habitación en Lince',
            descripcion='Anuncio que ya cumplió sus 15 días.',
            tipo_operacion='alquiler', tipo_inmueble='habitacion',
            precio=Decimal('500'), distrito='Lince',
            direccion_referencia='Alt. Cdra. 5 Av. Arequipa',
            latitud='-12.085', longitud='-77.030',
            estado=Inmueble.Estado.EXPIRADA,
            fecha_expiracion=ahora - timedelta(days=2),
        )
        # 3) Pago con voucher ENVIADO: aparece en el panel del admin.
        pendiente = Inmueble.objects.create(
            propietario=rosa,
            titulo='Habitación en Barranco a una cuadra del malecón',
            descripcion='Habitación con baño privado, agua y luz incluidas. '
                        'Ambiente tranquilo y seguro.',
            tipo_operacion='alquiler', tipo_inmueble='habitacion',
            precio=Decimal('750'), distrito='Barranco',
            direccion_referencia='Cerca de la Plaza Barranco',
            latitud='-12.146', longitud='-77.020',
            estado=Inmueble.Estado.PENDIENTE_VERIFICACION,
        )
        from payments.services import generar_referencia
        pago = Pago.objects.create(
            usuario=rosa, inmueble=pendiente,
            referencia=generar_referencia(), monto=Decimal('20.00'),
            estado=Pago.Estado.ENVIADO,
            voucher_subido_en=ahora - timedelta(hours=3),
        )
        voucher = generar_voucher(pago.referencia, '20.00')
        pago.voucher = ContentFile(voucher.read(), name='voucher-demo.jpg')
        pago.save()

        self.stdout.write(self.style.SUCCESS(
            f'Demo lista: {creadas} publicaciones activas + 1 voucher '
            'pendiente de verificación.\n'
            'Usuarios -> admin/admin123 (administrador), '
            'rosa/demo1234 (arrendadora), carlos/demo1234 (arrendatario).'
        ))
