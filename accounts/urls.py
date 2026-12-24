from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.VistaLogin.as_view(), name='login'),
    path('logout/', views.VistaLogout.as_view(), name='logout'),
    path('registro/', views.registro, name='registro'),
    path('perfil/', views.perfil, name='perfil'),
]
