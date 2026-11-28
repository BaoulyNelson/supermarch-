# ============= fournisseurs/urls.py =============
from django.urls import path
from . import views

app_name = 'fournisseurs'

urlpatterns = [
    path('', views.liste_fournisseurs, name='liste'),
    path('<int:pk>/', views.detail_fournisseur, name='detail'),
    path('creer/', views.creer_fournisseur, name='creer'),
    path('commandes/', views.liste_commandes_achat, name='commandes'),
    path('commandes/<int:pk>/', views.detail_commande_achat, name='commande_detail'),
    path('commandes/creer/', views.creer_commande_achat, name='creer_commande'),
]