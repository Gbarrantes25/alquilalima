from django.urls import path

from . import views

app_name = 'payments'

urlpatterns = [
    path('iniciar/<int:inmueble_id>/', views.iniciar, name='iniciar'),
    path('historial/', views.historial, name='historial'),
    path('panel/', views.panel, name='panel'),
    path('<int:pago_id>/procesar/', views.procesar, name='procesar'),
    path('<str:referencia>/', views.detalle, name='detalle'),
]
