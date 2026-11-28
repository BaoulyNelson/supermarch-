from django.contrib import admin
from .models import Caisse, SessionCaisse, Vente, LigneVente, RetourVente, RecuVente


@admin.register(Caisse)
class CaisseAdmin(admin.ModelAdmin):
    list_display = ["numero_caisse", "nom", "statut", "caissier_actuel", "actif"]
    list_filter = ["statut", "actif"]


@admin.register(SessionCaisse)
class SessionCaisseAdmin(admin.ModelAdmin):
    list_display = [
        "numero_session",
        "caisse",
        "caissier",
        "date_ouverture",
        "montant_total_ventes",
        "statut",
    ]
    list_filter = ["statut", "date_ouverture"]
    date_hierarchy = "date_ouverture"


class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    extra = 0
    readonly_fields = ["montant_total"]


@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = [
        "numero_vente",
        "client",
        "caissier",
        "montant_ttc",
        "statut",
        "date_vente",
    ]
    list_filter = ["statut", "date_vente"]
    search_fields = ["numero_vente", "numero_ticket"]
    date_hierarchy = "date_vente"
    inlines = [LigneVenteInline]


@admin.register(RetourVente)
class RetourVenteAdmin(admin.ModelAdmin):
    list_display = ["numero_retour", "vente", "motif", "montant_retour", "statut"]
    list_filter = ["statut", "motif"]
