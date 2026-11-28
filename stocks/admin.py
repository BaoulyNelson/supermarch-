from django.contrib import admin
from .models import Entrepot, Rayon, Stock, MouvementStock, AlerteStock, StockPeremption

@admin.register(Entrepot)
class EntrepotAdmin(admin.ModelAdmin):
    list_display = ['code', 'nom', 'ville', 'capacite_max', 'actif']
    list_filter = ['actif', 'ville']
    search_fields = ['code', 'nom', 'ville']

@admin.register(Rayon)
class RayonAdmin(admin.ModelAdmin):
    list_display = ['code', 'nom', 'entrepot', 'capacite', 'actif']
    list_filter = ['entrepot', 'actif']
    search_fields = ['code', 'nom']

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ['produit', 'entrepot', 'quantite_disponible', 'quantite_minimale', 'en_alerte']
    list_filter = ['entrepot']
    search_fields = ['produit__nom', 'produit__reference']
    
    def en_alerte(self, obj):
        return obj.en_alerte()
    en_alerte.boolean = True

@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    list_display = ['stock', 'type_mouvement', 'quantite', 'date_mouvement', 'utilisateur']
    list_filter = ['type_mouvement', 'date_mouvement']
    search_fields = ['stock__produit__nom']
    date_hierarchy = 'date_mouvement'

@admin.register(AlerteStock)
class AlerteStockAdmin(admin.ModelAdmin):
    list_display = ['stock', 'niveau', 'active', 'date_creation']
    list_filter = ['niveau', 'active']

@admin.register(StockPeremption)
class StockPeremptionAdmin(admin.ModelAdmin):
    list_display = ['stock', 'lot_numero', 'date_expiration', 'quantite_restante', 'jours_avant_expiration']
    list_filter = ['date_expiration', 'traite']
    search_fields = ['stock__produit__nom', 'lot_numero']