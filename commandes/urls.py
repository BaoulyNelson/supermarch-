from django.urls import path
from . import views

app_name = 'commandes'

urlpatterns = [
    # Gestion des commandes (Admin/Staff)
    path('', views.liste_commandes, name='liste'),
    path('<int:pk>/', views.detail_commande, name='detail'),
    path('creer/', views.creer_commande, name='creer'),
    path('<int:pk>/statut/', views.changer_statut_commande, name='changer_statut'),
    path('<int:pk>/annuler/', views.annuler_commande, name='annuler'),
    
    # Panier (Client)
    path('panier/', views.mon_panier, name='panier'),
    path('panier/ajouter/', views.ajouter_au_panier, name='ajouter_au_panier'),
    path('panier/ligne/<int:pk>/modifier/', views.modifier_ligne_panier, name='modifier_ligne_panier'),
    path('panier/ligne/<int:pk>/supprimer/', views.supprimer_ligne_panier, name='supprimer_ligne_panier'),
    path('panier/vider/', views.vider_panier, name='vider_panier'),
    
    # Validation commande
    path('valider/', views.valider_commande, name='valider'),
    
    # Mes commandes (Client)
    path('mes-commandes/', views.mes_commandes, name='mes_commandes'),
]