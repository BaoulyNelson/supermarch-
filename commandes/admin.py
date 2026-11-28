from django.contrib import admin
from .models import Commande, LigneCommande, SuiviCommande, Panier, LignePanier, CreneauLivraison

class LigneCommandeInline(admin.TabularInline):
    model = LigneCommande
    extra = 0
    readonly_fields = ['montant_ht', 'montant_tva', 'montant_total']
    fields = ['produit', 'variante', 'quantite', 'prix_unitaire', 'remise_pourcentage', 'montant_total']

class SuiviCommandeInline(admin.TabularInline):
    model = SuiviCommande
    extra = 0
    readonly_fields = ['date_changement']
    fields = ['statut', 'commentaire', 'utilisateur', 'date_changement']

@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ['numero_commande', 'client', 'statut', 'montant_total_ttc', 'mode_livraison', 'date_creation']
    list_filter = ['statut', 'mode_livraison', 'date_creation']
    search_fields = ['numero_commande', 'client__nom', 'client__prenom', 'client__email']
    readonly_fields = ['numero_commande', 'date_creation', 'date_validation', 'date_paiement', 'date_livraison_reelle']
    date_hierarchy = 'date_creation'
    inlines = [LigneCommandeInline, SuiviCommandeInline]
    
    fieldsets = (
        ('Informations de base', {
            'fields': ('numero_commande', 'client', 'statut')
        }),
        ('Adresses', {
            'fields': ('adresse_facturation', 'adresse_livraison')
        }),
        ('Montants', {
            'fields': ('montant_articles', 'montant_remise', 'frais_livraison', 
                      'montant_total_ht', 'montant_tva', 'montant_total_ttc')
        }),
        ('Livraison', {
            'fields': ('mode_livraison', 'date_livraison_souhaitee', 'creneau_livraison', 'instructions_livraison')
        }),
        ('Dates', {
            'fields': ('date_creation', 'date_validation', 'date_paiement', 'date_livraison_reelle')
        }),
        ('Notes', {
            'fields': ('notes_client', 'notes_internes')
        }),
        ('Traitement', {
            'fields': ('preparee_par', 'livree_par')
        }),
    )

@admin.register(CreneauLivraison)
class CreneauLivraisonAdmin(admin.ModelAdmin):
    list_display = ['jour_semaine', 'heure_debut', 'heure_fin', 'capacite_max', 'actif']
    list_filter = ['jour_semaine', 'actif']
    
@admin.register(Panier)
class PanierAdmin(admin.ModelAdmin):
    list_display = ['client', 'nombre_articles', 'montant_total', 'actif', 'date_creation']
    list_filter = ['actif', 'date_creation']
    search_fields = ['client__nom', 'client__prenom']