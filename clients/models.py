from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, EmailValidator
from django.utils import timezone
import uuid

class SegmentClient(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    critere_achat_minimum = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    critere_achat_maximum = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    remise_automatique = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Remise en %")
    couleur = models.CharField(max_length=7, default='#000000', help_text="Couleur d'affichage (hex)")
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nom']
        verbose_name = 'Segment de client'
        verbose_name_plural = 'Segments de clients'

    def __str__(self):
        return self.nom


class Client(models.Model):
    TYPE_CLIENT_CHOICES = [
        ('particulier', 'Particulier'),
        ('professionnel', 'Professionnel'),
        ('entreprise', 'Entreprise'),
    ]

    GENRE_CHOICES = [
        ('M', 'Monsieur'),
        ('F', 'Madame'),
        ('autre', 'Autre'),
    ]

    # Informations de base
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='client')
    numero_client = models.CharField(max_length=50, unique=True, editable=False)
    type_client = models.CharField(max_length=20, choices=TYPE_CLIENT_CHOICES, default='particulier')
    
    # Informations personnelles
    genre = models.CharField(max_length=10, choices=GENRE_CHOICES, null=True, blank=True)
    prenom = models.CharField(max_length=100)
    nom = models.CharField(max_length=100)
    date_naissance = models.DateField(null=True, blank=True)
    
    # Contact
    email = models.EmailField(validators=[EmailValidator()], unique=True)
    telephone = models.CharField(max_length=20)
    telephone_secondaire = models.CharField(max_length=20, blank=True)
    
    # Adresse
    adresse_ligne1 = models.CharField(max_length=255)
    adresse_ligne2 = models.CharField(max_length=255, blank=True)
    ville = models.CharField(max_length=100)
    code_postal = models.CharField(max_length=20, blank=True)
    pays = models.CharField(max_length=100, default='Haïti')
    
    # Informations entreprise (si professionnel)
    nom_entreprise = models.CharField(max_length=200, blank=True)
    numero_siret = models.CharField(max_length=50, blank=True)
    numero_tva = models.CharField(max_length=50, blank=True)
    
    # Segmentation
    segment = models.ForeignKey(SegmentClient, on_delete=models.SET_NULL, null=True, blank=True, related_name='clients')
    
    # Fidélité
    points_fidelite = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    total_achats = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    nombre_achats = models.IntegerField(default=0)
    date_premier_achat = models.DateField(null=True, blank=True)
    date_dernier_achat = models.DateField(null=True, blank=True)
    
    # Préférences
    newsletter = models.BooleanField(default=True)
    sms_marketing = models.BooleanField(default=False)
    
    # Notes
    notes = models.TextField(blank=True, help_text="Notes internes")
    
    # Statut
    actif = models.BooleanField(default=True)
    bloque = models.BooleanField(default=False)
    motif_blocage = models.TextField(blank=True)
    
    # Métadonnées
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='clients_crees')

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'
        indexes = [
            models.Index(fields=['numero_client']),
            models.Index(fields=['email']),
            models.Index(fields=['telephone']),
        ]

    def save(self, *args, **kwargs):
        if not self.numero_client:
            self.numero_client = self.generer_numero_client()
        super().save(*args, **kwargs)

    def generer_numero_client(self):
        prefix = 'CLI'
        dernier = Client.objects.order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_client.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:06d}"

    def __str__(self):
        return f"{self.numero_client} - {self.prenom} {self.nom}"

    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def adresse_complete(self):
        adresse = self.adresse_ligne1
        if self.adresse_ligne2:
            adresse += f", {self.adresse_ligne2}"
        adresse += f", {self.ville}"
        if self.code_postal:
            adresse += f" {self.code_postal}"
        adresse += f", {self.pays}"
        return adresse

    def panier_moyen(self):
        if self.nombre_achats > 0:
            return self.total_achats / self.nombre_achats
        return 0


class CarteFidelite(models.Model):
    STATUT_CHOICES = [
        ('active', 'Active'),
        ('suspendue', 'Suspendue'),
        ('expiree', 'Expirée'),
        ('annulee', 'Annulée'),
    ]

    client = models.OneToOneField(Client, on_delete=models.CASCADE, related_name='carte_fidelite')
    numero_carte = models.CharField(max_length=50, unique=True, editable=False)
    code_barre = models.CharField(max_length=50, unique=True, blank=True)
    
    points_actuels = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    points_totaux_gagnes = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    points_utilises = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    
    niveau = models.CharField(max_length=50, default='Bronze', help_text="Bronze, Argent, Or, Platine")
    multiplicateur_points = models.DecimalField(max_digits=3, decimal_places=2, default=1.00)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='active')
    date_activation = models.DateField(auto_now_add=True)
    date_expiration = models.DateField(null=True, blank=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Carte de fidélité'
        verbose_name_plural = 'Cartes de fidélité'

    def save(self, *args, **kwargs):
        if not self.numero_carte:
            self.numero_carte = self.generer_numero_carte()
        if not self.code_barre:
            self.code_barre = self.numero_carte
        super().save(*args, **kwargs)

    def generer_numero_carte(self):
        return f"FID{str(uuid.uuid4().int)[:12]}"

    def __str__(self):
        return f"Carte {self.numero_carte} - {self.client.nom_complet()}"

    def ajouter_points(self, points):
        points_ajoutes = int(points * float(self.multiplicateur_points))
        self.points_actuels += points_ajoutes
        self.points_totaux_gagnes += points_ajoutes
        self.save()
        return points_ajoutes

    def retirer_points(self, points):
        if self.points_actuels >= points:
            self.points_actuels -= points
            self.points_utilises += points
            self.save()
            return True
        return False


class HistoriquePointsFidelite(models.Model):
    TYPE_OPERATION_CHOICES = [
        ('gain', 'Gain'),
        ('utilisation', 'Utilisation'),
        ('expiration', 'Expiration'),
        ('ajustement', 'Ajustement'),
    ]

    carte_fidelite = models.ForeignKey(CarteFidelite, on_delete=models.CASCADE, related_name='historique_points')
    type_operation = models.CharField(max_length=20, choices=TYPE_OPERATION_CHOICES)
    points = models.IntegerField()
    solde_avant = models.IntegerField()
    solde_apres = models.IntegerField()
    motif = models.TextField()
    reference = models.CharField(max_length=100, blank=True, help_text="N° de vente, commande, etc.")
    date_operation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_operation']
        verbose_name = 'Historique de points'
        verbose_name_plural = 'Historiques de points'

    def __str__(self):
        return f"{self.get_type_operation_display()} - {self.points} pts - {self.carte_fidelite.numero_carte}"


class AdresseClient(models.Model):
    TYPE_ADRESSE_CHOICES = [
        ('facturation', 'Facturation'),
        ('livraison', 'Livraison'),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='adresses')
    type_adresse = models.CharField(max_length=20, choices=TYPE_ADRESSE_CHOICES)
    nom_destinataire = models.CharField(max_length=200, blank=True)
    adresse_ligne1 = models.CharField(max_length=255)
    adresse_ligne2 = models.CharField(max_length=255, blank=True)
    ville = models.CharField(max_length=100)
    code_postal = models.CharField(max_length=20, blank=True)
    pays = models.CharField(max_length=100, default='Haïti')
    telephone = models.CharField(max_length=20)
    par_defaut = models.BooleanField(default=False)
    instructions_livraison = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-par_defaut', '-date_creation']
        verbose_name = 'Adresse de client'
        verbose_name_plural = 'Adresses de clients'

    def __str__(self):
        return f"{self.get_type_adresse_display()} - {self.client.nom_complet()} - {self.ville}"