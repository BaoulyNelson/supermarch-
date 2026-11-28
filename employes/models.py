from django.db import models
from django.contrib.auth.models import User, Group, Permission
from django.core.validators import MinValueValidator
from decimal import Decimal

class Poste(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    niveau = models.IntegerField(default=1, help_text="Niveau hiérarchique")
    salaire_minimum = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    salaire_maximum = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    permissions = models.ManyToManyField(Permission, blank=True)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['niveau', 'nom']
        verbose_name = 'Poste'
        verbose_name_plural = 'Postes'

    def __str__(self):
        return f"{self.code} - {self.nom}"


class Departement(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    responsable = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='departements_geres')
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nom']
        verbose_name = 'Département'
        verbose_name_plural = 'Départements'

    def __str__(self):
        return self.nom


class Employe(models.Model):
    STATUT_CHOICES = [
        ('actif', 'Actif'),
        ('conge', 'En congé'),
        ('suspendu', 'Suspendu'),
        ('demissionne', 'Démissionné'),
        ('licencie', 'Licencié'),
    ]

    TYPE_CONTRAT_CHOICES = [
        ('cdi', 'CDI'),
        ('cdd', 'CDD'),
        ('stage', 'Stage'),
        ('interim', 'Intérim'),
        ('apprentissage', 'Apprentissage'),
    ]

    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employe')
    matricule = models.CharField(max_length=50, unique=True, editable=False)
    
    # Informations personnelles
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    date_naissance = models.DateField()
    lieu_naissance = models.CharField(max_length=200)
    nationalite = models.CharField(max_length=100)
    numero_securite_sociale = models.CharField(max_length=50, blank=True)
    
    # Contact
    telephone = models.CharField(max_length=20)
    telephone_urgence = models.CharField(max_length=20)
    email_personnel = models.EmailField()
    adresse = models.TextField()
    ville = models.CharField(max_length=100)
    code_postal = models.CharField(max_length=20, blank=True)
    
    # Emploi
    poste = models.ForeignKey(Poste, on_delete=models.PROTECT, related_name='employes')
    departement = models.ForeignKey(Departement, on_delete=models.PROTECT, related_name='employes')
    type_contrat = models.CharField(max_length=20, choices=TYPE_CONTRAT_CHOICES)
    date_embauche = models.DateField()
    date_fin_contrat = models.DateField(null=True, blank=True)
    date_fin_periode_essai = models.DateField(null=True, blank=True)
    
    # Rémunération
    salaire_base = models.DecimalField(max_digits=10, decimal_places=2)
    primes = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    avantages = models.TextField(blank=True)
    
    # Horaires
    heures_semaine = models.DecimalField(max_digits=5, decimal_places=2, default=40)
    jours_conges_annuels = models.IntegerField(default=30)
    jours_conges_restants = models.IntegerField(default=30)
    
    # Documents
    photo = models.ImageField(upload_to='employes/photos/', null=True, blank=True)
    cv = models.FileField(upload_to='employes/cv/', null=True, blank=True)
    contrat = models.FileField(upload_to='employes/contrats/', null=True, blank=True)
    
    # Statut
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='actif')
    
    # Notes
    notes = models.TextField(blank=True)
    
    # Métadonnées
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='employes_crees')

    class Meta:
        ordering = ['nom', 'prenom']
        verbose_name = 'Employé'
        verbose_name_plural = 'Employés'

    def save(self, *args, **kwargs):
        if not self.matricule:
            self.matricule = self.generer_matricule()
        super().save(*args, **kwargs)

    def generer_matricule(self):
        prefix = 'EMP'
        dernier = Employe.objects.order_by('-id').first()
        if dernier:
            numero = int(dernier.matricule.replace(prefix, '')) + 1
        else:
            numero = 1
        return f"{prefix}{numero:05d}"

    def __str__(self):
        return f"{self.matricule} - {self.prenom} {self.nom}"

    def nom_complet(self):
        return f"{self.prenom} {self.nom}"


class Planning(models.Model):
    employe = models.ForeignKey(Employe, on_delete=models.CASCADE, related_name='plannings')
    date = models.DateField()
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    pause_minutes = models.IntegerField(default=60)
    notes = models.TextField(blank=True)
    valide = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'heure_debut']
        verbose_name = 'Planning'
        verbose_name_plural = 'Plannings'
        unique_together = ['employe', 'date', 'heure_debut']

    def __str__(self):
        return f"{self.employe.nom_complet()} - {self.date} {self.heure_debut}-{self.heure_fin}"

    def duree_travail_minutes(self):
        from datetime import datetime, timedelta
        debut = datetime.combine(self.date, self.heure_debut)
        fin = datetime.combine(self.date, self.heure_fin)
        duree = (fin - debut).total_seconds() / 60
        return int(duree - self.pause_minutes)


class PointagePresence(models.Model):
    TYPE_CHOICES = [
        ('entree', 'Entrée'),
        ('sortie', 'Sortie'),
        ('pause_debut', 'Début de pause'),
        ('pause_fin', 'Fin de pause'),
    ]

    employe = models.ForeignKey(Employe, on_delete=models.CASCADE, related_name='pointages')
    type_pointage = models.CharField(max_length=20, choices=TYPE_CHOICES)
    date_heure = models.DateTimeField(auto_now_add=True)
    localisation = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-date_heure']
        verbose_name = 'Pointage de présence'
        verbose_name_plural = 'Pointages de présence'

    def __str__(self):
        return f"{self.employe.nom_complet()} - {self.get_type_pointage_display()} - {self.date_heure}"


class Conge(models.Model):
    TYPE_CHOICES = [
        ('annuel', 'Congé annuel'),
        ('maladie', 'Congé maladie'),
        ('maternite', 'Congé maternité'),
        ('paternite', 'Congé paternité'),
        ('sans_solde', 'Sans solde'),
        ('exceptionnel', 'Exceptionnel'),
    ]

    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('approuve', 'Approuvé'),
        ('refuse', 'Refusé'),
        ('annule', 'Annulé'),
    ]

    employe = models.ForeignKey(Employe, on_delete=models.CASCADE, related_name='conges')
    type_conge = models.CharField(max_length=20, choices=TYPE_CHOICES)
    
    date_debut = models.DateField()
    date_fin = models.DateField()
    nombre_jours = models.IntegerField()
    
    motif = models.TextField()
    justificatif = models.FileField(upload_to='conges/justificatifs/', null=True, blank=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    
    approuve_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='conges_approuves')
    date_approbation = models.DateTimeField(null=True, blank=True)
    commentaire_approbation = models.TextField(blank=True)
    
    date_demande = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_demande']
        verbose_name = 'Congé'
        verbose_name_plural = 'Congés'

    def __str__(self):
        return f"{self.employe.nom_complet()} - {self.get_type_conge_display()} - {self.date_debut} au {self.date_fin}"


class EvaluationPerformance(models.Model):
    employe = models.ForeignKey(Employe, on_delete=models.CASCADE, related_name='evaluations')
    evaluateur = models.ForeignKey(User, on_delete=models.PROTECT)
    
    periode_debut = models.DateField()
    periode_fin = models.DateField()
    
    # Critères d'évaluation (sur 5)
    ponctualite = models.IntegerField(validators=[MinValueValidator(1)])
    qualite_travail = models.IntegerField(validators=[MinValueValidator(1)])
    productivite = models.IntegerField(validators=[MinValueValidator(1)])
    travail_equipe = models.IntegerField(validators=[MinValueValidator(1)])
    initiative = models.IntegerField(validators=[MinValueValidator(1)])
    
    note_globale = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    
    points_forts = models.TextField()
    points_amelioration = models.TextField()
    objectifs = models.TextField()
    
    commentaires = models.TextField(blank=True)
    
    date_evaluation = models.DateField()
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_evaluation']
        verbose_name = 'Évaluation de performance'
        verbose_name_plural = 'Évaluations de performance'

    def calculer_note_globale(self):
        total = self.ponctualite + self.qualite_travail + self.productivite + self.travail_equipe + self.initiative
        self.note_globale = Decimal(str(total / 5))

    def __str__(self):
        return f"Évaluation {self.employe.nom_complet()} - {self.date_evaluation}"


class Formation(models.Model):
    STATUT_CHOICES = [
        ('programmee', 'Programmée'),
        ('en_cours', 'En cours'),
        ('terminee', 'Terminée'),
        ('annulee', 'Annulée'),
    ]

    titre = models.CharField(max_length=200)
    description = models.TextField()
    formateur = models.CharField(max_length=200)
    lieu = models.CharField(max_length=200)
    
    date_debut = models.DateField()
    date_fin = models.DateField()
    duree_heures = models.IntegerField()
    
    employes = models.ManyToManyField(Employe, through='ParticipationFormation', related_name='formations')
    
    cout = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    document = models.FileField(upload_to='formations/', null=True, blank=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='programmee')
    
    date_creation = models.DateTimeField(auto_now_add=True)
    cree_par = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-date_debut']
        verbose_name = 'Formation'
        verbose_name_plural = 'Formations'

    def __str__(self):
        return f"{self.titre} - {self.date_debut}"


class ParticipationFormation(models.Model):
    STATUT_CHOICES = [
        ('inscrit', 'Inscrit'),
        ('present', 'Présent'),
        ('absent', 'Absent'),
        ('valide', 'Validé'),
    ]

    employe = models.ForeignKey(Employe, on_delete=models.CASCADE)
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='inscrit')
    note = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    certificat = models.FileField(upload_to='formations/certificats/', null=True, blank=True)
    commentaires = models.TextField(blank=True)
    
    date_inscription = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Participation à formation'
        verbose_name_plural = 'Participations aux formations'
        unique_together = ['employe', 'formation']

    def __str__(self):
        return f"{self.employe.nom_complet()} - {self.formation.titre}"