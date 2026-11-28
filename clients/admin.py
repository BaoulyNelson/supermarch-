from django.contrib import admin
from .models import Client, SegmentClient, CarteFidelite, HistoriquePointsFidelite, AdresseClient

@admin.register(SegmentClient)
class SegmentClientAdmin(admin.ModelAdmin):
    list_display = ['nom', 'critere_achat_minimum', 'remise_automatique', 'actif']
    list_filter = ['actif']

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['numero_client', 'nom_complet', 'email', 'telephone', 'segment', 'total_achats', 'actif']
    list_filter = ['segment', 'actif', 'type_client']
    search_fields = ['numero_client', 'nom', 'prenom', 'email', 'telephone']
    date_hierarchy = 'date_creation'
    readonly_fields = ['numero_client', 'total_achats', 'nombre_achats', 'date_creation']

@admin.register(CarteFidelite)
class CarteFideliteAdmin(admin.ModelAdmin):
    list_display = ['numero_carte', 'client', 'points_actuels', 'niveau', 'statut']
    list_filter = ['niveau', 'statut']
    search_fields = ['numero_carte', 'client__nom', 'client__prenom']

@admin.register(AdresseClient)
class AdresseClientAdmin(admin.ModelAdmin):
    list_display = ['client', 'type_adresse', 'ville', 'par_defaut']
    list_filter = ['type_adresse', 'par_defaut']