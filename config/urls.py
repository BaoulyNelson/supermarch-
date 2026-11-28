"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""


from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views


urlpatterns = [
    path('admin/', admin.site.urls),
    # path('', RedirectView.as_view(url='/accounts/login/', permanent=False)),
    path('', include('core.urls')),


    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Apps
    path('produits/', include('produits.urls')),
    path('catalogue/', include('produits.urls_public')),  # PUBLIC
    path('stocks/', include('stocks.urls')),
    path('ventes/', include('ventes.urls')),
    path('clients/', include('clients.urls')),
    path('commandes/', include('commandes.urls')),
    path('fournisseurs/', include('fournisseurs.urls')),
    path('employes/', include('employes.urls')),
    path('paiements/', include('paiements.urls')),
    path('comptabilite/', include('comptabilite.urls')),
    path('coupons/', include('reduction_coupons.urls')),
    path('inventaire/', include('inventaire.urls')),
    path('dashboard/', include('dashboard_admin.urls')),
    path('accounts/', include('accounts.urls')),
    

    # API
    path('api/', include('api.urls')),
]


# Configuration du site admin
admin.site.site_header = "Administration Supermarché"
admin.site.site_title = "Supermarché Admin"
admin.site.index_title = "Bienvenue dans l'administration"

# Servir les fichiers médias en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
