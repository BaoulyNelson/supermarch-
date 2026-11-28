from django.contrib import admin
from .models import Coupon, Promotion, UtilisationCoupon, ReductionFidelite, OffreSpeciale

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'nom', 'type_coupon', 'valeur', 'date_debut', 'date_fin', 'statut']
    list_filter = ['type_coupon', 'statut']
    search_fields = ['code', 'nom']
    filter_horizontal = ['produits', 'categories', 'clients', 'segments']

@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ['nom', 'type_promotion', 'date_debut', 'date_fin', 'statut']
    list_filter = ['type_promotion', 'statut']
    filter_horizontal = ['produits', 'categories']

@admin.register(UtilisationCoupon)
class UtilisationCouponAdmin(admin.ModelAdmin):
    list_display = ['coupon', 'client', 'montant_reduction', 'date_utilisation']
    list_filter = ['date_utilisation']

@admin.register(ReductionFidelite)
class ReductionFideliteAdmin(admin.ModelAdmin):
    list_display = ['nom', 'points_requis', 'reduction_pourcentage', 'actif']
    list_filter = ['actif']

@admin.register(OffreSpeciale)
class OffreSpecialeAdmin(admin.ModelAdmin):
    list_display = ['titre', 'type_offre', 'reduction_pourcentage', 'date_debut', 'date_fin', 'actif']
    list_filter = ['type_offre', 'actif']