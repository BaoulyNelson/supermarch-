from django.contrib import admin
from .models import Inventaire, LigneInventaire, AjustementStock, ControleQualite, RapportInventaire

class LigneInventaireInline(admin.TabularInline):
    model = LigneInventaire
    extra = 0
    readonly_fields = ['ecart', 'valeur_ecart']

@admin.register(Inventaire)
class InventaireAdmin(admin.ModelAdmin):
    list_display = ['numero_inventaire', 'type_inventaire', 'entrepot', 'responsable', 'statut', 'date_prevue']
    list_filter = ['type_inventaire', 'statut']
    search_fields = ['numero_inventaire']
    inlines = [LigneInventaireInline]

@admin.register(AjustementStock)
class AjustementStockAdmin(admin.ModelAdmin):
    list_display = ['numero_ajustement', 'stock', 'quantite_ajustement', 'motif', 'date_ajustement']
    list_filter = ['motif', 'date_ajustement']

@admin.register(ControleQualite)
class ControleQualiteAdmin(admin.ModelAdmin):
    list_display = ['ligne_inventaire', 'controleur', 'resultat', 'date_controle']
    list_filter = ['resultat', 'date_controle']

@admin.register(RapportInventaire)
class RapportInventaireAdmin(admin.ModelAdmin):
    list_display = ['inventaire', 'taux_precision', 'date_generation']