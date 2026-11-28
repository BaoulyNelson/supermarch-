from django.urls import path
from . import views

app_name = 'clients'

urlpatterns = [
    # Clients
    path('', views.liste_clients, name='liste'),
    path('<int:pk>/', views.detail_client, name='detail'),
    path('creer/', views.creer_client, name='creer'),
    path('<int:pk>/modifier/', views.modifier_client, name='modifier'),
    
    # Carte de fidélité
    path('carte/<int:pk>/', views.carte_fidelite_detail, name='carte_fidelite'),
    path('carte/<int:pk>/ajouter-points/', views.ajouter_points, name='ajouter_points'),
    path('carte/<int:pk>/utiliser-points/', views.utiliser_points, name='utiliser_points'),
    
    # Adresses
    path('<int:client_pk>/adresse/ajouter/', views.ajouter_adresse, name='ajouter_adresse'),
    
    # AJAX
    path('recherche/', views.recherche_client_ajax, name='recherche_ajax'),
    
    # Statistiques
    path('statistiques/', views.statistiques_clients, name='statistiques'),
]