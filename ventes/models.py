from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from produits.models import Produit, VarianteProduit
from clients.models import Client, CarteFidelite
from stocks.models import Stock
from reduction_coupons.models import Coupon
from decimal import Decimal

class Caisse(models.Model):
    STATUT_CHOICES = [
        ('ouverte', 'Ouverte'),
        ('fermee', 'Fermée'),
        ('en_maintenance', 'En maintenance'),
    ]

    numero_caisse = models.CharField(max_length=50, unique=True)
    nom = models.CharField(max_length=100)
    emplacement = models.CharField(max_length=200)
    
    fond_caisse = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_actuel = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='fermee')
    caissier_actuel = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='caisse_active')
    
    date_ouverture = models.DateTimeField(null=True, blank=True)
    date_fermeture = models.DateTimeField(null=True, blank=True)
    
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['numero_caisse']
        verbose_name = 'Caisse'
        verbose_name_plural = 'Caisses'

    def __str__(self):
        return f"{self.numero_caisse} - {self.nom}"


class SessionCaisse(models.Model):
    STATUT_CHOICES = [
        ('ouverte', 'Ouverte'),
        ('fermee', 'Fermée'),
    ]

    caisse = models.ForeignKey(Caisse, on_delete=models.CASCADE, related_name='sessions')
    caissier = models.ForeignKey(User, on_delete=models.PROTECT, related_name='sessions_caisse')
    
    numero_session = models.CharField(max_length=100, unique=True, editable=False)
    
    montant_ouverture = models.DecimalField(max_digits=10, decimal_places=2)
    montant_theorique = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_reel = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    ecart = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    nombre_ventes = models.IntegerField(default=0)
    montant_total_ventes = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    date_ouverture = models.DateTimeField(auto_now_add=True)
    date_fermeture = models.DateTimeField(null=True, blank=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='ouverte')
    
    notes_ouverture = models.TextField(blank=True)
    notes_fermeture = models.TextField(blank=True)

    class Meta:
        ordering = ['-date_ouverture']
        verbose_name = 'Session de caisse'
        verbose_name_plural = 'Sessions de caisse'

    def save(self, *args, **kwargs):
        if not self.numero_session:
            self.numero_session = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"SC{timezone.now().strftime('%Y%m%d')}"
        dernier = SessionCaisse.objects.filter(numero_session__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_session.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:03d}"

    def __str__(self):
        return f"{self.numero_session} - {self.caissier.get_full_name()}"


class Vente(models.Model):
    STATUT_CHOICES = [
        ('en_cours', 'En cours'),
        ('validee', 'Validée'),
        ('annulee', 'Annulée'),
        ('remboursee', 'Remboursée'),
    ]

    numero_vente = models.CharField(max_length=100, unique=True, editable=False)
    numero_ticket = models.CharField(max_length=100, unique=True, editable=False)
    
    session_caisse = models.ForeignKey(SessionCaisse, on_delete=models.PROTECT, related_name='ventes')
    caissier = models.ForeignKey(User, on_delete=models.PROTECT, related_name='ventes')
    
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='ventes')
    carte_fidelite = models.ForeignKey(CarteFidelite, on_delete=models.SET_NULL, null=True, blank=True, related_name='ventes')
    
    # Montants
    montant_articles = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_remise = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_tva = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_ttc = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_paye = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    monnaie_rendue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Coupons et fidélité
    coupons_utilises = models.ManyToManyField(Coupon, blank=True, related_name='ventes')
    points_fidelite_gagnes = models.IntegerField(default=0)
    points_fidelite_utilises = models.IntegerField(default=0)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_cours')
    
    notes = models.TextField(blank=True)
    
    date_vente = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_vente']
        verbose_name = 'Vente'
        verbose_name_plural = 'Ventes'
        indexes = [
            models.Index(fields=['-date_vente']),
            models.Index(fields=['numero_vente']),
            models.Index(fields=['statut']),
        ]

    def save(self, *args, **kwargs):
        if not self.numero_vente:
            self.numero_vente = self.generer_numero_vente()
        if not self.numero_ticket:
            self.numero_ticket = self.generer_numero_ticket()
        super().save(*args, **kwargs)

    def generer_numero_vente(self):
        from django.utils import timezone
        prefix = f"V{timezone.now().strftime('%Y%m%d')}"
        dernier = Vente.objects.filter(numero_vente__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_vente.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:05d}"

    def generer_numero_ticket(self):
        from django.utils import timezone
        prefix = f"T{timezone.now().strftime('%Y%m%d%H%M')}"
        import random
        return f"{prefix}{random.randint(1000, 9999)}"

    def calculer_montants(self):
        lignes = self.lignes.all()
        self.montant_articles = sum(ligne.montant_total for ligne in lignes)
        self.montant_ht = self.montant_articles - self.montant_remise
        self.montant_tva = sum(ligne.montant_tva for ligne in lignes)
        self.montant_ttc = self.montant_ht + self.montant_tva

    def __str__(self):
        return f"{self.numero_vente} - {self.montant_ttc}HTG"


class LigneVente(models.Model):
    vente = models.ForeignKey(Vente, on_delete=models.CASCADE, related_name='lignes')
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

    class Meta:
        ordering = ['id']
        verbose_name = 'Ligne de vente'
        verbose_name_plural = 'Lignes de vente'

    def save(self, *args, **kwargs):
        montant_base = Decimal(str(self.quantite)) * self.prix_unitaire
        self.montant_remise = montant_base * (self.remise_pourcentage / 100)
        self.montant_ht = montant_base - self.montant_remise
        self.montant_tva = self.montant_ht * (self.taux_tva / 100)
        self.montant_total = self.montant_ht + self.montant_tva
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.vente.numero_vente} - {self.produit.nom} x{self.quantite}"


class RetourVente(models.Model):
    MOTIF_CHOICES = [
        ('defectueux', 'Produit défectueux'),
        ('erreur', 'Erreur de caisse'),
        ('insatisfaction', 'Client insatisfait'),
        ('perime', 'Produit périmé'),
        ('autre', 'Autre'),
    ]

    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('accepte', 'Accepté'),
        ('refuse', 'Refusé'),
        ('rembourse', 'Remboursé'),
    ]

    vente = models.ForeignKey(Vente, on_delete=models.CASCADE, related_name='retours')
    numero_retour = models.CharField(max_length=100, unique=True, editable=False)
    
    motif = models.CharField(max_length=20, choices=MOTIF_CHOICES)
    description = models.TextField()
    
    montant_retour = models.DecimalField(max_digits=10, decimal_places=2)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    
    traite_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='retours_traites')
    date_retour = models.DateTimeField(auto_now_add=True)
    date_traitement = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date_retour']
        verbose_name = 'Retour de vente'
        verbose_name_plural = 'Retours de ventes'

    def save(self, *args, **kwargs):
        if not self.numero_retour:
            self.numero_retour = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"RET{timezone.now().strftime('%Y%m')}"
        dernier = RetourVente.objects.filter(numero_retour__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_retour.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def __str__(self):
        return f"{self.numero_retour} - {self.vente.numero_vente}"


class LigneRetourVente(models.Model):
    retour = models.ForeignKey(RetourVente, on_delete=models.CASCADE, related_name='lignes')
    ligne_vente = models.ForeignKey(LigneVente, on_delete=models.PROTECT)
    
    quantite_retournee = models.IntegerField(validators=[MinValueValidator(1)])
    montant_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    montant_total = models.DecimalField(max_digits=10, decimal_places=2)
    
    remis_en_stock = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Ligne de retour'
        verbose_name_plural = 'Lignes de retour'

    def save(self, *args, **kwargs):
        self.montant_total = Decimal(str(self.quantite_retournee)) * self.montant_unitaire
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.retour.numero_retour} - {self.ligne_vente.produit.nom}"


class RecuVente(models.Model):
    vente = models.OneToOneField(Vente, on_delete=models.CASCADE, related_name='recu')
    numero_recu = models.CharField(max_length=100, unique=True)
    
    contenu_html = models.TextField()
    contenu_pdf = models.FileField(upload_to='recus/', null=True, blank=True)
    
    imprime = models.BooleanField(default=False)
    envoye_email = models.BooleanField(default=False)
    
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Reçu de vente'
        verbose_name_plural = 'Reçus de vente'

    def __str__(self):
        return f"Reçu {self.numero_recu}"