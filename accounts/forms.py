from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Usuario


class RegistroForm(UserCreationForm):
    """Formulario de creación de cuenta con rol y contacto."""

    class Meta:
        model = Usuario
        fields = (
            'username', 'email', 'first_name', 'last_name',
            'rol', 'telefono',
        )
        widgets = {
            'rol': forms.RadioSelect,
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '')
        if email and Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'Ya existe una cuenta con este correo.'
            )
        return email


class PerfilForm(forms.ModelForm):
    """Edición de datos personales desde la propia cuenta."""

    class Meta:
        model = Usuario
        fields = (
            'first_name', 'last_name', 'email', 'telefono', 'dni',
            'foto_perfil',
        )
