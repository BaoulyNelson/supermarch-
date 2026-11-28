from django.contrib import admin
from .models import JournalVentes, JournalAchats, BilanJournalier, BilanMensuel, EcritureComptable, LivreCaisse, Charge

@admin.register(JournalVentes)
class JournalVentesAdmin(admin.ModelAdmin):
    list_display = ['date', 'nombre_ventes', 'chiffre_affaires_ttc', 'genere']
    list_filter = ['genere', 'date']
    date_hierarchy = 'date'

@admin.register(JournalAchats)
class JournalAchatsAdmin(admin.ModelAdmin):
    list_display = ['date', 'nombre_factures', 'montant_total_ttc', 'genere']
    list_filter = ['genere', 'date']

@admin.register(BilanJournalier)
class BilanJournalierAdmin(admin.ModelAdmin):
    list_display = ['date', 'ventes_montant', 'achats_montant', 'resultat_net', 'genere']
    list_filter = ['genere', 'date']
    readonly_fields = ['marge_brute', 'marge_nette', 'resultat_net']

@admin.register(BilanMensuel)
class BilanMensuelAdmin(admin.ModelAdmin):
    list_display = ['annee', 'mois', 'total_ventes', 'resultat_net', 'genere']
    list_filter = ['genere', 'annee', 'mois']

@admin.register(EcritureComptable)
class EcritureComptableAdmin(admin.ModelAdmin):
    list_display = ['numero_ecriture', 'date_ecriture', 'libelle', 'montant_debit', 'montant_credit', 'validee']
    list_filter = ['type_ecriture', 'validee']
    date_hierarchy = 'date_ecriture'

@admin.register(LivreCaisse)
class LivreCaisseAdmin(admin.ModelAdmin):
    list_display = ['date', 'montant_ouverture', 'montant_theorique', 'montant_reel', 'ecart', 'cloture']
    list_filter = ['cloture', 'date']

@admin.register(Charge)
class ChargeAdmin(admin.ModelAdmin):
    list_display = ['numero_charge', 'date_charge', 'categorie', 'libelle', 'montant', 'payee']
    list_filter = ['categorie', 'payee', 'recurrente']