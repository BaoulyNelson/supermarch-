from django.urls import path
from core import views

app_name = 'catalogue'   # ← namespace clair et unique

urlpatterns = [
    path('', views.catalogue_produits, name='catalogue'),
    path('categorie/<slug:slug>/', views.categorie_detail, name='categorie_detail'),  # ← AVANT
    path('<slug:slug>/', views.detail_produit_public, name='detail_produit_public'),   # ← APRÈS
    path('categories/', views.liste_categories, name='liste_categories'),
]