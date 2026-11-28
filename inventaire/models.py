from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from stocks.models import Entrepot, Stock, Rayon
from produits.models import Produit
from decimal import Decimal

class Inventaire(models.Model):
    STATUT_CHOICES = [
        ('planifie', 'Planifié'),
        ('en_cours', 'En cours'),
        ('termine', 'Terminé'),
        ('valide', 'Validé'),
        ('annule', 'Annulé'),
    ]

    TYPE_CHOICES = [
        ('complet', 'Inventaire complet'),
        ('partiel', 'Inventaire partiel'),
        ('tournant', 'Inventaire tournant'),
        ('surprise', 'Inventaire surprise'),
    ]

    numero_inventaire = models.CharField(max_length=100, unique=True, editable=False)
    type_inventaire = models.CharField(max_length=20, choices=TYPE_CHOICES, default='complet')
    
    entrepot = models.ForeignKey(Entrepot, on_delete=models.CASCADE, related_name='inventaires')
    rayon = models.ForeignKey(Rayon, on_delete=models.SET_NULL, null=True, blank=True, related_name='inventaires')
    
    date_prevue = models.DateField()
    date_debut = models.DateTimeField(null=True, blank=True)
    date_fin = models.DateTimeField(null=True, blank=True)
    
    responsable = models.ForeignKey(User, on_delete=models.PROTECT, related_name='inventaires_responsables')
    equipe = models.ManyToManyField(User, blank=True, related_name='inventaires_equipe')
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='planifie')
    
    nombre_lignes_total = models.IntegerField(default=0)
    nombre_lignes_comptees = models.IntegerField(default=0)
    nombre_ecarts = models.IntegerField(default=0)
    
    valeur_theorique = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    valeur_reelle = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    valeur_ecart = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    notes = models.TextField(blank=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Inventaire'
        verbose_name_plural = 'Inventaires'

    def save(self, *args, **kwargs):
        if not self.numero_inventaire:
            self.numero_inventaire = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"INV{timezone.now().strftime('%Y%m')}"
        dernier = Inventaire.objects.filter(numero_inventaire__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_inventaire.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def __str__(self):
        return f"{self.numero_inventaire} - {self.entrepot.nom}"

    def pourcentage_completion(self):
        if self.nombre_lignes_total > 0:
            return (self.nombre_lignes_comptees / self.nombre_lignes_total) * 100
        return 0

    def calculer_statistiques(self):
        """Calculer les statistiques de l'inventaire"""
        lignes = self.lignes.all()
        
        self.nombre_lignes_total = lignes.count()
        self.nombre_lignes_comptees = lignes.filter(quantite_comptee__isnull=False).count()
        self.nombre_ecarts = lignes.filter(ecart__ne=0).count()
        
        self.valeur_theorique = sum(
            ligne.quantite_theorique * ligne.stock.produit.prix_achat
            for ligne in lignes
        )
        self.valeur_reelle = sum(
            (ligne.quantite_comptee or 0) * ligne.stock.produit.prix_achat
            for ligne in lignes
        )
        self.valeur_ecart = self.valeur_reelle - self.valeur_theorique
        
        self.save()


class LigneInventaire(models.Model):
    STATUT_CHOICES = [
        ('a_compter', 'À compter'),
        ('compte', 'Compté'),
        ('verifie', 'Vérifié'),
        ('valide', 'Validé'),
    ]

    inventaire = models.ForeignKey(Inventaire, on_delete=models.CASCADE, related_name='lignes')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE)
    
    quantite_theorique = models.IntegerField(help_text="Quantité dans le système")
    quantite_comptee = models.IntegerField(null=True, blank=True, help_text="Quantité comptée physiquement")
    ecart = models.IntegerField(default=0)
    
    valeur_theorique = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valeur_comptee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valeur_ecart = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='a_compter')
    
    comptee_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='lignes_inventaire_comptees')
    verifiee_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='lignes_inventaire_verifiees')
    
    date_comptage = models.DateTimeField(null=True, blank=True)
    date_verification = models.DateTimeField(null=True, blank=True)
    
    notes = models.TextField(blank=True)
    photo = models.ImageField(upload_to='inventaires/photos/', null=True, blank=True)

    class Meta:
        ordering = ['stock__produit__nom']
        verbose_name = 'Ligne d\'inventaire'
        verbose_name_plural = 'Lignes d\'inventaire'
        unique_together = ['inventaire', 'stock']

    def __str__(self):
        return f"{self.inventaire.numero_inventaire} - {self.stock.produit.nom}"

    def save(self, *args, **kwargs):
        # Calculer l'écart
        if self.quantite_comptee is not None:
            self.ecart = self.quantite_comptee - self.quantite_theorique
            
            # Calculer les valeurs
            prix_achat = self.stock.produit.prix_achat
            self.valeur_theorique = Decimal(str(self.quantite_theorique)) * prix_achat
            self.valeur_comptee = Decimal(str(self.quantite_comptee)) * prix_achat
            self.valeur_ecart = self.valeur_comptee - self.valeur_theorique
        
        super().save(*args, **kwargs)

    def ecart_pourcentage(self):
        if self.quantite_theorique > 0:
            return (self.ecart / self.quantite_theorique) * 100
        return 0


class AjustementStock(models.Model):
    MOTIF_CHOICES = [
        ('inventaire', 'Inventaire'),
        ('casse', 'Casse'),
        ('vol', 'Vol'),
        ('peremption', 'Péremption'),
        ('erreur_saisie', 'Erreur de saisie'),
        ('retour_fournisseur', 'Retour fournisseur'),
        ('autre', 'Autre'),
    ]

    numero_ajustement = models.CharField(max_length=100, unique=True, editable=False)
    
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='ajustements')
    ligne_inventaire = models.ForeignKey(LigneInventaire, on_delete=models.SET_NULL, null=True, blank=True, related_name='ajustements')
    
    quantite_avant = models.IntegerField()
    quantite_ajustement = models.IntegerField(help_text="Positif = augmentation, Négatif = diminution")
    quantite_apres = models.IntegerField()
    
    motif = models.CharField(max_length=30, choices=MOTIF_CHOICES)
    description = models.TextField()
    
    valeur_ajustement = models.DecimalField(max_digits=10, decimal_places=2)
    
    effectue_par = models.ForeignKey(User, on_delete=models.PROTECT)
    approuve_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ajustements_approuves')
    
    date_ajustement = models.DateTimeField(auto_now_add=True)
    date_approbation = models.DateTimeField(null=True, blank=True)
    
    document_justificatif = models.FileField(upload_to='ajustements/', null=True, blank=True)

    class Meta:
        ordering = ['-date_ajustement']
        verbose_name = 'Ajustement de stock'
        verbose_name_plural = 'Ajustements de stock'

    def save(self, *args, **kwargs):
        if not self.numero_ajustement:
            self.numero_ajustement = self.generer_numero()
        
        # Calculer la valeur de l'ajustement
        self.valeur_ajustement = abs(Decimal(str(self.quantite_ajustement))) * self.stock.produit.prix_achat
        
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"ADJ{timezone.now().strftime('%Y%m')}"
        dernier = AjustementStock.objects.filter(numero_ajustement__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_ajustement.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def __str__(self):
        return f"{self.numero_ajustement} - {self.stock.produit.nom} ({self.quantite_ajustement:+d})"


class ControleQualite(models.Model):
    RESULTAT_CHOICES = [
        ('conforme', 'Conforme'),
        ('non_conforme', 'Non conforme'),
        ('reserve', 'Avec réserve'),
    ]

    inventaire = models.ForeignKey(Inventaire, on_delete=models.CASCADE, related_name='controles_qualite')
    ligne_inventaire = models.ForeignKey(LigneInventaire, on_delete=models.CASCADE, related_name='controles_qualite')
    
    controleur = models.ForeignKey(User, on_delete=models.PROTECT)
    
    resultat = models.CharField(max_length=20, choices=RESULTAT_CHOICES)
    
    etat_emballage = models.CharField(max_length=200, blank=True)
    etat_produit = models.CharField(max_length=200, blank=True)
    date_peremption_verifiee = models.BooleanField(default=False)
    
    observations = models.TextField()
    photo = models.ImageField(upload_to='controles_qualite/', null=True, blank=True)
    
    date_controle = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_controle']
        verbose_name = 'Contrôle qualité'
        verbose_name_plural = 'Contrôles qualité'

    def __str__(self):
        return f"Contrôle {self.ligne_inventaire.stock.produit.nom} - {self.get_resultat_display()}"


class RapportInventaire(models.Model):
    inventaire = models.OneToOneField(Inventaire, on_delete=models.CASCADE, related_name='rapport')
    
    resume_executif = models.TextField()
    
    # Statistiques globales
    taux_precision = models.DecimalField(max_digits=5, decimal_places=2, help_text="Pourcentage de lignes sans écart")
    nombre_produits_manquants = models.IntegerField(default=0)
    nombre_produits_excedents = models.IntegerField(default=0)
    
    # Top écarts
    top_ecarts_valeur = models.TextField(blank=True, help_text="JSON des top écarts par valeur")
    top_ecarts_quantite = models.TextField(blank=True, help_text="JSON des top écarts par quantité")
    
    # Recommandations
    recommandations = models.TextField()
    actions_correctives = models.TextField(blank=True)
    
    # Documents
    document_pdf = models.FileField(upload_to='rapports_inventaire/', null=True, blank=True)
    
    genere_par = models.ForeignKey(User, on_delete=models.PROTECT)
    date_generation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Rapport d\'inventaire'
        verbose_name_plural = 'Rapports d\'inventaire'

    def __str__(self):
        return f"Rapport {self.inventaire.numero_inventaire}"