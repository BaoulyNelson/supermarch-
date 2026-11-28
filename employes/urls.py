from django.urls import path
from . import views

app_name = 'employes'

urlpatterns = [
    path('', views.liste_employes, name='liste'),
    path('<int:pk>/', views.detail_employe, name='detail'),
    path('creer/', views.creer_employe, name='creer'),
    path('planning/', views.planning, name='planning'),
    path('conges/', views.liste_conges, name='conges'),
]