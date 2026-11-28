from django.urls import path
from . import views

app_name = 'ventes'

urlpatterns = [
    # Point de vente
    path('pos/', views.point_de_vente, name='pos'),
    path('pos/ajouter-produit/', views.ajouter_produit_vente, name='ajouter_produit_vente'),
    path('pos/ligne/<int:pk>/supprimer/', views.supprimer_ligne_vente, name='supprimer_ligne'),
    path('pos/ligne/<int:pk>/modifier/', views.modifier_ligne_vente, name='modifier_quantite_ligne'),
    path('pos/valider/', views.valider_vente, name='valider_vente'),
    
    # Caisse
    path('caisse/ouvrir/', views.ouvrir_caisse, name='ouvrir_caisse'),
    path('caisse/fermer/', views.fermer_caisse, name='fermer_caisse'),
    path('session/<int:pk>/rapport/', views.rapport_session, name='rapport_session'),
    
    # Ventes
    path('', views.liste_ventes, name='liste'),
    path('<int:pk>/', views.detail_vente, name='detail'),
    path('<int:pk>/imprimer/', views.imprimer_recu, name='imprimer_recu'),
    path('pos/appliquer-coupon/', views.appliquer_coupon, name='appliquer_coupon'),
]