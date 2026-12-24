from django.urls import path

from . import views

app_name = 'properties'

urlpatterns = [
    path('', views.buscar, name='buscar'),
    path('geojson/', views.geojson, name='geojson'),
    path('crear/', views.crear, name='crear'),
    path('mis-publicaciones/', views.mis_publicaciones, name='mis-publicaciones'),
    path('<int:pk>/', views.detalle, name='detalle'),
    path('<int:pk>/editar/', views.editar, name='editar'),
    path('<int:pk>/eliminar/', views.eliminar, name='eliminar'),
]
