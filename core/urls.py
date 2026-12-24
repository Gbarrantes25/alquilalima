from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('salud/', views.salud, name='salud'),
    path('cron/expirar/', views.cron_expirar, name='cron-expirar'),
]
