from django.urls import path
from . import views

app_name = 'paiements'

urlpatterns = [
    path('', views.liste_paiements, name='liste'),
    path('<int:pk>/', views.detail_paiement, name='detail'),
    path('modes/', views.liste_modes_paiement, name='modes'),
]