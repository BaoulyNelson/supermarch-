from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from produits.models import Produit, VarianteProduit
from decimal import Decimal

class Entrepot(models.Model):
    nom = models.CharField(max_length=200, unique=True)
    code = models.CharField(max_length=50, unique=True)
    adresse = models.TextField()
    ville = models.CharField(max_length=100)
    telephone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    responsable = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='entrepots_geres')
    capacite_max = models.IntegerField(help_text="Capacité maximale en m³")
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nom']
        verbose_name = 'Entrepôt'
        verbose_name_plural = 'Entrepôts'

    def __str__(self):
        return f"{self.code} - {self.nom}"


class Rayon(models.Model):
    nom = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    entrepot = models.ForeignKey(Entrepot, on_delete=models.CASCADE, related_name='rayons')
    description = models.TextField(blank=True)
    capacite = models.IntegerField(help_text="Capacité en unités")
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ['entrepot', 'nom']
        verbose_name = 'Rayon'
        verbose_name_plural = 'Rayons'
        unique_together = ['entrepot', 'code']

    def __str__(self):
        return f"{self.entrepot.code} - {self.code} - {self.nom}"


class Stock(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='stocks')
    variante = models.ForeignKey(VarianteProduit, on_delete=models.CASCADE, null=True, blank=True, related_name='stocks')
    entrepot = models.ForeignKey(Entrepot, on_delete=models.CASCADE, related_name='stocks')
    rayon = models.ForeignKey(Rayon, on_delete=models.SET_NULL, null=True, blank=True, related_name='stocks')
    
    quantite_disponible = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    quantite_reservee = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    quantite_minimale = models.IntegerField(default=10, help_text="Seuil d'alerte")
    quantite_maximale = models.IntegerField(default=1000, help_text="Quantité maximale recommandée")
    
    emplacement = models.CharField(max_length=100, blank=True, help_text="Ex: Allée 3, Étagère B")
    
    date_derniere_entree = models.DateTimeField(null=True, blank=True)
    date_derniere_sortie = models.DateTimeField(null=True, blank=True)
    date_dernier_inventaire = models.DateTimeField(null=True, blank=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['entrepot', 'produit']
        verbose_name = 'Stock'
        verbose_name_plural = 'Stocks'
        unique_together = ['produit', 'variante', 'entrepot', 'rayon']
        indexes = [
            models.Index(fields=['produit', 'entrepot']),
        ]

    def __str__(self):
        if self.variante:
            return f"{self.produit.nom} ({self.variante.valeur}) - {self.entrepot.code}: {self.quantite_disponible}"
        return f"{self.produit.nom} - {self.entrepot.code}: {self.quantite_disponible}"

    def quantite_reelle(self):
        return self.quantite_disponible - self.quantite_reservee

    def en_alerte(self):
        return self.quantite_disponible <= self.quantite_minimale

    def en_rupture(self):
        return self.quantite_disponible == 0

    def valeur_stock(self):
        return Decimal(str(self.quantite_disponible)) * self.produit.prix_achat


class MouvementStock(models.Model):
    TYPE_MOUVEMENT_CHOICES = [
        ('entree', 'Entrée'),
        ('sortie', 'Sortie'),
        ('ajustement', 'Ajustement'),
        ('transfert', 'Transfert'),
        ('retour', 'Retour'),
        ('perte', 'Perte'),
        ('vol', 'Vol'),
        ('peremption', 'Péremption'),
    ]

    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='mouvements')
    type_mouvement = models.CharField(max_length=20, choices=TYPE_MOUVEMENT_CHOICES)
    quantite = models.IntegerField(validators=[MinValueValidator(1)])
    quantite_avant = models.IntegerField()
    quantite_apres = models.IntegerField()
    
    motif = models.TextField()
    reference_document = models.CharField(max_length=100, blank=True, help_text="N° bon de livraison, facture, etc.")
    
    cout_unitaire = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    valeur_totale = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='mouvements_stock')
    date_mouvement = models.DateTimeField(auto_now_add=True)
    
    stock_destination = models.ForeignKey(Stock, on_delete=models.SET_NULL, null=True, blank=True, related_name='mouvements_transfert')

    class Meta:
        ordering = ['-date_mouvement']
        verbose_name = 'Mouvement de stock'
        verbose_name_plural = 'Mouvements de stock'
        indexes = [
            models.Index(fields=['-date_mouvement']),
            models.Index(fields=['type_mouvement']),
        ]

    def __str__(self):
        return f"{self.get_type_mouvement_display()} - {self.stock.produit.nom} - {self.quantite}"

    def save(self, *args, **kwargs):
        if self.cout_unitaire and self.quantite:
            self.valeur_totale = Decimal(str(self.cout_unitaire)) * Decimal(str(self.quantite))
        super().save(*args, **kwargs)


class AlerteStock(models.Model):
    NIVEAU_ALERTE_CHOICES = [
        ('faible', 'Faible'),
        ('moyen', 'Moyen'),
        ('critique', 'Critique'),
    ]

    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='alertes')
    niveau = models.CharField(max_length=20, choices=NIVEAU_ALERTE_CHOICES)
    message = models.TextField()
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_resolution = models.DateTimeField(null=True, blank=True)
    resolu_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Alerte de stock'
        verbose_name_plural = 'Alertes de stock'

    def __str__(self):
        return f"{self.get_niveau_display()} - {self.stock.produit.nom}"


class StockPeremption(models.Model):
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='peremptions')
    lot_numero = models.CharField(max_length=100)
    date_fabrication = models.DateField()
    date_expiration = models.DateField()
    quantite = models.IntegerField(validators=[MinValueValidator(1)])
    quantite_restante = models.IntegerField(validators=[MinValueValidator(0)])
    alerte_envoyee = models.BooleanField(default=False)
    traite = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date_expiration']
        verbose_name = 'Stock périssable'
        verbose_name_plural = 'Stocks périssables'

    def __str__(self):
        return f"{self.stock.produit.nom} - Lot {self.lot_numero} - Exp: {self.date_expiration}"

    def est_expire(self):
        from django.utils import timezone
        return timezone.now().date() > self.date_expiration

    def jours_avant_expiration(self):
        from django.utils import timezone
        delta = self.date_expiration - timezone.now().date()
        return delta.days