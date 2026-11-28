from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from ventes.models import Vente
from decimal import Decimal

class ModePaiement(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    icone = models.ImageField(upload_to='paiements/', null=True, blank=True)
    actif = models.BooleanField(default=True)
    ordre = models.IntegerField(default=0)
    
    # Paramètres
    delai_traitement_jours = models.IntegerField(default=0)
    frais_pourcentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    frais_fixes = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['ordre', 'nom']
        verbose_name = 'Mode de paiement'
        verbose_name_plural = 'Modes de paiement'

    def __str__(self):
        return self.nom


class Paiement(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('valide', 'Validé'),
        ('refuse', 'Refusé'),
        ('annule', 'Annulé'),
        ('rembourse', 'Remboursé'),
    ]

    numero_paiement = models.CharField(max_length=100, unique=True, editable=False)
    vente = models.ForeignKey(Vente, on_delete=models.CASCADE, related_name='paiements')
    mode_paiement = models.ForeignKey(ModePaiement, on_delete=models.PROTECT)
    
    montant = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    montant_recu = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    monnaie_rendue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Informations spécifiques selon le mode
    reference_transaction = models.CharField(max_length=200, blank=True)
    numero_cheque = models.CharField(max_length=100, blank=True)
    numero_carte = models.CharField(max_length=20, blank=True, help_text="4 derniers chiffres")
    numero_autorisation = models.CharField(max_length=100, blank=True)
    operateur_mobile = models.CharField(max_length=100, blank=True)
    numero_telephone = models.CharField(max_length=20, blank=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    
    date_paiement = models.DateTimeField(auto_now_add=True)
    date_validation = models.DateTimeField(null=True, blank=True)
    
    notes = models.TextField(blank=True)
    
    traite_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-date_paiement']
        verbose_name = 'Paiement'
        verbose_name_plural = 'Paiements'

    def save(self, *args, **kwargs):
        if not self.numero_paiement:
            self.numero_paiement = self.generer_numero()
        if self.montant_recu > self.montant:
            self.monnaie_rendue = self.montant_recu - self.montant
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"PAY{timezone.now().strftime('%Y%m%d')}"
        dernier = Paiement.objects.filter(numero_paiement__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_paiement.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:05d}"

    def __str__(self):
        return f"{self.numero_paiement} - {self.montant}HTG - {self.mode_paiement.nom}"


class TransactionBancaire(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('reussie', 'Réussie'),
        ('echouee', 'Échouée'),
        ('annulee', 'Annulée'),
    ]

    paiement = models.ForeignKey(Paiement, on_delete=models.CASCADE, related_name='transactions_bancaires')
    
    numero_transaction = models.CharField(max_length=200, unique=True)
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    
    type_carte = models.CharField(max_length=50, blank=True, help_text="Visa, Mastercard, etc.")
    numero_carte_masque = models.CharField(max_length=20, blank=True)
    nom_porteur = models.CharField(max_length=200, blank=True)
    
    code_autorisation = models.CharField(max_length=100, blank=True)
    code_reponse = models.CharField(max_length=100, blank=True)
    message_reponse = models.TextField(blank=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES)
    
    date_transaction = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_transaction']
        verbose_name = 'Transaction bancaire'
        verbose_name_plural = 'Transactions bancaires'

    def __str__(self):
        return f"{self.numero_transaction} - {self.montant}HTG"


class Remboursement(models.Model):
    STATUT_CHOICES = [
        ('demande', 'Demandé'),
        ('en_cours', 'En cours'),
        ('effectue', 'Effectué'),
        ('refuse', 'Refusé'),
    ]

    numero_remboursement = models.CharField(max_length=100, unique=True, editable=False)
    paiement = models.ForeignKey(Paiement, on_delete=models.CASCADE, related_name='remboursements')
    
    montant_demande = models.DecimalField(max_digits=10, decimal_places=2)
    montant_rembourse = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    motif = models.TextField()
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='demande')
    
    demande_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='remboursements_demandes')
    traite_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='remboursements_traites')
    
    date_demande = models.DateTimeField(auto_now_add=True)
    date_traitement = models.DateTimeField(null=True, blank=True)
    
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-date_demande']
        verbose_name = 'Remboursement'
        verbose_name_plural = 'Remboursements'

    def save(self, *args, **kwargs):
        if not self.numero_remboursement:
            self.numero_remboursement = self.generer_numero()
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"REM{timezone.now().strftime('%Y%m')}"
        dernier = Remboursement.objects.filter(numero_remboursement__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_remboursement.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def __str__(self):
        return f"{self.numero_remboursement} - {self.montant_demande}HTG"


class CompteBancaireEntreprise(models.Model):
    nom_compte = models.CharField(max_length=200)
    numero_compte = models.CharField(max_length=100, unique=True)
    nom_banque = models.CharField(max_length=200)
    iban = models.CharField(max_length=50, blank=True)
    swift = models.CharField(max_length=20, blank=True)
    
    solde_initial = models.DecimalField(max_digits=12, decimal_places=2)
    solde_actuel = models.DecimalField(max_digits=12, decimal_places=2)
    
    devise = models.CharField(max_length=10, default='HTG')
    
    principal = models.BooleanField(default=False)
    actif = models.BooleanField(default=True)
    
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-principal', 'nom_compte']
        verbose_name = 'Compte bancaire'
        verbose_name_plural = 'Comptes bancaires'

    def __str__(self):
        return f"{self.nom_banque} - {self.numero_compte}"


class FactureDifferee(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('partielle', 'Payée partiellement'),
        ('payee', 'Payée'),
        ('en_retard', 'En retard'),
        ('annulee', 'Annulée'),
    ]

    vente = models.OneToOneField(Vente, on_delete=models.CASCADE, related_name='facture_differee')
    numero_facture = models.CharField(max_length=100, unique=True, editable=False)
    
    montant_total = models.DecimalField(max_digits=10, decimal_places=2)
    montant_paye = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    montant_restant = models.DecimalField(max_digits=10, decimal_places=2)
    
    date_emission = models.DateField(auto_now_add=True)
    date_echeance = models.DateField()
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['date_echeance']
        verbose_name = 'Facture différée'
        verbose_name_plural = 'Factures différées'

    def save(self, *args, **kwargs):
        if not self.numero_facture:
            self.numero_facture = self.generer_numero()
        self.montant_restant = self.montant_total - self.montant_paye
        super().save(*args, **kwargs)

    def generer_numero(self):
        from django.utils import timezone
        prefix = f"FD{timezone.now().strftime('%Y%m')}"
        dernier = FactureDifferee.objects.filter(numero_facture__startswith=prefix).order_by('-id').first()
        if dernier:
            numero = int(dernier.numero_facture.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:04d}"

    def __str__(self):
        return f"{self.numero_facture} - {self.vente.client.nom_complet()}"