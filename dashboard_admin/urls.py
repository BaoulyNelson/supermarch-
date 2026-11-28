from django.urls import path
from . import views

app_name = 'dashboard_admin'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('statistiques/ventes/', views.statistiques_ventes, name='stats_ventes'),
    path('statistiques/stocks/', views.statistiques_stocks, name='stats_stocks'),
    path('statistiques/clients/', views.statistiques_clients, name='stats_clients'),
    
    # API
    path('api/ventes/graphique/', views.api_ventes_graphique, name='api_ventes_graphique'),
    
    # Exports
    path('export/rapport-journalier/', views.export_rapport_journalier, name='export_rapport_journalier'),
]