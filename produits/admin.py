from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Sum, F
from django.utils.safestring import mark_safe
from .models import (
    Categorie, Marque, Produit, ImageProduit, 
    VarianteProduit, HistoriqueModificationProduit
)


# ============================================
# INLINE ADMINS
# ============================================

class ImageProduitInline(admin.TabularInline):
    """Gestion des images secondaires du produit"""
    model = ImageProduit
    extra = 1
    fields = ('image', 'alt_text', 'ordre', 'apercu_image')
    readonly_fields = ('apercu_image',)
    
    def apercu_image(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 60px; border-radius: 4px;"/>',
                obj.image.url
            )
        return "Aucune image"
    apercu_image.short_description = "Aperçu"


class VarianteProduitInline(admin.TabularInline):
    """Gestion des variantes du produit"""
    model = VarianteProduit
    extra = 1
    fields = ('nom', 'valeur', 'sku', 'code_barre', 'prix_supplement', 'stock', 'actif')


class HistoriqueModificationInline(admin.TabularInline):
    """Affichage de l'historique des modifications"""
    model = HistoriqueModificationProduit
    extra = 0
    max_num = 0
    can_delete = False
    fields = ('utilisateur', 'champ_modifie', 'ancienne_valeur', 'nouvelle_valeur', 'date_modification')
    readonly_fields = ('utilisateur', 'champ_modifie', 'ancienne_valeur', 'nouvelle_valeur', 'date_modification')
    
    def has_add_permission(self, request, obj=None):
        return False


# ============================================
# CATEGORIE ADMIN
# ============================================

@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ('nom', 'parent', 'nombre_produits', 'apercu_image', 'ordre', 'actif', 'date_creation')
    list_filter = ('actif', 'parent', 'date_creation')
    search_fields = ('nom', 'description')
    prepopulated_fields = {'slug': ('nom',)}
    list_editable = ('ordre', 'actif')
    ordering = ('ordre', 'nom')
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('nom', 'slug', 'description', 'parent')
        }),
        ('Média', {
            'fields': ('image',)
        }),
        ('Paramètres', {
            'fields': ('ordre', 'actif')
        }),
        ('Dates', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('date_creation', 'date_modification')
    
    def nombre_produits(self, obj):
        count = obj.produits.count()
        return format_html(
            '<span style="background: #e3f2fd; padding: 4px 12px; border-radius: 12px; '
            'color: #1976d2; font-weight: 600;">{}</span>',
            count
        )
    nombre_produits.short_description = "Produits"
    
    def apercu_image(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 50px; '
                'border-radius: 8px; object-fit: cover;"/>',
                obj.image.url
            )
        return format_html('<span style="color: #999;">Aucune image</span>')
    apercu_image.short_description = "Image"


# ============================================
# MARQUE ADMIN
# ============================================

@admin.register(Marque)
class MarqueAdmin(admin.ModelAdmin):
    list_display = ('nom', 'apercu_logo', 'nombre_produits', 'site_web_lien', 'actif', 'date_creation')
    list_filter = ('actif', 'date_creation')
    search_fields = ('nom', 'description')
    prepopulated_fields = {'slug': ('nom',)}
    list_editable = ('actif',)
    ordering = ('nom',)
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('nom', 'slug', 'description')
        }),
        ('Média et Web', {
            'fields': ('logo', 'site_web')
        }),
        ('Paramètres', {
            'fields': ('actif',)
        }),
        ('Dates', {
            'fields': ('date_creation',),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('date_creation',)
    
    def nombre_produits(self, obj):
        count = obj.produits.count()
        return format_html(
            '<span style="background: #f3e5f5; padding: 4px 12px; border-radius: 12px; '
            'color: #7b1fa2; font-weight: 600;">{}</span>',
            count
        )
    nombre_produits.short_description = "Produits"
    
    def apercu_logo(self, obj):
        if obj.logo:
            return format_html(
                '<img src="{}" style="max-height: 40px; max-width: 80px; '
                'border-radius: 4px; object-fit: contain;"/>',
                obj.logo.url
            )
        return format_html('<span style="color: #999;">Aucun logo</span>')
    apercu_logo.short_description = "Logo"
    
    def site_web_lien(self, obj):
        if obj.site_web:
            return format_html(
                '<a href="{}" target="_blank" style="color: #2196f3;">'
                '<i class="fas fa-external-link-alt"></i> Visiter</a>',
                obj.site_web
            )
        return "-"
    site_web_lien.short_description = "Site web"


# ============================================
# PRODUIT ADMIN
# ============================================

@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'apercu_image', 'nom_court', 'categorie', 'marque',
        'prix_achat', 'prix_vente', 'marge_beneficiaire', 'badges_statut', 
        'actif', 'date_creation'
    )
    
    list_filter = (
        'actif', 'en_promotion', 'nouveaute', 'produit_vedette',
        'categorie', 'marque', 'unite_mesure', 'date_creation'
    )
    
    search_fields = ('reference', 'nom', 'sku', 'code_barre', 'description_courte')
    
    prepopulated_fields = {'slug': ('nom',)}
    
    list_editable = ('actif',)
    
    date_hierarchy = 'date_creation'
    
    ordering = ('-date_creation',)
    
    readonly_fields = (
        'date_creation', 'date_modification', 'cree_par', 
        'apercu_image_principale', 'prix_ttc_calcule', 'marge_calculee'
    )
    
    fieldsets = (
        ('Informations de base', {
            'fields': (
                'reference', 'nom', 'slug', 
                'description_courte', 'description_longue'
            )
        }),
        ('Classification', {
            'fields': ('categorie', 'marque')
        }),
        ('Codes et références', {
            'fields': ('sku', 'code_barre'),
            'classes': ('collapse',)
        }),
        ('Tarification', {
            'fields': (
                ('prix_achat', 'prix_vente'),
                'tva',
                ('prix_ttc_calcule', 'marge_calculee')
            )
        }),
        ('Caractéristiques physiques', {
            'fields': ('unite_mesure', 'poids')
        }),
        ('Images', {
            'fields': ('image_principale', 'apercu_image_principale')
        }),
        ('Gestion des dates', {
            'fields': ('date_expiration', 'jours_avant_expiration'),
            'classes': ('collapse',)
        }),
        ('Statuts et badges', {
            'fields': ('actif', 'en_promotion', 'nouveaute', 'produit_vedette')
        }),
        ('Métadonnées', {
            'fields': ('cree_par', 'date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [ImageProduitInline, VarianteProduitInline, HistoriqueModificationInline]
    
    actions = [
        'activer_produits', 'desactiver_produits', 
        'marquer_en_promotion', 'retirer_promotion',
        'marquer_nouveaute', 'marquer_vedette'
    ]
    
    # Méthodes personnalisées pour l'affichage
    
    def nom_court(self, obj):
        """Affiche le nom tronqué avec tooltip"""
        nom = obj.nom[:50] + '...' if len(obj.nom) > 50 else obj.nom
        return format_html(
            '<span title="{}" style="font-weight: 500;">{}</span>',
            obj.nom, nom
        )
    nom_court.short_description = "Nom du produit"
    
    def apercu_image(self, obj):
        """Miniature de l'image principale"""
        if obj.image_principale:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 50px; '
                'border-radius: 8px; object-fit: cover; box-shadow: 0 2px 4px rgba(0,0,0,0.1);"/>',
                obj.image_principale.url
            )
        return format_html(
            '<div style="width: 50px; height: 50px; background: #f5f5f5; '
            'border-radius: 8px; display: flex; align-items: center; justify-content: center;">'
            '<span style="color: #999; font-size: 10px;">Sans image</span></div>'
        )
    apercu_image.short_description = "Image"
    
    def apercu_image_principale(self, obj):
        """Aperçu grande taille pour le formulaire"""
        if obj.image_principale:
            return format_html(
                '<img src="{}" style="max-width: 300px; border-radius: 8px; '
                'box-shadow: 0 4px 12px rgba(0,0,0,0.15);"/>',
                obj.image_principale.url
            )
        return "Aucune image principale"
    apercu_image_principale.short_description = "Aperçu de l'image"
    
    def marge_beneficiaire(self, obj):
        """Affiche la marge avec couleur conditionnelle"""
        marge = obj.calculer_marge()
        if marge < 10:
            color = '#f44336'  # Rouge
        elif marge < 30:
            color = '#ff9800'  # Orange
        else:
            color = '#4caf50'  # Vert
        
        return format_html(
            '<span style="background: {}; color: white; padding: 4px 10px; '
            'border-radius: 12px; font-weight: 600; font-size: 12px;">{:.1f}%</span>',
            color, marge
        )
    marge_beneficiaire.short_description = "Marge"
    
    def prix_ttc_calcule(self, obj):
        """Affiche le prix TTC calculé"""
        prix_ttc = obj.calculer_prix_ttc()
        return format_html(
            '<strong style="color: #2196f3; font-size: 16px;">{:.2f} HTG</strong>',
            prix_ttc
        )
    prix_ttc_calcule.short_description = "Prix TTC"
    
    def marge_calculee(self, obj):
        """Affiche la marge calculée avec barre de progression"""
        marge = obj.calculer_marge()
        width = min(marge, 100)
        
        if marge < 10:
            color = '#f44336'
        elif marge < 30:
            color = '#ff9800'
        else:
            color = '#4caf50'
        
        return format_html(
            '<div style="position: relative; width: 200px;">'
            '<div style="background: #e0e0e0; height: 20px; border-radius: 10px; overflow: hidden;">'
            '<div style="background: {}; width: {}%; height: 100%; transition: width 0.3s;"></div>'
            '</div>'
            '<span style="position: absolute; top: 0; left: 50%; transform: translateX(-50%); '
            'font-weight: 600; font-size: 12px; line-height: 20px;">{:.1f}%</span>'
            '</div>',
            color, width, marge
        )
    marge_calculee.short_description = "Marge bénéficiaire"
    
    def badges_statut(self, obj):
        """Affiche les badges de statut"""
        badges = []
        
        if obj.en_promotion:
            badges.append('<span style="background: #ff5722; color: white; padding: 3px 8px; '
                         'border-radius: 12px; font-size: 11px; font-weight: 600; margin-right: 4px;">'
                         '🔥 PROMO</span>')
        
        if obj.nouveaute:
            badges.append('<span style="background: #4caf50; color: white; padding: 3px 8px; '
                         'border-radius: 12px; font-size: 11px; font-weight: 600; margin-right: 4px;">'
                         '✨ NEW</span>')
        
        if obj.produit_vedette:
            badges.append('<span style="background: #ffc107; color: #333; padding: 3px 8px; '
                         'border-radius: 12px; font-size: 11px; font-weight: 600;">'
                         '⭐ VEDETTE</span>')
        
        return format_html(''.join(badges)) if badges else '-'
    badges_statut.short_description = "Badges"
    
    # Actions personnalisées
    
    @admin.action(description="✅ Activer les produits sélectionnés")
    def activer_produits(self, request, queryset):
        count = queryset.update(actif=True)
        self.message_user(request, f'{count} produit(s) activé(s) avec succès.')
    
    @admin.action(description="❌ Désactiver les produits sélectionnés")
    def desactiver_produits(self, request, queryset):
        count = queryset.update(actif=False)
        self.message_user(request, f'{count} produit(s) désactivé(s) avec succès.')
    
    @admin.action(description="🔥 Marquer en promotion")
    def marquer_en_promotion(self, request, queryset):
        count = queryset.update(en_promotion=True)
        self.message_user(request, f'{count} produit(s) marqué(s) en promotion.')
    
    @admin.action(description="🚫 Retirer de la promotion")
    def retirer_promotion(self, request, queryset):
        count = queryset.update(en_promotion=False)
        self.message_user(request, f'{count} produit(s) retiré(s) de la promotion.')
    
    @admin.action(description="✨ Marquer comme nouveauté")
    def marquer_nouveaute(self, request, queryset):
        count = queryset.update(nouveaute=True)
        self.message_user(request, f'{count} produit(s) marqué(s) comme nouveauté.')
    
    @admin.action(description="⭐ Marquer comme produit vedette")
    def marquer_vedette(self, request, queryset):
        count = queryset.update(produit_vedette=True)
        self.message_user(request, f'{count} produit(s) marqué(s) comme vedette.')
    
    def save_model(self, request, obj, form, change):
        """Enregistre l'utilisateur créateur"""
        if not change:
            obj.cree_par = request.user
        super().save_model(request, obj, form, change)


# ============================================
# IMAGE PRODUIT ADMIN
# ============================================

@admin.register(ImageProduit)
class ImageProduitAdmin(admin.ModelAdmin):
    list_display = ('produit', 'apercu', 'alt_text', 'ordre', 'date_ajout')
    list_filter = ('date_ajout',)
    search_fields = ('produit__nom', 'alt_text')
    list_editable = ('ordre',)
    ordering = ('produit', 'ordre')
    
    def apercu(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 60px; border-radius: 4px;"/>',
                obj.image.url
            )
        return "Aucune image"
    apercu.short_description = "Aperçu"


# ============================================
# VARIANTE PRODUIT ADMIN
# ============================================

@admin.register(VarianteProduit)
class VarianteProduitAdmin(admin.ModelAdmin):
    list_display = ('produit', 'nom', 'valeur', 'sku', 'prix_supplement', 'stock', 'actif')
    list_filter = ('actif', 'nom', 'date_creation')
    search_fields = ('produit__nom', 'nom', 'valeur', 'sku', 'code_barre')
    list_editable = ('actif', 'stock')
    ordering = ('produit', 'nom', 'valeur')


# ============================================
# HISTORIQUE MODIFICATION ADMIN
# ============================================

@admin.register(HistoriqueModificationProduit)
class HistoriqueModificationProduitAdmin(admin.ModelAdmin):
    list_display = ('produit', 'utilisateur', 'champ_modifie', 'date_modification', 'apercu_modifications')
    list_filter = ('champ_modifie', 'date_modification', 'utilisateur')
    search_fields = ('produit__nom', 'utilisateur__username', 'champ_modifie')
    date_hierarchy = 'date_modification'
    ordering = ('-date_modification',)
    
    readonly_fields = (
        'produit', 'utilisateur', 'champ_modifie', 
        'ancienne_valeur', 'nouvelle_valeur', 
        'date_modification', 'adresse_ip'
    )
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def apercu_modifications(self, obj):
        """Affiche un aperçu des modifications"""
        return format_html(
            '<div style="font-size: 12px;">'
            '<span style="color: #f44336; text-decoration: line-through;">{}</span> → '
            '<span style="color: #4caf50; font-weight: 600;">{}</span>'
            '</div>',
            obj.ancienne_valeur[:30], obj.nouvelle_valeur[:30]
        )
    apercu_modifications.short_description = "Changement"


