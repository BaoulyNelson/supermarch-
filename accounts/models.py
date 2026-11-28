from django.db import models
from django.contrib.auth.models import User


from django.dispatch import receiver
class CandidateFile(models.Model):
    fullname = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20,unique=True)
    position = models.CharField(max_length=200)
    location = models.CharField(max_length=200, blank=True)
    message = models.TextField(blank=True)
    source = models.CharField(max_length=200, blank=True)

    cv = models.FileField(upload_to='candidatures/')

    consent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.fullname} - {self.position}"




# ============================================================================
# FICHIER 1: accounts/models.py
# Modèle Profile pour stocker les données additionnelles
# ============================================================================



class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    bio = models.TextField(blank=True)
    
    # Préférences de notification
    email_notifications = models.BooleanField(default=True)
    stock_alerts = models.BooleanField(default=True)
    weekly_reports = models.BooleanField(default=False)
    feature_updates = models.BooleanField(default=True)
    
    # Confidentialité
    public_profile = models.BooleanField(default=False)
    show_email = models.BooleanField(default=False)
    public_stats = models.BooleanField(default=False)
    
    # Sécurité
    two_factor_enabled = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Profile de {self.user.username}"





# ============================================================================
# FICHIER 5: settings.html (Template mis à jour avec les bonnes actions)
# ============================================================================

"""
Dans votre template settings.html, modifiez les formulaires comme suit :

<!-- Profile Settings -->
<form method="post" action="{% url 'accounts:update_profile' %}" enctype="multipart/form-data">
    {% csrf_token %}
    {{ profile_form.as_p }}
    <button type="submit">Enregistrer</button>
</form>

<!-- Password Change -->
<form method="post" action="{% url 'accounts:change_password' %}">
    {% csrf_token %}
    {{ password_form.as_p }}
    <button type="submit">Changer le mot de passe</button>
</form>

<!-- Notifications (avec AJAX pour les toggles) -->
<form id="notificationForm">
    {% csrf_token %}
    <input type="checkbox" name="email_notifications" {% if user.profile.email_notifications %}checked{% endif %}>
    <!-- Autres checkboxes -->
</form>

<script>
// Enregistrer automatiquement les préférences au changement
document.querySelectorAll('#notificationForm input').forEach(input => {
    input.addEventListener('change', function() {
        const formData = new FormData(document.getElementById('notificationForm'));
        
        fetch('{% url "accounts:update_notifications" %}', {
            method: 'POST',
            body: formData,
            headers: {
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
            }
        }).then(response => response.json())
          .then(data => {
              console.log('Préférences enregistrées');
          });
    });
});
</script>

<!-- 2FA -->
<form method="post" action="{% url 'accounts:enable_2fa' %}">
    {% csrf_token %}
    <button type="submit">Activer 2FA</button>
</form>

<!-- Télécharger données -->
<a href="{% url 'accounts:download_data' %}" class="btn btn-outline-danger">
    Télécharger mes données
</a>

<!-- Désactiver compte -->
<form method="post" action="{% url 'accounts:deactivate_account' %}">
    {% csrf_token %}
    <button type="submit">Désactiver mon compte</button>
</form>

<!-- Supprimer compte -->
<form method="post" action="{% url 'accounts:delete_account' %}">
    {% csrf_token %}
    <input type="hidden" name="confirmation" value="SUPPRIMER">
    <button type="submit">Supprimer définitivement</button>
</form>
"""






