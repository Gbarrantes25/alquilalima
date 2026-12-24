from django import forms

from .models import Inmueble

#: Número máximo de fotos por publicación y tamaño por foto (bytes).
MAX_FOTOS = 8
MAX_TAMANO_FOTO = 5 * 1024 * 1024  # 5 MB


class InmuebleForm(forms.ModelForm):
    """Formulario de creación/edición de un inmueble (queda en borrador)."""

    class Meta:
        model = Inmueble
        fields = (
            'titulo', 'descripcion', 'tipo_operacion', 'tipo_inmueble',
            'precio', 'distrito', 'direccion_referencia', 'latitud',
            'longitud', 'habitaciones', 'banos', 'area_m2', 'estacionamientos',
            'acepta_mascotas',
        )
        widgets = {
            'titulo': forms.TextInput(attrs={
                'placeholder': 'Ej: Departamento luminoso cerca de la Av. Larco',
            }),
            'descripcion': forms.Textarea(attrs={
                'rows': 6,
                'placeholder': 'Describe el inmueble, servicios incluidos, '
                               'reglas de convivencia, qué hay cerca...',
            }),
            'direccion_referencia': forms.TextInput(attrs={
                'placeholder': 'Ej: Alt. Cdra. 12 de la Av. Arequipa',
            }),
            'latitud': forms.HiddenInput,
            'longitud': forms.HiddenInput,
        }

    def clean(self):
        datos = super().clean()
        latitud = datos.get('latitud')
        longitud = datos.get('longitud')
        if latitud in (None, '') or longitud in (None, ''):
            self.add_error(
                None,
                'Ubica tu inmueble en el mapa (clic sobre el mapa).',
            )
        return datos


def validar_fotos_subidas(archivos):
    """
    Valida la lista de archivos `fotos` (input multiple).

    Devuelve (lista_valida, mensaje_de_error). Máx. MAX_FOTOS, imágenes de
    hasta MAX_TAMANO_FOTO.
    """
    if not archivos:
        return [], None
    if len(archivos) > MAX_FOTOS:
        return [], f'Puedes subir hasta {MAX_FOTOS} fotos por publicación.'
    validas = []
    for archivo in archivos:
        if archivo.size > MAX_TAMANO_FOTO:
            return [], (
                f'La foto "{archivo.name}" pesa más de 5 MB. '
                'Redúcela antes de subirla.'
            )
        if not archivo.content_type or not archivo.content_type.startswith('image/'):
            return [], f'"{archivo.name}" no es una imagen válida.'
        validas.append(archivo)
    return validas, None
