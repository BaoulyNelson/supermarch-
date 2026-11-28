from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils.text import slugify
import barcode
from barcode.writer import ImageWriter
from io import BytesIO
from django.core.files import File

class Categorie(models.Model):
    nom = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='sous_categories')
    image = models.ImageField(upload_to='categories/', null=True, blank=True)
    ordre = models.IntegerField(default=0)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['ordre', 'nom']
        verbose_name = 'Catégorie'
        verbose_name_plural = 'Catégories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nom)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nom

    def obtenir_chemin_complet(self):
        if self.parent:
            return f"{self.parent.obtenir_chemin_complet()} > {self.nom}"
        return self.nom


class Marque(models.Model):
    nom = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='marques/', null=True, blank=True)
    site_web = models.URLField(blank=True)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nom']
        verbose_name = 'Marque'
        verbose_name_plural = 'Marques'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nom)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nom


class Produit(models.Model):
    UNITE_MESURE_CHOICES = [
        ('piece', 'Pièce'),
        ('kg', 'Kilogramme'),
        ('g', 'Gramme'),
        ('l', 'Litre'),
        ('ml', 'Millilitre'),
        ('pack', 'Pack'),
    ]

    reference = models.CharField(max_length=50, unique=True)
    nom = models.CharField(max_length=300)
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    description_courte = models.CharField(max_length=500, blank=True)
    description_longue = models.TextField(blank=True)
    
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, null=True, related_name='produits')
    marque = models.ForeignKey(Marque, on_delete=models.SET_NULL, null=True, blank=True, related_name='produits')
    
    code_barre = models.CharField(max_length=50, unique=True, blank=True, null=True)
    sku = models.CharField(max_length=100, unique=True)
    
    prix_achat = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    prix_vente = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    tva = models.DecimalField(max_digits=5, decimal_places=2, default=10.00, validators=[MinValueValidator(0)])
    
    unite_mesure = models.CharField(max_length=20, choices=UNITE_MESURE_CHOICES, default='piece')
    poids = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True, help_text="Poids en kg")
    
    image_principale = models.ImageField(upload_to='produits/', null=True, blank=True)
    
    date_expiration = models.DateField(null=True, blank=True, help_text="Pour les produits frais")
    jours_avant_expiration = models.IntegerField(null=True, blank=True, help_text="Alerte X jours avant expiration")
    
    actif = models.BooleanField(default=True)
    en_promotion = models.BooleanField(default=False)
    nouveaute = models.BooleanField(default=False)
    produit_vedette = models.BooleanField(default=False)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='produits_crees')

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Produit'
        verbose_name_plural = 'Produits'
        indexes = [
            models.Index(fields=['reference']),
            models.Index(fields=['code_barre']),
            models.Index(fields=['sku']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nom)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference} - {self.nom}"


    
    def calculer_prix_ttc(self):
        prix = self.prix_vente if self.prix_vente is not None else 0
        tva_val = self.tva if self.tva is not None else 0
        return prix * (1 + tva_val / 100)



    
    
    def calculer_marge(self):
        prix_achat = self.prix_achat if self.prix_achat is not None else 0
        prix_vente = self.prix_vente if self.prix_vente is not None else 0
        
        if prix_achat > 0:
            return ((prix_vente - prix_achat) / prix_achat) * 100
        return 0


    def generer_code_barre(self):
        if not self.code_barre:
            EAN = barcode.get_barcode_class('ean13')
            ean = EAN(f'{self.id:012d}', writer=ImageWriter())
            buffer = BytesIO()
            ean.write(buffer)
            self.code_barre = f'{self.id:012d}'
            self.save()


class ImageProduit(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='produits/galerie/')
    alt_text = models.CharField(max_length=200, blank=True)
    ordre = models.IntegerField(default=0)
    date_ajout = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['ordre', 'date_ajout']
        verbose_name = 'Image de produit'
        verbose_name_plural = 'Images de produits'

    def __str__(self):
        return f"Image {self.ordre} - {self.produit.nom}"


class VarianteProduit(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='variantes')
    nom = models.CharField(max_length=200, help_text="Ex: Taille M, Couleur Rouge")
    valeur = models.CharField(max_length=200, help_text="Ex: M, Rouge, 500g")
    sku = models.CharField(max_length=100, unique=True)
    code_barre = models.CharField(max_length=50, unique=True, blank=True, null=True)
    prix_supplement = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stock = models.IntegerField(default=0)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Variante de produit'
        verbose_name_plural = 'Variantes de produits'
        unique_together = ['produit', 'nom', 'valeur']

    def __str__(self):
        return f"{self.produit.nom} - {self.nom}: {self.valeur}"


class HistoriqueModificationProduit(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='historique')
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    champ_modifie = models.CharField(max_length=100)
    ancienne_valeur = models.TextField()
    nouvelle_valeur = models.TextField()
    date_modification = models.DateTimeField(auto_now_add=True)
    adresse_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-date_modification']
        verbose_name = 'Historique de modification'
        verbose_name_plural = 'Historiques de modifications'

    def __str__(self):
        return f"{self.produit.nom} - {self.champ_modifie} - {self.date_modification}"