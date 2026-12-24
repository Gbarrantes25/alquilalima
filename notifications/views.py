from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from .models import Notificacion


@login_required
def lista(request):
    """Bandeja de notificaciones del usuario."""
    todas = Notificacion.objects.filter(usuario=request.user)
    paginator = Paginator(todas, 20)
    pagina = paginator.get_page(request.GET.get('page'))
    return render(request, 'notifications/lista.html', {'page_obj': pagina})


@login_required
def marcar_leida(request, pk):
    """Marca una notificación como leída y lleva a su enlace (si tiene)."""
    notificacion = get_object_or_404(
        Notificacion, pk=pk, usuario=request.user,
    )
    notificacion.leida = True
    notificacion.save(update_fields=['leida'])
    destino = notificacion.url or 'notifications:lista'
    return redirect(destino)


@login_required
def marcar_todas(request):
    """Marca todas las notificaciones pendientes como leídas."""
    if request.method == 'POST':
        Notificacion.objects.filter(
            usuario=request.user, leida=False,
        ).update(leida=True)
    return redirect('notifications:lista')
