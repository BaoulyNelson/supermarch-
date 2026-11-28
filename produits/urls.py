from django.urls import path
from . import views

app_name = 'produits'

urlpatterns = [
    # Produits
    path('', views.liste_produits, name='liste'),
    path('<int:pk>/', views.detail_produit, name='detail'),
    path('creer/', views.creer_produit, name='creer'),
    path('<int:pk>/modifier/', views.modifier_produit, name='modifier'),
    path('<int:pk>/supprimer/', views.supprimer_produit, name='supprimer'),
    
    # Import/Export
    path('importer/', views.importer_produits_csv, name='importer'),
    path('exporter/csv/', views.exporter_produits_csv, name='exporter_csv'),
    path('exporter/excel/', views.exporter_produits_excel, name='exporter_excel'),
    
    # AJAX
    path('recherche/ajax/', views.recherche_produits_ajax, name='recherche_ajax'),
    path('<int:pk>/info/ajax/', views.produit_info_ajax, name='info_ajax'),
    

    # Catégories
    path('categories/', views.CategorieListView.as_view(), name='categories'),
    path('categories/creer/', views.CategorieCreateView.as_view(), name='categorie_creer'),
    path('categories/<int:pk>/', views.CategorieDetailView.as_view(), name='categorie_detail'),
    path('categories/<int:pk>/modifier/', views.CategorieUpdateView.as_view(), name='categorie_modifier'),
    path('categories/<int:pk>/supprimer/', views.CategorieDeleteView.as_view(), name='categorie_supprimer'),
    # Marques
    path('marques/', views.MarqueListView.as_view(), name='marques'),
    
    # Statistiques
    path('statistiques/', views.statistiques_produits, name='statistiques'),
]