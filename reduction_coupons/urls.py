from django.urls import path
from . import views

app_name = 'coupons'

urlpatterns = [
    path('', views.liste_coupons, name='liste'),
    path('<int:pk>/', views.detail_coupon, name='detail'),
    path('creer/', views.creer_coupon, name='creer'),
    path('promotions/', views.liste_promotions, name='promotions'),
]