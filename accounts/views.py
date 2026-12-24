from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import PerfilForm, RegistroForm


def registro(request):
    """Creación de cuenta (arrendatario o arrendador)."""
    if request.user.is_authenticated:
        return redirect('core:home')

    form = RegistroForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        usuario = form.save()
        login(request, usuario)
        messages.success(
            request,
            f'¡Bienvenido, {usuario.first_name or usuario.username}! '
            'Tu cuenta está lista.',
        )
        return redirect('core:home')
    return render(request, 'accounts/registro.html', {'form': form})


class VistaLogin(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True


class VistaLogout(LogoutView):
    next_page = 'core:home'


@login_required
def perfil(request):
    """Edición de datos personales."""
    form = PerfilForm(request.POST or None, request.FILES or None,
                      instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Tus datos se actualizaron correctamente.')
        return redirect('accounts:perfil')
    return render(request, 'accounts/perfil.html', {'form': form})
