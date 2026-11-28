from django.contrib import admin
from .models import ModePaiement, Paiement, TransactionBancaire, Remboursement

@admin.register(ModePaiement)
class ModePaiementAdmin(admin.ModelAdmin):
    list_display = ['nom', 'code', 'actif', 'ordre']
    list_filter = ['actif']

@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = ['numero_paiement', 'vente', 'mode_paiement', 'montant', 'statut', 'date_paiement']
    list_filter = ['statut', 'mode_paiement']
    search_fields = ['numero_paiement', 'reference_transaction']
    date_hierarchy = 'date_paiement'

@admin.register(TransactionBancaire)
class TransactionBancaireAdmin(admin.ModelAdmin):
    list_display = ['numero_transaction', 'paiement', 'montant', 'statut', 'date_transaction']
    list_filter = ['statut', 'type_carte']

@admin.register(Remboursement)
class RemboursementAdmin(admin.ModelAdmin):
    list_display = ['numero_remboursement', 'paiement', 'montant_demande', 'statut']
    list_filter = ['statut']