from django.contrib import admin
from .models import Fournisseur, ContactFournisseur, CommandeAchat, LigneCommandeAchat, ReceptionMarchandise, FactureFournisseur

class ContactFournisseurInline(admin.TabularInline):
    model = ContactFournisseur
    extra = 1

@admin.register(Fournisseur)
class FournisseurAdmin(admin.ModelAdmin):
    list_display = ['code_fournisseur', 'nom_entreprise', 'type_fournisseur', 'note_moyenne', 'statut']
    list_filter = ['type_fournisseur', 'statut']
    search_fields = ['code_fournisseur', 'nom_entreprise']
    inlines = [ContactFournisseurInline]

class LigneCommandeAchatInline(admin.TabularInline):
    model = LigneCommandeAchat
    extra = 1
    readonly_fields = ['montant_total']

@admin.register(CommandeAchat)
class CommandeAchatAdmin(admin.ModelAdmin):
    list_display = ['numero_commande', 'fournisseur', 'date_commande', 'montant_ttc', 'statut']
    list_filter = ['statut', 'date_commande']
    search_fields = ['numero_commande', 'fournisseur__nom_entreprise']
    date_hierarchy = 'date_commande'
    inlines = [LigneCommandeAchatInline]

@admin.register(ReceptionMarchandise)
class ReceptionMarchandiseAdmin(admin.ModelAdmin):
    list_display = ['numero_reception', 'commande_achat', 'date_reception', 'statut']
    list_filter = ['statut', 'date_reception']

@admin.register(FactureFournisseur)
class FactureFournisseurAdmin(admin.ModelAdmin):
    list_display = ['numero_facture', 'fournisseur', 'date_facture', 'montant_ttc', 'statut']
    list_filter = ['statut', 'date_facture']
    search_fields = ['numero_facture', 'numero_facture_fournisseur']