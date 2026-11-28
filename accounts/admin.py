# recrutement/admin.py
from django.contrib import admin
from .models import CandidateFile
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from .models import Profile


@admin.register(CandidateFile)
class CandidateFileAdmin(admin.ModelAdmin):
    list_display = ('fullname', 'email', 'position', 'location', 'created_at', 'consent')
    search_fields = ('fullname', 'email', 'position', 'location', 'source')
    list_filter = ('position', 'location', 'source', 'consent', 'created_at')
    #date_hierarchy = 'created_at'




# ============================================================================
# OPTION 3: Actions personnalisées en masse (BONUS)
# ============================================================================

@admin.action(description='Activer les notifications email')
def enable_email_notifications(modeladmin, request, queryset):
    """Activer les notifications email pour les profils sélectionnés"""
    updated = queryset.update(email_notifications=True)
    modeladmin.message_user(request, f'{updated} profil(s) mis à jour.')


@admin.action(description='Désactiver les notifications email')
def disable_email_notifications(modeladmin, request, queryset):
    """Désactiver les notifications email pour les profils sélectionnés"""
    updated = queryset.update(email_notifications=False)
    modeladmin.message_user(request, f'{updated} profil(s) mis à jour.')


@admin.action(description='Activer 2FA pour les utilisateurs sélectionnés')
def enable_2fa(modeladmin, request, queryset):
    """Activer 2FA en masse"""
    updated = queryset.update(two_factor_enabled=True)
    modeladmin.message_user(request, f'2FA activé pour {updated} utilisateur(s).')


# ============================================================================
# EXEMPLE D'ADMIN AVANCÉ AVEC STATISTIQUES (OPTIONNEL)
# ============================================================================

from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta

@admin.register(Profile)
class ProfileAdminAdvanced(admin.ModelAdmin):
    """Version avancée avec statistiques et filtres personnalisés"""
    
    list_display = [
        'user',
        'avatar_preview',
        'phone',
        'notifications_status',
        'security_status',
        'created_at'
    ]
    
    list_filter = [
        'email_notifications',
        'stock_alerts',
        'two_factor_enabled',
        'public_profile',
        ('created_at', admin.DateFieldListFilter),
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'user__first_name',
        'user__last_name',
        'phone'
    ]
    
    readonly_fields = [
        'created_at',
        'updated_at',
        'avatar_preview_large',
        'user_statistics'
    ]
    
    fieldsets = (
        ('Utilisateur', {
            'fields': ('user', 'user_statistics')
        }),
        ('Informations personnelles', {
            'fields': ('avatar', 'avatar_preview_large', 'phone', 'address', 'bio')
        }),
        ('Préférences de notification', {
            'fields': (
                'email_notifications',
                'stock_alerts',
                'weekly_reports',
                'feature_updates'
            ),
            'classes': ('collapse',)
        }),
        ('Confidentialité', {
            'fields': (
                'public_profile',
                'show_email',
                'public_stats'
            ),
            'classes': ('collapse',)
        }),
        ('Sécurité', {
            'fields': ('two_factor_enabled',),
            'classes': ('collapse',)
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = [
        enable_email_notifications,
        disable_email_notifications,
        enable_2fa
    ]
    
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" width="40" height="40" style="border-radius: 50%; object-fit: cover;" />',
                obj.avatar.url
            )
        return format_html(
            '<div style="width: 40px; height: 40px; border-radius: 50%; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; display: flex; align-items: center; justify-content: center; font-weight: bold; font-size: 16px;">{}</div>',
            obj.user.first_name[0].upper() if obj.user.first_name else obj.user.username[0].upper()
        )
    avatar_preview.short_description = 'Avatar'
    
    def avatar_preview_large(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" width="150" height="150" style="border-radius: 12px; object-fit: cover; box-shadow: 0 4px 8px rgba(0,0,0,0.1);" />',
                obj.avatar.url
            )
        return "Aucun avatar"
    avatar_preview_large.short_description = 'Prévisualisation'
    
    def notifications_status(self, obj):
        """Statut des notifications"""
        active_count = sum([
            obj.email_notifications,
            obj.stock_alerts,
            obj.weekly_reports,
            obj.feature_updates
        ])
        
        color = '#10b981' if active_count >= 3 else '#f59e0b' if active_count >= 1 else '#ef4444'
        
        return format_html(
            '<span style="background: {}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600;">{}/4 actives</span>',
            color,
            active_count
        )
    notifications_status.short_description = 'Notifications'
    
    def security_status(self, obj):
        """Statut de sécurité"""
        if obj.two_factor_enabled:
            return format_html(
                '<span style="background: #10b981; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600;"><i class="fas fa-shield-alt"></i> 2FA Actif</span>'
            )
        return format_html(
            '<span style="background: #ef4444; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600;">2FA Inactif</span>'
        )
    security_status.short_description = 'Sécurité'
    
    def user_statistics(self, obj):
        """Afficher des statistiques sur l'utilisateur"""
        user = obj.user
        
        # Exemple de stats (à adapter selon votre modèle)
        stats = f"""
        <div style="background: #f8f9fa; padding: 15px; border-radius: 8px;">
            <p><strong>Username:</strong> {user.username}</p>
            <p><strong>Email:</strong> {user.email}</p>
            <p><strong>Membre depuis:</strong> {user.date_joined.strftime('%d/%m/%Y')}</p>
            <p><strong>Dernière connexion:</strong> {user.last_login.strftime('%d/%m/%Y %H:%M') if user.last_login else 'Jamais'}</p>
            <p><strong>Staff:</strong> {'Oui' if user.is_staff else 'Non'}</p>
            <p><strong>Actif:</strong> {'Oui' if user.is_active else 'Non'}</p>
        </div>
        """
        return format_html(stats)
    user_statistics.short_description = 'Statistiques utilisateur'
    
    def get_queryset(self, request):
        """Optimiser les requêtes"""
        qs = super().get_queryset(request)
        return qs.select_related('user')

