from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from ventes.models import Vente
from fournisseurs.models import FactureFournisseur
from decimal import Decimal

class JournalVentes(models.Model):
    date = models.DateField(unique=True)
    
    # Statistiques des ventes
    nombre_ventes = models.IntegerField(default=0)
    chiffre_affaires_ht = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_tva = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    chiffre_affaires_ttc = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Moyennes
    panier_moyen = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Remises
    montant_remises = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Paiements
    montant_cash = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_carte = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_mobile = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_cheque = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Retours
    nombre_retours = models.IntegerField(default=0)
    montant_retours = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    genere = models.BooleanField(default=False)
    date_generation = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date']
        verbose_name = 'Journal des ventes'
        verbose_name_plural = 'Journaux des ventes'

    def __str__(self):
        return f"Journal ventes {self.date}"


class JournalAchats(models.Model):
    date = models.DateField(unique=True)
    
    # Statistiques des achats
    nombre_factures = models.IntegerField(default=0)
    montant_total_ht = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_tva = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_total_ttc = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Paiements
    montant_paye = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_reste_a_payer = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    genere = models.BooleanField(default=False)
    date_generation = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date']
        verbose_name = 'Journal des achats'
        verbose_name_plural = 'Journaux des achats'

    def __str__(self):
        return f"Journal achats {self.date}"


class BilanJournalier(models.Model):
    date = models.DateField(unique=True)
    
    # Ventes
    ventes_montant = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    ventes_nombre = models.IntegerField(default=0)
    
    # Achats
    achats_montant = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    achats_nombre = models.IntegerField(default=0)
    
    # Charges
    charges_personnel = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    charges_fonctionnement = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    autres_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Résultats
    marge_brute = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    marge_nette = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    resultat_net = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Trésorerie
    tresorerie_debut = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tresorerie_fin = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    variation_tresorerie = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    genere = models.BooleanField(default=False)
    date_generation = models.DateTimeField(null=True, blank=True)
    genere_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-date']
        verbose_name = 'Bilan journalier'
        verbose_name_plural = 'Bilans journaliers'

    def __str__(self):
        return f"Bilan {self.date}"

    def calculer_resultats(self):
        """Calculer les marges et résultats"""
        self.marge_brute = self.ventes_montant - self.achats_montant
        self.total_charges = self.charges_personnel + self.charges_fonctionnement + self.autres_charges
        self.marge_nette = self.marge_brute - self.total_charges
        self.resultat_net = self.marge_nette
        self.variation_tresorerie = self.tresorerie_fin - self.tresorerie_debut


class BilanMensuel(models.Model):
    annee = models.IntegerField()
    mois = models.IntegerField()
    
    # Ventes
    total_ventes = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    nombre_ventes = models.IntegerField(default=0)
    nombre_clients = models.IntegerField(default=0)
    panier_moyen = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Achats
    total_achats = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    nombre_fournisseurs = models.IntegerField(default=0)
    
    # Charges
    total_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    charges_personnel = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    charges_fonctionnement = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Résultats
    marge_brute = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    marge_brute_pourcentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    marge_nette = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    marge_nette_pourcentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    resultat_net = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Stock
    valeur_stock_debut = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    valeur_stock_fin = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    rotation_stock = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    genere = models.BooleanField(default=False)
    date_generation = models.DateTimeField(null=True, blank=True)
    
    document_pdf = models.FileField(upload_to='bilans_mensuels/', null=True, blank=True)

    class Meta:
        ordering = ['-annee', '-mois']
        verbose_name = 'Bilan mensuel'
        verbose_name_plural = 'Bilans mensuels'
        unique_together = ['annee', 'mois']

    def __str__(self):
        return f"Bilan {self.mois:02d}/{self.annee}"

    def calculer_pourcentages(self):
        """Calculer les pourcentages de marge"""
        if self.total_ventes > 0:
            self.marge_brute_pourcentage = (self.marge_brute / self.total_ventes) * 100
            self.marge_nette_pourcentage = (self.marge_nette / self.total_ventes) * 100


class EcritureComptable(models.Model):
    TYPE_CHOICES = [
        ('vente', 'Vente'),
        ('achat', 'Achat'),
        ('charge', 'Charge'),
        ('produit', 'Produit'),
        ('banque', 'Banque'),
        ('caisse', 'Caisse'),
    ]

    numero_ecriture = models.CharField(max_length=100, unique=True, editable=False)
    date_ecriture = models.DateField()
    type_ecriture = models.CharField(max_length=20, choices=TYPE_CHOICES)
    
    libelle = models.CharField(max_length=300)
    reference = models.CharField(max_length=100, blank=True, help_text="Référence document source")
    
    montant_debit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    montant_credit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    compte_debit = models.CharField(max_length=20, blank=True)
    compte_credit = models.CharField(max_length=20, blank=True)
    
    vente = models.ForeignKey(Vente, on_delete=models.SET_NULL, null=True, blank=True, related_name='ecritures')
    facture_fournisseur = models.ForeignKey(FactureFournisseur, on_delete=models.SET_NULL, null=True, blank=True, related_name='ecritures')
    
    validee = models.BooleanField(default=False)
    
    saisie_par = models.ForeignKey(User, on_delete=models.PROTECT)
    date_saisie = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_ecriture', '-numero_ecriture']
        verbose_name = 'Écriture comptable'
        verbose_name_plural = 'Écritures comptables'

    def save(self, *args, **kwargs):
        if not self.numero_ecriture:
            self.numero_ecriture = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"ECR{timezone.now().strftime('%Y%m')}"
        dernier = EcritureComptable.objects.filter(numero_ecriture__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_ecriture.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:05d}"

    def __str__(self):
        return f"{self.numero_ecriture} - {self.libelle}"


class LivreCaisse(models.Model):
    date = models.DateField()
    
    montant_ouverture = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Entrées
    total_entrees = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    ventes_cash = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    autres_entrees = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Sorties
    total_sorties = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    achats = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    autres_sorties = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Solde
    montant_theorique = models.DecimalField(max_digits=12, decimal_places=2)
    montant_reel = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    ecart = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    cloture = models.BooleanField(default=False)
    date_cloture = models.DateTimeField(null=True, blank=True)
    cloture_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-date']
        verbose_name = 'Livre de caisse'
        verbose_name_plural = 'Livres de caisse'
        unique_together = ['date']

    def __str__(self):
        return f"Caisse {self.date}"

    def calculer_solde(self):
        """Calculer le solde théorique"""
        self.montant_theorique = self.montant_ouverture + self.total_entrees - self.total_sorties
        if self.montant_reel is not None:
            self.ecart = self.montant_reel - self.montant_theorique


class Charge(models.Model):
    CATEGORIE_CHOICES = [
        ('personnel', 'Personnel'),
        ('loyer', 'Loyer'),
        ('electricite', 'Électricité'),
        ('eau', 'Eau'),
        ('telephone', 'Téléphone'),
        ('internet', 'Internet'),
        ('assurance', 'Assurance'),
        ('marketing', 'Marketing'),
        ('maintenance', 'Maintenance'),
        ('fournitures', 'Fournitures'),
        ('transport', 'Transport'),
        ('taxe', 'Taxe'),
        ('autre', 'Autre'),
    ]

    numero_charge = models.CharField(max_length=100, unique=True, editable=False)
    date_charge = models.DateField()
    categorie = models.CharField(max_length=20, choices=CATEGORIE_CHOICES)
    
    libelle = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    
    montant = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    
    beneficiaire = models.CharField(max_length=200, blank=True)
    mode_paiement = models.CharField(max_length=50, blank=True)
    reference_paiement = models.CharField(max_length=100, blank=True)
    
    document = models.FileField(upload_to='charges/', null=True, blank=True)
    
    recurrente = models.BooleanField(default=False)
    periodicite = models.CharField(max_length=20, blank=True, help_text="mensuelle, trimestrielle, annuelle")
    
    payee = models.BooleanField(default=False)
    date_paiement = models.DateField(null=True, blank=True)
    
    saisie_par = models.ForeignKey(User, on_delete=models.PROTECT)
    date_saisie = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_charge']
        verbose_name = 'Charge'
        verbose_name_plural = 'Charges'

    def save(self, *args, **kwargs):
        if not self.numero_charge:
            self.numero_charge = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"CHG{timezone.now().strftime('%Y%m')}"
        dernier = Charge.objects.filter(numero_charge__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_charge.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def __str__(self):
        return f"{self.numero_charge} - {self.libelle}"