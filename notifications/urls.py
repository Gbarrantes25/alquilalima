from django.urls import path

from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.lista, name='lista'),
    path('leer/<int:pk>/', views.marcar_leida, name='marcar'),
    path('leer-todas/', views.marcar_todas, name='marcar-todas'),
]
