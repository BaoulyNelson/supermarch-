from django.urls import path
from . import views

app_name = 'stocks'

urlpatterns = [
    # Stocks
    path('', views.liste_stocks, name='liste_stocks'),
    path('creer/', views.creer_stock, name='creer_stock'),
    path('<int:pk>/', views.detail_stock, name='detail'),
    path('<int:pk>/mouvement/<str:type_mouvement>/', views.mouvement_stock, name='mouvement'),
    path('transfert/', views.transfert_stock, name='transfert'),

    # Alertes
    path('alertes/', views.alertes_stock, name='alertes'),
    path('alertes/<int:pk>/resoudre/', views.resoudre_alerte, name='resoudre_alerte'),

    # Péremption
    path('peremption/', views.produits_perimes, name='peremption'),

    # Entrepôts
    path('entrepots/', views.liste_entrepots, name='entrepots'),
    path('entrepots/creer/', views.creer_entrepot, name='creer_entrepot'),

    # AJAX
    path('<int:pk>/info/', views.stock_info_ajax, name='info_ajax'),
    path('ajax/variantes/', views.get_variantes_ajax, name='get_variantes_ajax'),
    path('ajax/rayons/', views.get_rayons_ajax, name='get_rayons_ajax'),

    # Statistiques
    path('statistiques/', views.statistiques_stocks, name='statistiques'),
]