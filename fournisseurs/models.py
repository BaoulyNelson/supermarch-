from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from produits.models import Produit
from decimal import Decimal

class Fournisseur(models.Model):
    TYPE_FOURNISSEUR_CHOICES = [
        ('local', 'Local'),
        ('national', 'National'),
        ('international', 'International'),
    ]

    STATUT_CHOICES = [
        ('actif', 'Actif'),
        ('inactif', 'Inactif'),
        ('bloque', 'Bloqué'),
    ]

    # Informations de base
    code_fournisseur = models.CharField(max_length=50, unique=True, editable=False)
    nom_entreprise = models.CharField(max_length=200)
    nom_commercial = models.CharField(max_length=200, blank=True)
    type_fournisseur = models.CharField(max_length=20, choices=TYPE_FOURNISSEUR_CHOICES, default='local')
    
    # Informations légales
    numero_siret = models.CharField(max_length=50, blank=True)
    numero_tva = models.CharField(max_length=50, blank=True)
    registre_commerce = models.CharField(max_length=100, blank=True)
    
    # Contact principal
    email = models.EmailField()
    telephone = models.CharField(max_length=20)
    fax = models.CharField(max_length=20, blank=True)
    site_web = models.URLField(blank=True)
    
    # Adresse
    adresse = models.TextField()
    ville = models.CharField(max_length=100)
    code_postal = models.CharField(max_length=20, blank=True)
    pays = models.CharField(max_length=100)
    
    # Conditions commerciales
    delai_livraison_moyen = models.IntegerField(help_text="Délai en jours", default=7)
    delai_paiement = models.IntegerField(help_text="Délai de paiement en jours", default=30)
    montant_minimum_commande = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    remise_accordee = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Remise en %")
    
    # Informations bancaires
    nom_banque = models.CharField(max_length=200, blank=True)
    iban = models.CharField(max_length=50, blank=True)
    swift = models.CharField(max_length=20, blank=True)
    
    # Évaluation
    note_qualite = models.DecimalField(max_digits=3, decimal_places=2, default=5.00, validators=[MinValueValidator(0)])
    note_ponctualite = models.DecimalField(max_digits=3, decimal_places=2, default=5.00, validators=[MinValueValidator(0)])
    note_prix = models.DecimalField(max_digits=3, decimal_places=2, default=5.00, validators=[MinValueValidator(0)])
    
    # Statistiques
    total_commandes = models.IntegerField(default=0)
    total_achats = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    date_premiere_commande = models.DateField(null=True, blank=True)
    date_derniere_commande = models.DateField(null=True, blank=True)
    
    # Statut
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='actif')
    notes = models.TextField(blank=True)
    
    # Métadonnées
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['nom_entreprise']
        verbose_name = 'Fournisseur'
        verbose_name_plural = 'Fournisseurs'

    def save(self, *args, **kwargs):
        if not self.code_fournisseur:
            self.code_fournisseur = self.generer_code()
        super().save(*args, **kwargs)

    def generer_code(self):
        prefix = 'FOUR'
        dernier = Fournisseur.objects.order_by('-id').first()
        if dernier:
            numero = int(dernier.code_fournisseur.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:05d}"

    def __str__(self):
        return f"{self.code_fournisseur} - {self.nom_entreprise}"

    def note_moyenne(self):
        return (self.note_qualite + self.note_ponctualite + self.note_prix) / 3


class ContactFournisseur(models.Model):
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.CASCADE, related_name='contacts')
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    fonction = models.CharField(max_length=100)
    email = models.EmailField()
    telephone = models.CharField(max_length=20)
    telephone_mobile = models.CharField(max_length=20, blank=True)
    principal = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-principal', 'nom']
        verbose_name = 'Contact fournisseur'
        verbose_name_plural = 'Contacts fournisseurs'

    def __str__(self):
        return f"{self.prenom} {self.nom} - {self.fournisseur.nom_entreprise}"


class ContratFournisseur(models.Model):
    STATUT_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('actif', 'Actif'),
        ('expire', 'Expiré'),
        ('resilie', 'Résilié'),
    ]

    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.CASCADE, related_name='contrats')
    numero_contrat = models.CharField(max_length=100, unique=True)
    titre = models.CharField(max_length=200)
    description = models.TextField()
    
    date_debut = models.DateField()
    date_fin = models.DateField()
    duree_mois = models.IntegerField(help_text="Durée en mois")
    
    montant_engage = models.DecimalField(max_digits=12, decimal_places=2)
    conditions_paiement = models.TextField()
    conditions_livraison = models.TextField()
    
    document = models.FileField(upload_to='contrats/', null=True, blank=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='brouillon')
    renouvellement_automatique = models.BooleanField(default=False)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-date_debut']
        verbose_name = 'Contrat fournisseur'
        verbose_name_plural = 'Contrats fournisseurs'

    def __str__(self):
        return f"{self.numero_contrat} - {self.fournisseur.nom_entreprise}"


class CommandeAchat(models.Model):
    STATUT_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('envoyee', 'Envoyée'),
        ('confirmee', 'Confirmée'),
        ('en_cours', 'En cours'),
        ('livree_partielle', 'Livrée partiellement'),
        ('livree', 'Livrée'),
        ('annulee', 'Annulée'),
    ]

    numero_commande = models.CharField(max_length=100, unique=True, editable=False)
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.PROTECT, related_name='commandes')
    
    date_commande = models.DateField(auto_now_add=True)
    date_livraison_prevue = models.DateField()
    date_livraison_reelle = models.DateField(null=True, blank=True)
    
    montant_ht = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_tva = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_ttc = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    frais_port = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    remise = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Remise en %")
    montant_remise = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='brouillon')
    
    notes = models.TextField(blank=True)
    conditions_paiement = models.TextField(blank=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='commandes_achat_creees')
    validee_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='commandes_achat_validees')

    class Meta:
        ordering = ['-date_commande']
        verbose_name = 'Commande d\'achat'
        verbose_name_plural = 'Commandes d\'achat'

    def save(self, *args, **kwargs):
        if not self.numero_commande:
            self.numero_commande = self.generer_numero()
        self.calculer_montants()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"CA{timezone.now().strftime('%Y%m')}"
        dernier = CommandeAchat.objects.filter(numero_commande__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_commande.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def calculer_montants(self):
        lignes = self.lignes.all()
        self.montant_ht = sum(ligne.montant_total for ligne in lignes)
        self.montant_remise = self.montant_ht * (self.remise / 100)
        montant_apres_remise = self.montant_ht - self.montant_remise
        self.montant_tva = sum(ligne.montant_tva for ligne in lignes)
        self.montant_ttc = montant_apres_remise + self.montant_tva + self.frais_port

    def __str__(self):
        return f"{self.numero_commande} - {self.fournisseur.nom_entreprise}"


class LigneCommandeAchat(models.Model):
    commande = models.ForeignKey(CommandeAchat, on_delete=models.CASCADE, related_name='lignes')
    produit = models.ForeignKey(Produit, on_delete=models.PROTECT)
    
    quantite_commandee = models.IntegerField(validators=[MinValueValidator(1)])
    quantite_recue = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    taux_tva = models.DecimalField(max_digits=5, decimal_places=2, default=10.00)
    
    montant_ht = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_tva = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'Ligne de commande d\'achat'
        verbose_name_plural = 'Lignes de commande d\'achat'

    def save(self, *args, **kwargs):
        self.montant_ht = Decimal(str(self.quantite_commandee)) * self.prix_unitaire
        self.montant_tva = self.montant_ht * (self.taux_tva / 100)
        self.montant_total = self.montant_ht + self.montant_tva
        super().save(*args, **kwargs)
        self.commande.calculer_montants()
        self.commande.save()

    def __str__(self):
        return f"{self.commande.numero_commande} - {self.produit.nom}"


class ReceptionMarchandise(models.Model):
    STATUT_CHOICES = [
        ('en_cours', 'En cours'),
        ('terminee', 'Terminée'),
        ('litige', 'Litige'),
    ]

    commande_achat = models.ForeignKey(CommandeAchat, on_delete=models.CASCADE, related_name='receptions')
    numero_reception = models.CharField(max_length=100, unique=True, editable=False)
    numero_bl_fournisseur = models.CharField(max_length=100, blank=True, help_text="N° bon de livraison fournisseur")
    
    date_reception = models.DateTimeField(auto_now_add=True)
    receptionnee_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_cours')
    
    observations = models.TextField(blank=True)
    problemes = models.TextField(blank=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_reception']
        verbose_name = 'Réception de marchandise'
        verbose_name_plural = 'Réceptions de marchandises'

    def save(self, *args, **kwargs):
        if not self.numero_reception:
            self.numero_reception = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"REC{timezone.now().strftime('%Y%m')}"
        dernier = ReceptionMarchandise.objects.filter(numero_reception__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_reception.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def __str__(self):
        return f"{self.numero_reception} - {self.commande_achat.numero_commande}"


class FactureFournisseur(models.Model):
    STATUT_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('emise', 'Émise'),
        ('partielle', 'Payée partiellement'),
        ('payee', 'Payée'),
        ('annulee', 'Annulée'),
    ]

    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.PROTECT, related_name='factures')
    commande_achat = models.ForeignKey(CommandeAchat, on_delete=models.SET_NULL, null=True, blank=True, related_name='factures')
    
    numero_facture = models.CharField(max_length=100, unique=True)
    numero_facture_fournisseur = models.CharField(max_length=100, help_text="N° de facture du fournisseur")
    
    date_facture = models.DateField()
    date_echeance = models.DateField()
    
    montant_ht = models.DecimalField(max_digits=12, decimal_places=2)
    montant_tva = models.DecimalField(max_digits=12, decimal_places=2)
    montant_ttc = models.DecimalField(max_digits=12, decimal_places=2)
    
    montant_paye = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_restant = models.DecimalField(max_digits=12, decimal_places=2)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='brouillon')
    
    document = models.FileField(upload_to='factures_fournisseurs/', null=True, blank=True)
    notes = models.TextField(blank=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-date_facture']
        verbose_name = 'Facture fournisseur'
        verbose_name_plural = 'Factures fournisseurs'

    def __str__(self):
        return f"{self.numero_facture} - {self.fournisseur.nom_entreprise}"