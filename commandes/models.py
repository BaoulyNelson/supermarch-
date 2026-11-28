from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from clients.models import Client, AdresseClient
from produits.models import Produit, VarianteProduit
from reduction_coupons.models import Coupon
from decimal import Decimal

class Commande(models.Model):
    STATUT_CHOICES = [
        ('panier', 'Panier'),
        ('validee', 'Validée'),
        ('payee', 'Payée'),
        ('en_preparation', 'En préparation'),
        ('prete', 'Prête'),
        ('en_livraison', 'En livraison'),
        ('livree', 'Livrée'),
        ('annulee', 'Annulée'),
    ]

    MODE_LIVRAISON_CHOICES = [
        ('standard', 'Livraison standard'),
        ('express', 'Livraison express'),
        ('retrait', 'Retrait en magasin'),
    ]

    numero_commande = models.CharField(max_length=100, unique=True, editable=False)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name='commandes')
    
    # Adresses
    adresse_facturation = models.ForeignKey(AdresseClient, on_delete=models.PROTECT, related_name='commandes_facturation')
    adresse_livraison = models.ForeignKey(AdresseClient, on_delete=models.PROTECT, related_name='commandes_livraison')
    
    # Montants
    montant_articles = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_remise = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    frais_livraison = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_total_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_tva = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_total_ttc = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Livraison
    mode_livraison = models.CharField(max_length=20, choices=MODE_LIVRAISON_CHOICES, default='standard')
    date_livraison_souhaitee = models.DateField(null=True, blank=True)
    creneau_livraison = models.CharField(max_length=50, blank=True, help_text="Ex: 9h-12h, 14h-18h")
    instructions_livraison = models.TextField(blank=True)
    
    # Coupons
    coupons = models.ManyToManyField(Coupon, blank=True, related_name='commandes')
    
    # Statut
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='panier')
    
    # Dates
    date_creation = models.DateTimeField(auto_now_add=True)
    date_validation = models.DateTimeField(null=True, blank=True)
    date_paiement = models.DateTimeField(null=True, blank=True)
    date_livraison_reelle = models.DateTimeField(null=True, blank=True)
    
    # Notes
    notes_client = models.TextField(blank=True)
    notes_internes = models.TextField(blank=True)
    
    # Traitement
    preparee_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='commandes_preparees')
    livree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='commandes_livrees')

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Commande'
        verbose_name_plural = 'Commandes'
        indexes = [
            models.Index(fields=['-date_creation']),
            models.Index(fields=['numero_commande']),
            models.Index(fields=['statut']),
        ]

    def save(self, *args, **kwargs):
        if not self.numero_commande:
            self.numero_commande = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"CMD{timezone.now().strftime('%Y%m%d')}"
        dernier = Commande.objects.filter(numero_commande__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_commande.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:05d}"

    def __str__(self):
        return f"{self.numero_commande} - {self.client.nom_complet()}"

    def calculer_montants(self):
        """Calculer tous les montants de la commande"""
        lignes = self.lignes.all()
        
        self.montant_articles = sum(ligne.montant_total for ligne in lignes)
        self.montant_total_ht = self.montant_articles - self.montant_remise
        self.montant_tva = sum(ligne.montant_tva for ligne in lignes)
        self.montant_total_ttc = self.montant_total_ht + self.montant_tva + self.frais_livraison


class LigneCommande(models.Model):
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name='lignes')
    produit = models.ForeignKey(Produit, on_delete=models.PROTECT)
    variante = models.ForeignKey(VarianteProduit, on_delete=models.PROTECT, null=True, blank=True)
    
    quantite = models.IntegerField(validators=[MinValueValidator(1)])
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    taux_tva = models.DecimalField(max_digits=5, decimal_places=2, default=10.00)
    
    remise_pourcentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    montant_remise = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    montant_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_tva = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    quantite_preparee = models.IntegerField(default=0)
    quantite_livree = models.IntegerField(default=0)

    class Meta:
        ordering = ['id']
        verbose_name = 'Ligne de commande'
        verbose_name_plural = 'Lignes de commande'

    def save(self, *args, **kwargs):
        montant_base = Decimal(str(self.quantite)) * self.prix_unitaire
        self.montant_remise = montant_base * (self.remise_pourcentage / 100)
        self.montant_ht = montant_base - self.montant_remise
        self.montant_tva = self.montant_ht * (self.taux_tva / 100)
        self.montant_total = self.montant_ht + self.montant_tva
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.commande.numero_commande} - {self.produit.nom} x{self.quantite}"


class SuiviCommande(models.Model):
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name='suivis')
    statut = models.CharField(max_length=20)
    commentaire = models.TextField(blank=True)
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    date_changement = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_changement']
        verbose_name = 'Suivi de commande'
        verbose_name_plural = 'Suivis de commandes'

    def __str__(self):
        return f"{self.commande.numero_commande} - {self.statut}"


class Panier(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='paniers')
    session_id = models.CharField(max_length=100, blank=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Panier'
        verbose_name_plural = 'Paniers'

    def __str__(self):
        return f"Panier {self.client.nom_complet()}"

    def montant_total(self):
        return sum(ligne.montant_total() for ligne in self.lignes.all())

    def nombre_articles(self):
        return sum(ligne.quantite for ligne in self.lignes.all())


class LignePanier(models.Model):
    panier = models.ForeignKey(Panier, on_delete=models.CASCADE, related_name='lignes')
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    variante = models.ForeignKey(VarianteProduit, on_delete=models.CASCADE, null=True, blank=True)
    quantite = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    date_ajout = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['panier', 'produit', 'variante']
        verbose_name = 'Ligne de panier'
        verbose_name_plural = 'Lignes de panier'

    def __str__(self):
        return f"{self.produit.nom} x{self.quantite}"

    def prix_unitaire(self):
        prix = self.produit.prix_vente
        if self.variante:
            prix += self.variante.prix_supplement
        return prix

    def montant_total(self):
        return self.prix_unitaire() * self.quantite


class CreneauLivraison(models.Model):
    JOUR_SEMAINE_CHOICES = [
        (0, 'Lundi'),
        (1, 'Mardi'),
        (2, 'Mercredi'),
        (3, 'Jeudi'),
        (4, 'Vendredi'),
        (5, 'Samedi'),
        (6, 'Dimanche'),
    ]

    jour_semaine = models.IntegerField(choices=JOUR_SEMAINE_CHOICES)
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    capacite_max = models.IntegerField(default=10, help_text="Nombre max de livraisons")
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ['jour_semaine', 'heure_debut']
        verbose_name = 'Créneau de livraison'
        verbose_name_plural = 'Créneaux de livraison'
        unique_together = ['jour_semaine', 'heure_debut', 'heure_fin']

    def __str__(self):
        return f"{self.get_jour_semaine_display()} {self.heure_debut}-{self.heure_fin}"


class NotificationCommande(models.Model):
    TYPE_CHOICES = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('push', 'Notification push'),
    ]

    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name='notifications')
    type_notification = models.CharField(max_length=20, choices=TYPE_CHOICES)
    message = models.TextField()
    envoyee = models.BooleanField(default=False)
    date_envoi = models.DateTimeField(null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Notification de commande'
        verbose_name_plural = 'Notifications de commandes'

    def __str__(self):
        return f"{self.commande.numero_commande} - {self.get_type_notification_display()}"