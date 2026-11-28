from django.urls import path
from . import views

app_name = 'comptabilite'

urlpatterns = [
    path('', views.dashboard_comptabilite, name='dashboard'),
    path('journaux/ventes/', views.journal_ventes, name='journal_ventes'),
    path('journaux/achats/', views.journal_achats, name='journal_achats'),
    path('bilans/journalier/', views.bilan_journalier, name='bilan_journalier'),
    path('bilans/mensuel/', views.bilan_mensuel, name='bilan_mensuel'),
    path('charges/', views.liste_charges, name='charges'),
]