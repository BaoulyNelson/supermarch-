from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from produits.models import Produit, Categorie
from clients.models import Client, SegmentClient
import uuid

class Coupon(models.Model):
    TYPE_CHOICES = [
        ('pourcentage', 'Pourcentage'),
        ('montant_fixe', 'Montant fixe'),
        ('livraison_gratuite', 'Livraison gratuite'),
        ('produit_gratuit', 'Produit gratuit'),
    ]

    STATUT_CHOICES = [
        ('actif', 'Actif'),
        ('inactif', 'Inactif'),
        ('expire', 'Expiré'),
        ('epuise', 'Épuisé'),
    ]

    code = models.CharField(max_length=50, unique=True)
    nom = models.CharField(max_length=200)
    description = models.TextField()
    
    type_coupon = models.CharField(max_length=30, choices=TYPE_CHOICES)
    valeur = models.DecimalField(max_digits=10, decimal_places=2, help_text="Pourcentage ou montant")
    
    # Conditions d'utilisation
    montant_minimum_achat = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    quantite_minimum_articles = models.IntegerField(default=0)
    
    # Produits et catégories
    produits = models.ManyToManyField(Produit, blank=True, related_name='coupons')
    categories = models.ManyToManyField(Categorie, blank=True, related_name='coupons')
    tous_produits = models.BooleanField(default=True)
    
    # Clients
    clients = models.ManyToManyField(Client, blank=True, related_name='coupons')
    segments = models.ManyToManyField(SegmentClient, blank=True, related_name='coupons')
    tous_clients = models.BooleanField(default=True)
    premier_achat_seulement = models.BooleanField(default=False)
    
    # Limites
    nombre_utilisations_max = models.IntegerField(null=True, blank=True, help_text="Nombre total d'utilisations")
    nombre_utilisations_par_client = models.IntegerField(default=1)
    nombre_utilisations_actuelles = models.IntegerField(default=0)
    
    # Dates
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField(null=True, blank=True)
    
    # Statut
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='actif')
    
    # Métadonnées
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Coupon'
        verbose_name_plural = 'Coupons'

    def __str__(self):
        return f"{self.code} - {self.nom}"

    def est_valide(self):
        from django.utils import timezone
        now = timezone.now()
        
        if self.statut != 'actif':
            return False
        
        if now < self.date_debut:
            return False
        
        if self.date_fin and now > self.date_fin:
            return False
        
        if self.nombre_utilisations_max and self.nombre_utilisations_actuelles >= self.nombre_utilisations_max:
            return False
        
        return True

    def peut_utiliser(self, client, montant_achat):
        if not self.est_valide():
            return False
        
        if montant_achat < self.montant_minimum_achat:
            return False
        
        if not self.tous_clients:
            if client not in self.clients.all() and client.segment not in self.segments.all():
                return False
        
        # Vérifier le nombre d'utilisations par client
        utilisations = UtilisationCoupon.objects.filter(coupon=self, client=client).count()
        if utilisations >= self.nombre_utilisations_par_client:
            return False
        
        return True


class Promotion(models.Model):
    TYPE_CHOICES = [
        ('2_pour_1', '2 pour 1'),
        ('3_pour_2', '3 pour 2'),
        ('pourcentage', 'Pourcentage de réduction'),
        ('prix_fixe', 'Prix fixe'),
        ('lot', 'Lot promotionnel'),
    ]

    STATUT_CHOICES = [
        ('programmee', 'Programmée'),
        ('active', 'Active'),
        ('terminee', 'Terminée'),
        ('annulee', 'Annulée'),
    ]

    nom = models.CharField(max_length=200)
    description = models.TextField()
    type_promotion = models.CharField(max_length=30, choices=TYPE_CHOICES)
    
    # Réduction
    reduction_pourcentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    prix_promotionnel = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Produits concernés
    produits = models.ManyToManyField(Produit, related_name='promotions')
    categories = models.ManyToManyField(Categorie, blank=True, related_name='promotions')
    
    # Conditions
    quantite_requise = models.IntegerField(default=1, help_text="Quantité pour déclencher la promo")
    quantite_gratuite = models.IntegerField(default=0)
    
    # Dates
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()
    
    # Statut
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='programmee')
    priorite = models.IntegerField(default=0, help_text="Plus le nombre est élevé, plus la priorité est haute")
    
    # Affichage
    image = models.ImageField(upload_to='promotions/', null=True, blank=True)
    visible_site_web = models.BooleanField(default=True)
    visible_magasin = models.BooleanField(default=True)
    
    # Statistiques
    nombre_utilisations = models.IntegerField(default=0)
    montant_total_economise = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-date_debut', '-priorite']
        verbose_name = 'Promotion'
        verbose_name_plural = 'Promotions'

    def __str__(self):
        return f"{self.nom} ({self.get_type_promotion_display()})"

    def est_active(self):
        from django.utils import timezone
        now = timezone.now()
        return self.statut == 'active' and self.date_debut <= now <= self.date_fin


class UtilisationCoupon(models.Model):
    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name='utilisations')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='coupons_utilises')
    
    montant_reduction = models.DecimalField(max_digits=10, decimal_places=2)
    montant_achat = models.DecimalField(max_digits=10, decimal_places=2)
    
    numero_vente = models.CharField(max_length=100)
    
    date_utilisation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_utilisation']
        verbose_name = 'Utilisation de coupon'
        verbose_name_plural = 'Utilisations de coupons'

    def __str__(self):
        return f"{self.coupon.code} - {self.client.nom_complet()} - {self.date_utilisation}"


class ReductionFidelite(models.Model):
    nom = models.CharField(max_length=200)
    description = models.TextField()
    
    points_requis = models.IntegerField(validators=[MinValueValidator(1)])
    reduction_pourcentage = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    montant_minimum_achat = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Produits et catégories
    produits = models.ManyToManyField(Produit, blank=True, related_name='reductions_fidelite')
    categories = models.ManyToManyField(Categorie, blank=True, related_name='reductions_fidelite')
    tous_produits = models.BooleanField(default=True)
    
    actif = models.BooleanField(default=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['points_requis']
        verbose_name = 'Réduction fidélité'
        verbose_name_plural = 'Réductions fidélité'

    def __str__(self):
        return f"{self.nom} - {self.points_requis} pts = {self.reduction_pourcentage}%"


class OffreSpeciale(models.Model):
    TYPE_CHOICES = [
        ('happy_hour', 'Happy Hour'),
        ('soldes', 'Soldes'),
        ('destock', 'Déstockage'),
        ('nouvelle_collection', 'Nouvelle collection'),
        ('anniversaire', 'Anniversaire'),
    ]

    titre = models.CharField(max_length=200)
    description = models.TextField()
    type_offre = models.CharField(max_length=30, choices=TYPE_CHOICES)
    
    reduction_pourcentage = models.DecimalField(max_digits=5, decimal_places=2)
    
    produits = models.ManyToManyField(Produit, related_name='offres_speciales')
    categories = models.ManyToManyField(Categorie, blank=True, related_name='offres_speciales')
    
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()
    
    banniere = models.ImageField(upload_to='offres_speciales/', null=True, blank=True)
    
    actif = models.BooleanField(default=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_debut']
        verbose_name = 'Offre spéciale'
        verbose_name_plural = 'Offres spéciales'

    def __str__(self):
        return self.titre