# core/urls.py — version corrigée
from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('contact/', views.contact, name='contact'),
    # Plus rien lié au catalogue ici
]