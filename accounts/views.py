from django.shortcuts import render, redirect
from django.contrib.auth import login
from .forms import SignUpForm
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
import json

from .forms import (
    ProfileForm, 
    CustomPasswordChangeForm, 
    NotificationPreferencesForm,
    PrivacySettingsForm
)
from .models import Profile


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard_admin:dashboard')  # ou '/dashboard/'

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # connexion auto
            return redirect('/dashboard/')
    else:
        form = SignUpForm()

    return render(request, 'registration/register.html', {'form': form})


@login_required
def profile(request):
    """Afficher le profil de l'utilisateur connecté"""
    return render(request, 'accounts/profile.html')



@login_required
def settings_view(request):
    """Vue principale des paramètres avec toutes les sections"""
    
    profile, created = Profile.objects.get_or_create(user=request.user)
    
    # Déterminer quelle section est soumise
    section = request.POST.get('section', None)
    
    # Initialiser les formulaires
    profile_form = ProfileForm(instance=profile)
    password_form = CustomPasswordChangeForm(user=request.user)
    notification_form = NotificationPreferencesForm(instance=profile)
    privacy_form = PrivacySettingsForm(instance=profile)
    
    if request.method == 'POST':
        
        # SECTION PROFIL
        if section == 'profile':
            profile_form = ProfileForm(request.POST, request.FILES, instance=profile)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Votre profil a été mis à jour avec succès !')
                return redirect('accounts:settings')
            else:
                messages.error(request, 'Erreur lors de la mise à jour du profil.')
        
        # SECTION MOT DE PASSE
        elif section == 'password':
            password_form = CustomPasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Votre mot de passe a été modifié avec succès !')
                return redirect('accounts:settings')
            else:
                messages.error(request, 'Erreur lors du changement de mot de passe.')
        
        # SECTION NOTIFICATIONS
        elif section == 'notifications':
            notification_form = NotificationPreferencesForm(request.POST, instance=profile)
            if notification_form.is_valid():
                notification_form.save()
                messages.success(request, 'Vos préférences de notification ont été enregistrées !')
                return redirect('accounts:settings')
        
        # SECTION CONFIDENTIALITÉ
        elif section == 'privacy':
            privacy_form = PrivacySettingsForm(request.POST, instance=profile)
            if privacy_form.is_valid():
                privacy_form.save()
                messages.success(request, 'Vos paramètres de confidentialité ont été enregistrés !')
                return redirect('accounts:settings')

    context = {
        'profile_form': profile_form,
        'password_form': password_form,
        'notification_form': notification_form,
        'privacy_form': privacy_form,
    }

    return render(request, 'accounts/settings.html', context)


@login_required
def update_profile(request):
    """Mettre à jour le profil utilisateur"""
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user.profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Votre profil a été mis à jour avec succès !')
            return redirect('accounts:settings')
        else:
            messages.error(request, 'Erreur lors de la mise à jour du profil.')
    return redirect('accounts:settings')


@login_required
def change_password(request):
    """Changer le mot de passe"""
    if request.method == 'POST':
        form = CustomPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            # Important : maintenir la session après changement de mot de passe
            update_session_auth_hash(request, user)
            messages.success(request, 'Votre mot de passe a été modifié avec succès !')
            return redirect('accounts:settings')
        else:
            messages.error(request, 'Erreur lors du changement de mot de passe. Vérifiez vos informations.')
    return redirect('accounts:settings')


@login_required
@require_POST
def update_notification_preferences(request):
    """Mettre à jour les préférences de notification"""
    profile = request.user.profile
    
    # Récupérer les données JSON si AJAX, sinon POST standard
    if request.content_type == 'application/json':
        data = json.loads(request.body)
    else:
        data = request.POST
    
    profile.email_notifications = data.get('email_notifications') == 'true' or 'email_notifications' in data
    profile.stock_alerts = data.get('stock_alerts') == 'true' or 'stock_alerts' in data
    profile.weekly_reports = data.get('weekly_reports') == 'true' or 'weekly_reports' in data
    profile.feature_updates = data.get('feature_updates') == 'true' or 'feature_updates' in data
    profile.save()
    
    if request.content_type == 'application/json':
        return JsonResponse({'success': True, 'message': 'Préférences enregistrées'})
    
    messages.success(request, 'Vos préférences de notification ont été enregistrées !')
    return redirect('accounts:settings')


@login_required
@require_POST
def update_privacy_settings(request):
    """Mettre à jour les paramètres de confidentialité"""
    profile = request.user.profile
    
    if request.content_type == 'application/json':
        data = json.loads(request.body)
    else:
        data = request.POST
    
    profile.public_profile = data.get('public_profile') == 'true' or 'public_profile' in data
    profile.show_email = data.get('show_email') == 'true' or 'show_email' in data
    profile.public_stats = data.get('public_stats') == 'true' or 'public_stats' in data
    profile.save()
    
    if request.content_type == 'application/json':
        return JsonResponse({'success': True, 'message': 'Paramètres enregistrés'})
    
    messages.success(request, 'Vos paramètres de confidentialité ont été enregistrés !')
    return redirect('accounts:settings')


@login_required
@require_POST
def enable_2fa(request):
    """Activer l'authentification à deux facteurs"""
    profile = request.user.profile
    profile.two_factor_enabled = True
    profile.save()
    
    messages.success(request, 'L\'authentification à deux facteurs a été activée !')
    return redirect('accounts:settings')


@login_required
def download_user_data(request):
    """Télécharger toutes les données utilisateur (RGPD)"""
    user = request.user
    profile = user.profile
    
    # Créer un dictionnaire avec toutes les données
    data = {
        'user': {
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'date_joined': user.date_joined.isoformat(),
        },
        'profile': {
            'phone': profile.phone,
            'address': profile.address,
            'bio': profile.bio,
        },
        'preferences': {
            'email_notifications': profile.email_notifications,
            'stock_alerts': profile.stock_alerts,
            'weekly_reports': profile.weekly_reports,
            'feature_updates': profile.feature_updates,
        }
    }
    
    # Convertir en JSON
    json_data = json.dumps(data, indent=2, ensure_ascii=False)
    
    # Retourner comme fichier téléchargeable
    response = HttpResponse(json_data, content_type='application/json')
    response['Content-Disposition'] = f'attachment; filename="mes_donnees_{user.username}.json"'
    return response


@login_required
@require_POST
def deactivate_account(request):
    """Désactiver le compte utilisateur"""
    user = request.user
    user.is_active = False
    user.save()
    
    messages.info(request, 'Votre compte a été désactivé.')
    return redirect('logout')


@login_required
@require_POST
def delete_account(request):
    confirmation = request.POST.get('confirmation', '').strip().upper()

    if confirmation == 'SUPPRIMER':
        user = request.user
        user.delete()
        messages.warning(request, 'Votre compte a été supprimé définitivement.')
        return redirect('core:home')
    else:
        messages.error(request, 'Confirmation incorrecte.')
        return redirect('accounts:settings')
