"""
Commande Django pour charger des données de test réalistes.

Usage:
    python manage.py charger_donnees_test
    python manage.py charger_donnees_test --vider
    python manage.py charger_donnees_test --only stocks
    python manage.py charger_donnees_test --only inventaire
    python manage.py charger_donnees_test --only fournisseurs
    python manage.py charger_donnees_test --only commandes
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
import random
from datetime import timedelta, date


class Command(BaseCommand):
    help = 'Charge des données de test pour toutes les apps'

    def add_arguments(self, parser):
        parser.add_argument(
            '--vider',
            action='store_true',
            help='Vide les tables avant de charger les données',
        )
        parser.add_argument(
            '--only',
            type=str,
            choices=['stocks', 'inventaire', 'fournisseurs', 'commandes'],
            help='Charger uniquement une section',
        )

    def handle(self, *args, **options):
        if options['vider']:
            self.vider_base()

        only = options.get('only')

        if only in (None, 'stocks'):
            self.creer_utilisateurs()
            self.creer_produits()
            self.creer_entrepots()
            self.creer_stocks()
            self.creer_mouvements()
            self.creer_alertes()
        else:
            self._charger_references()

        if only in (None, 'inventaire'):
            self.creer_inventaires()

        if only in (None, 'fournisseurs'):
            self.creer_fournisseurs()

        if only in (None, 'commandes'):
            self.creer_commandes()

        self.stdout.write(self.style.SUCCESS('\n✅ Données de test chargées avec succès !'))
        self.stdout.write('\nComptes créés :')
        self.stdout.write('  admin / admin123  (superuser)')
        self.stdout.write('  gestionnaire / test123')
        self.stdout.write('  magasinier / test123')



    # ─────────────────────────────────────────────
    #  UTILISATEURS
    # ─────────────────────────────────────────────

    def creer_utilisateurs(self):
        self.stdout.write('👤 Création des utilisateurs...')

        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@test.com', 'admin123',
                                          first_name='Admin', last_name='Système')

        self.gestionnaire, _ = User.objects.get_or_create(
            username='gestionnaire',
            defaults={
                'email': 'gestionnaire@test.com',
                'first_name': 'Jean',
                'last_name': 'Dupont',
                'is_staff': True,
            }
        )
        self.gestionnaire.set_password('test123')
        self.gestionnaire.save()

        self.magasinier, _ = User.objects.get_or_create(
            username='magasinier',
            defaults={
                'email': 'magasinier@test.com',
                'first_name': 'Marie',
                'last_name': 'Martin',
            }
        )
        self.magasinier.set_password('test123')
        self.magasinier.save()

        self.stdout.write(f'   3 utilisateurs créés.')

    # ─────────────────────────────────────────────
    #  PRODUITS  (app produits)
    # ─────────────────────────────────────────────

    def creer_produits(self):
        from produits.models import Produit

        self.stdout.write('📦 Création des produits...')

        donnees = [
            # (nom, reference, code_barre, prix_achat, categorie)
            ('Riz Blanc 5kg',        'RIZ-001', '3760001000001', Decimal('8.50'),  'Alimentaire'),
            ('Huile de Palme 1L',    'HUI-001', '3760001000002', Decimal('3.20'),  'Alimentaire'),
            ('Farine de Blé 1kg',    'FAR-001', '3760001000003', Decimal('1.80'),  'Alimentaire'),
            ('Sucre Blanc 1kg',      'SUC-001', '3760001000004', Decimal('1.50'),  'Alimentaire'),
            ('Sel Fin 500g',         'SEL-001', '3760001000005', Decimal('0.80'),  'Alimentaire'),
            ('Lait Concentré 400g',  'LAI-001', '3760001000006', Decimal('2.40'),  'Alimentaire'),
            ('Savon Linge 500g',     'SAV-001', '3760001000007', Decimal('2.10'),  'Hygiène'),
            ('Shampoing 250ml',      'SHA-001', '3760001000008', Decimal('4.50'),  'Hygiène'),
            ('Détergent Liquide 1L', 'DET-001', '3760001000009', Decimal('3.80'),  'Hygiène'),
            ('Masque Chirurgical x50','MAS-001','3760001000010', Decimal('12.00'), 'Médical'),
            ('Gants Latex M x100',   'GAN-001', '3760001000011', Decimal('18.00'), 'Médical'),
            ('Paracétamol 500mg x16','PAR-001', '3760001000012', Decimal('2.20'),  'Médical'),
            ('Stylo Bille Bleu',     'STY-001', '3760001000013', Decimal('0.50'),  'Fournitures'),
            ('Cahier 100p',          'CAH-001', '3760001000014', Decimal('1.20'),  'Fournitures'),
            ('Rame Papier A4',       'PAP-001', '3760001000015', Decimal('6.50'),  'Fournitures'),
        ]

        self.produits = []
        for nom, ref, code, prix, cat in donnees:
            p, _ = Produit.objects.get_or_create(
                reference=ref,
                defaults={
                    'nom': nom,
                    'code_barre': code,
                    'prix_achat': prix,
                    'actif': True,
                }
            )
            self.produits.append(p)

        self.stdout.write(f'   {len(self.produits)} produits créés.')

    # ─────────────────────────────────────────────
    #  ENTREPÔTS & RAYONS
    # ─────────────────────────────────────────────

    def creer_entrepots(self):
        from stocks.models import Entrepot, Rayon

        self.stdout.write('🏭 Création des entrepôts et rayons...')

        entrepots_data = [
            {
                'nom': 'Entrepôt Central',
                'code': 'ENT-001',
                'adresse': '12 Rue de la Logistique',
                'ville': 'Port-au-Prince',
                'telephone': '+509 3000-0001',
                'capacite_max': 5000,
            },
            {
                'nom': 'Dépôt Nord',
                'code': 'ENT-002',
                'adresse': '45 Avenue du Commerce',
                'ville': 'Cap-Haïtien',
                'telephone': '+509 3000-0002',
                'capacite_max': 2000,
            },
            {
                'nom': 'Dépôt Médical',
                'code': 'ENT-003',
                'adresse': '8 Rue Santé',
                'ville': 'Port-au-Prince',
                'telephone': '+509 3000-0003',
                'capacite_max': 1000,
            },
        ]

        self.entrepots = []
        for data in entrepots_data:
            e, _ = Entrepot.objects.get_or_create(code=data['code'], defaults={**data, 'actif': True})
            self.entrepots.append(e)

        rayons_data = [
            # (entrepot_idx, nom, code, capacite)
            (0, 'Alimentaire Sec',  'A01', 2000),
            (0, 'Liquides',         'A02', 1000),
            (0, 'Hygiène',          'B01', 800),
            (0, 'Fournitures',      'B02', 500),
            (1, 'Général Nord',     'N01', 1500),
            (1, 'Réfrigéré Nord',   'N02', 500),
            (2, 'Médical Froid',    'M01', 400),
            (2, 'Médical Sec',      'M02', 600),
        ]

        self.rayons = []
        for idx, nom, code, cap in rayons_data:
            r, _ = Rayon.objects.get_or_create(
                code=code,
                defaults={
                    'nom': nom,
                    'entrepot': self.entrepots[idx],
                    'capacite': cap,
                    'actif': True,
                }
            )
            self.rayons.append(r)

        self.stdout.write(f'   {len(self.entrepots)} entrepôts, {len(self.rayons)} rayons créés.')

    # ─────────────────────────────────────────────
    #  STOCKS
    # ─────────────────────────────────────────────

    def creer_stocks(self):
        from stocks.models import Stock

        self.stdout.write('📊 Création des stocks...')

        # (produit_idx, entrepot_idx, rayon_idx, qte_dispo, qte_min, qte_max)
        configs = [
            (0,  0, 0, 450, 50,  1000),   # Riz - Central - Alim Sec
            (1,  0, 1, 120, 20,  500),    # Huile - Central - Liquides
            (2,  0, 0, 300, 30,  800),    # Farine - Central - Alim Sec
            (3,  0, 0, 200, 25,  600),    # Sucre - Central - Alim Sec
            (4,  0, 0,  80, 15,  300),    # Sel - Central - Alim Sec
            (5,  0, 1,  95, 20,  400),    # Lait - Central - Liquides
            (6,  0, 2, 160, 30,  500),    # Savon - Central - Hygiène
            (7,  0, 2,  55, 20,  300),    # Shampoing - Central - Hygiène
            (8,  0, 2,  40, 15,  200),    # Détergent - Central - Hygiène
            (9,  2, 7, 250, 50,  1000),   # Masque - Médical - M. Sec
            (10, 2, 7, 180, 40,  800),    # Gants - Médical - M. Sec
            (11, 2, 6,  30, 10,  200),    # Paracétamol - Médical - M. Froid
            (12, 0, 3, 400, 50,  1000),   # Stylo - Central - Fournitures
            (13, 0, 3, 250, 30,  600),    # Cahier - Central - Fournitures
            (14, 0, 3,  90, 20,  400),    # Rame Papier - Central - Fournitures
            # Dépôt Nord (quelques articles)
            (0,  1, 4, 200, 30,  500),    # Riz - Nord
            (1,  1, 4,  60, 10,  200),    # Huile - Nord
            (6,  1, 4,  45,  8,  150),    # Savon - Nord — stock faible (sera en alerte)
            (12, 1, 4,   0, 20,  200),    # Stylo - Nord — rupture
        ]

        self.stocks = []
        for prod_i, ent_i, ray_i, qte, qte_min, qte_max in configs:
            s, _ = Stock.objects.get_or_create(
                produit=self.produits[prod_i],
                entrepot=self.entrepots[ent_i],
                variante=None,
                rayon=self.rayons[ray_i],
                defaults={
                    'quantite_disponible': qte,
                    'quantite_minimale': qte_min,
                    'quantite_maximale': qte_max,
                    'date_derniere_entree': timezone.now() - timedelta(days=random.randint(1, 30)),
                }
            )
            self.stocks.append(s)

        self.stdout.write(f'   {len(self.stocks)} stocks créés.')

    # ─────────────────────────────────────────────
    #  MOUVEMENTS
    # ─────────────────────────────────────────────

    def creer_mouvements(self):
        from stocks.models import MouvementStock

        self.stdout.write('🔄 Création des mouvements...')

        mouvements = []
        for stock in self.stocks[:10]:   # 10 premiers stocks
            # 3 entrées
            for i in range(3):
                qte = random.randint(20, 100)
                mouvements.append(MouvementStock(
                    stock=stock,
                    type_mouvement='entree',
                    quantite=qte,
                    quantite_avant=stock.quantite_disponible,
                    quantite_apres=stock.quantite_disponible + qte,
                    motif=f'Réapprovisionnement fournisseur - BL-{random.randint(1000,9999)}',
                    reference_document=f'BL-{random.randint(1000,9999)}',
                    cout_unitaire=stock.produit.prix_achat,
                    utilisateur=self.gestionnaire,
                    date_mouvement=timezone.now() - timedelta(days=random.randint(1, 60)),
                ))
            # 2 sorties
            for i in range(2):
                qte = random.randint(5, 30)
                mouvements.append(MouvementStock(
                    stock=stock,
                    type_mouvement='sortie',
                    quantite=qte,
                    quantite_avant=stock.quantite_disponible,
                    quantite_apres=max(0, stock.quantite_disponible - qte),
                    motif='Distribution interne',
                    cout_unitaire=stock.produit.prix_achat,
                    utilisateur=self.magasinier,
                    date_mouvement=timezone.now() - timedelta(days=random.randint(1, 30)),
                ))

        MouvementStock.objects.bulk_create(mouvements)
        self.stdout.write(f'   {len(mouvements)} mouvements créés.')

    # ─────────────────────────────────────────────
    #  ALERTES
    # ─────────────────────────────────────────────

    def creer_alertes(self):
        from stocks.models import AlerteStock

        self.stdout.write('🚨 Création des alertes...')

        alertes_creees = 0
        for stock in self.stocks:
            if stock.en_rupture():
                AlerteStock.objects.get_or_create(
                    stock=stock, active=True,
                    defaults={
                        'niveau': 'critique',
                        'message': f'Rupture de stock : {stock.produit.nom} dans {stock.entrepot.nom}',
                    }
                )
                alertes_creees += 1
            elif stock.en_alerte():
                AlerteStock.objects.get_or_create(
                    stock=stock, active=True,
                    defaults={
                        'niveau': 'moyen',
                        'message': f'Stock faible : {stock.produit.nom} ({stock.quantite_disponible} unités)',
                    }
                )
                alertes_creees += 1

        self.stdout.write(f'   {alertes_creees} alertes créées.')

    # ─────────────────────────────────────────────
    #  INVENTAIRES
    # ─────────────────────────────────────────────

    def creer_inventaires(self):
        from inventaire.models import Inventaire, LigneInventaire, AjustementStock
        from stocks.models import Stock

        self.stdout.write('📋 Création des inventaires...')

        if not hasattr(self, 'gestionnaire'):
            self.gestionnaire = User.objects.filter(is_staff=True).first() or User.objects.first()
        if not hasattr(self, 'magasinier'):
            self.magasinier = User.objects.first()
        if not hasattr(self, 'entrepots'):
            from stocks.models import Entrepot
            self.entrepots = list(Entrepot.objects.all())

        # 1. Inventaire validé (il y a 2 mois)
        inv_valide, _ = Inventaire.objects.get_or_create(
            numero_inventaire='INV20250301',
            defaults={
                'type_inventaire': 'complet',
                'entrepot': self.entrepots[0],
                'date_prevue': (timezone.now() - timedelta(days=60)).date(),
                'date_debut': timezone.now() - timedelta(days=60),
                'date_fin': timezone.now() - timedelta(days=59),
                'responsable': self.gestionnaire,
                'statut': 'valide',
                'nombre_lignes_total': 0,
            }
        )

        stocks_central = list(Stock.objects.filter(entrepot=self.entrepots[0]))
        lignes_validees = []
        for stock in stocks_central:
            ecart = random.choice([-3, -2, -1, 0, 0, 0, 1, 2])  # majorité sans écart
            qte_comptee = max(0, stock.quantite_disponible + ecart)
            lignes_validees.append(LigneInventaire(
                inventaire=inv_valide,
                stock=stock,
                quantite_theorique=stock.quantite_disponible,
                quantite_comptee=qte_comptee,
                ecart=ecart,
                statut='valide',
                comptee_par=self.magasinier,
                date_comptage=timezone.now() - timedelta(days=60),
            ))

        LigneInventaire.objects.bulk_create(lignes_validees, ignore_conflicts=True)
        inv_valide.nombre_lignes_total = len(lignes_validees)
        inv_valide.nombre_lignes_comptees = len(lignes_validees)
        inv_valide.nombre_ecarts = sum(1 for l in lignes_validees if l.ecart != 0)
        inv_valide.save()

        # 2. Inventaire en cours (aujourd'hui)
        inv_en_cours, _ = Inventaire.objects.get_or_create(
            numero_inventaire='INV20260501',
            defaults={
                'type_inventaire': 'partiel',
                'entrepot': self.entrepots[0],
                'date_prevue': timezone.now().date(),
                'date_debut': timezone.now() - timedelta(hours=2),
                'responsable': self.gestionnaire,
                'statut': 'en_cours',
                'nombre_lignes_total': 0,
            }
        )
        inv_en_cours.equipe.add(self.magasinier)

        lignes_en_cours = []
        for i, stock in enumerate(stocks_central[:8]):
            statut = 'compte' if i < 5 else 'a_compter'
            qte_comptee = stock.quantite_disponible + random.choice([-1, 0, 0, 1]) if statut == 'compte' else None
            lignes_en_cours.append(LigneInventaire(
                inventaire=inv_en_cours,
                stock=stock,
                quantite_theorique=stock.quantite_disponible,
                quantite_comptee=qte_comptee,
                ecart=(qte_comptee - stock.quantite_disponible) if qte_comptee is not None else 0,
                statut=statut,
                comptee_par=self.magasinier if statut == 'compte' else None,
                date_comptage=timezone.now() - timedelta(hours=1) if statut == 'compte' else None,
            ))

        LigneInventaire.objects.bulk_create(lignes_en_cours, ignore_conflicts=True)
        inv_en_cours.nombre_lignes_total = len(lignes_en_cours)
        inv_en_cours.nombre_lignes_comptees = sum(1 for l in lignes_en_cours if l.statut == 'compte')
        inv_en_cours.save()

        # 3. Inventaire planifié (dans 7 jours)
        Inventaire.objects.get_or_create(
            numero_inventaire='INV20260515',
            defaults={
                'type_inventaire': 'tournant',
                'entrepot': self.entrepots[1] if len(self.entrepots) > 1 else self.entrepots[0],
                'date_prevue': (timezone.now() + timedelta(days=7)).date(),
                'responsable': self.gestionnaire,
                'statut': 'planifie',
                'nombre_lignes_total': 0,
                'notes': 'Inventaire tournant mensuel du dépôt Nord.',
            }
        )

        # Ajustement issu de l'inventaire validé
        stock_ajust = stocks_central[0] if stocks_central else None
        if stock_ajust:
            AjustementStock.objects.get_or_create(
                numero_ajustement='ADJ20250301',
                defaults={
                    'stock': stock_ajust,
                    'quantite_avant': stock_ajust.quantite_disponible + 2,
                    'quantite_ajustement': -2,
                    'quantite_apres': stock_ajust.quantite_disponible,
                    'motif': 'inventaire',
                    'description': 'Écart constaté lors de l\'inventaire INV20250301',
                    'valeur_ajustement': Decimal('2') * stock_ajust.produit.prix_achat,
                    'effectue_par': self.gestionnaire,
                    'approuve_par': self.gestionnaire,
                    'date_approbation': timezone.now() - timedelta(days=59),
                }
            )

        self.stdout.write('   3 inventaires créés (1 validé, 1 en cours, 1 planifié).')

    # ─────────────────────────────────────────────
    #  CHARGEMENT DES RÉFÉRENCES (pour --only)
    # ─────────────────────────────────────────────

    def _charger_references(self):
        """Récupère les objets existants sans les recréer."""
        from produits.models import Produit
        from stocks.models import Entrepot, Rayon

        self.gestionnaire = (
            User.objects.filter(username='gestionnaire').first()
            or User.objects.filter(is_staff=True).first()
            or User.objects.first()
        )
        self.magasinier = (
            User.objects.filter(username='magasinier').first()
            or User.objects.first()
        )
        self.produits  = list(Produit.objects.order_by('id'))
        self.entrepots = list(Entrepot.objects.order_by('id'))
        self.rayons    = list(Rayon.objects.order_by('id'))
        from stocks.models import Stock
        self.stocks = list(Stock.objects.order_by('id'))

    # ─────────────────────────────────────────────
    #  FOURNISSEURS
    # ─────────────────────────────────────────────

    def creer_fournisseurs(self):
        from fournisseurs.models import Fournisseur, ContactFournisseur, ContratFournisseur, CommandeAchat, LigneCommandeAchat, ReceptionMarchandise, FactureFournisseur

        self.stdout.write('🏢 Création des fournisseurs...')

        fournisseurs_data = [
            {
                'nom_entreprise': 'Agro Import Haïti S.A.',
                'nom_commercial': 'AgroImport',
                'type_fournisseur': 'national',
                'email': 'contact@agroimport.ht',
                'telephone': '+509 3100-0001',
                'adresse': '15 Blvd Toussaint Louverture',
                'ville': 'Port-au-Prince',
                'pays': 'Haïti',
                'delai_livraison_moyen': 3,
                'delai_paiement': 30,
                'montant_minimum_commande': Decimal('5000'),
                'remise_accordee': Decimal('5.00'),
                'note_qualite': Decimal('4.50'),
                'note_ponctualite': Decimal('4.20'),
                'note_prix': Decimal('4.80'),
                'total_commandes': 12,
                'total_achats': Decimal('185000'),
                'statut': 'actif',
            },
            {
                'nom_entreprise': 'MediSupply Caribbean',
                'nom_commercial': 'MediSupply',
                'type_fournisseur': 'international',
                'email': 'orders@medisupply.com',
                'telephone': '+1 305-555-0102',
                'adresse': '800 NW 7th Ave',
                'ville': 'Miami',
                'pays': 'États-Unis',
                'delai_livraison_moyen': 14,
                'delai_paiement': 45,
                'montant_minimum_commande': Decimal('10000'),
                'remise_accordee': Decimal('3.00'),
                'note_qualite': Decimal('4.80'),
                'note_ponctualite': Decimal('4.60'),
                'note_prix': Decimal('3.90'),
                'total_commandes': 5,
                'total_achats': Decimal('92000'),
                'statut': 'actif',
            },
            {
                'nom_entreprise': 'Bureau Express PAP',
                'nom_commercial': 'Bureau Express',
                'type_fournisseur': 'local',
                'email': 'ventes@bureauexpress.ht',
                'telephone': '+509 3100-0003',
                'adresse': '33 Rue Pavée',
                'ville': 'Port-au-Prince',
                'pays': 'Haïti',
                'delai_livraison_moyen': 1,
                'delai_paiement': 15,
                'montant_minimum_commande': Decimal('500'),
                'remise_accordee': Decimal('2.00'),
                'note_qualite': Decimal('4.00'),
                'note_ponctualite': Decimal('4.50'),
                'note_prix': Decimal('4.20'),
                'total_commandes': 28,
                'total_achats': Decimal('38500'),
                'statut': 'actif',
            },
        ]

        self.fournisseurs = []
        user = getattr(self, 'gestionnaire', None) or User.objects.first()

        for data in fournisseurs_data:
            f, _ = Fournisseur.objects.get_or_create(
                email=data['email'],
                defaults={**data, 'cree_par': user}
            )
            self.fournisseurs.append(f)

        # Contacts
        contacts = [
            (0, 'Jean-Pierre', 'DUVAL',    'Directeur commercial', 'jp.duval@agroimport.ht',    '+509 3100-1001', True),
            (0, 'Marie',       'JOSEPH',   'Responsable livraison', 'marie.j@agroimport.ht',     '+509 3100-1002', False),
            (1, 'Carlos',      'MENDEZ',   'Sales Manager',         'cmendez@medisupply.com',    '+1 305-555-0110', True),
            (2, 'Lucie',       'PIERRE',   'Commerciale',           'lucie@bureauexpress.ht',    '+509 3100-2001', True),
        ]
        for fi, prenom, nom, fonction, email, tel, principal in contacts:
            ContactFournisseur.objects.get_or_create(
                email=email,
                defaults={
                    'fournisseur': self.fournisseurs[fi],
                    'prenom': prenom, 'nom': nom,
                    'fonction': fonction,
                    'telephone': tel,
                    'principal': principal,
                }
            )

        # Contrat actif pour fournisseur principal
        today = timezone.now().date()
        ContratFournisseur.objects.get_or_create(
            numero_contrat='CTR-2025-001',
            defaults={
                'fournisseur': self.fournisseurs[0],
                'titre': 'Contrat approvisionnement alimentaire 2025-2026',
                'description': 'Fourniture de produits alimentaires secs et liquides.',
                'date_debut': date(2025, 1, 1),
                'date_fin': date(2026, 12, 31),
                'duree_mois': 24,
                'montant_engage': Decimal('200000'),
                'conditions_paiement': 'Virement à 30 jours fin de mois.',
                'conditions_livraison': 'Livraison franco entrepôt dans les 3 jours ouvrables.',
                'statut': 'actif',
                'renouvellement_automatique': True,
                'cree_par': user,
            }
        )

        # Commandes d'achat
        if hasattr(self, 'produits') and self.produits:
            produits = self.produits
        else:
            from produits.models import Produit
            produits = list(Produit.objects.all())

        commandes_achat = [
            # (fournisseur_idx, statut, jours_avant_livraison, lignes: [(prod_idx, qte, prix)])
            (0, 'livree',    -30, [(0, 200, Decimal('8.00')), (2, 150, Decimal('1.70')), (3, 100, Decimal('1.40'))]),
            (0, 'confirmee',   7, [(1,  80, Decimal('3.10')), (4,  60, Decimal('0.75'))]),
            (1, 'envoyee',    14, [(9, 100, Decimal('11.00')), (10, 80, Decimal('17.00')), (11, 50, Decimal('2.00'))]),
            (2, 'brouillon',   5, [(12, 300, Decimal('0.45')), (13, 200, Decimal('1.10'))]),
        ]

        self.commandes_achat = []
        for fi, statut, delta_j, lignes_data in commandes_achat:
            ca, created = CommandeAchat.objects.get_or_create(
                fournisseur=self.fournisseurs[fi],
                statut=statut,
                date_livraison_prevue=timezone.now().date() + timedelta(days=delta_j),
                defaults={'cree_par': user, 'validee_par': user if statut != 'brouillon' else None}
            )
            if created:
                for pi, qte, prix in lignes_data:
                    if pi < len(produits):
                        LigneCommandeAchat.objects.create(
                            commande=ca,
                            produit=produits[pi],
                            quantite_commandee=qte,
                            quantite_recue=qte if statut == 'livree' else 0,
                            prix_unitaire=prix,
                        )
                ca.refresh_from_db()
            self.commandes_achat.append(ca)

        # Réception pour la commande livrée
        if self.commandes_achat:
            ReceptionMarchandise.objects.get_or_create(
                commande_achat=self.commandes_achat[0],
                defaults={
                    'numero_bl_fournisseur': 'BL-FOUR-2025-089',
                    'statut': 'terminee',
                    'observations': 'Marchandises conformes, aucun problème.',
                    'receptionnee_par': user,
                }
            )

            # Facture payée
            ca_livree = self.commandes_achat[0]
            FactureFournisseur.objects.get_or_create(
                numero_facture='FAC-2025-0042',
                defaults={
                    'fournisseur': ca_livree.fournisseur,
                    'commande_achat': ca_livree,
                    'numero_facture_fournisseur': 'FF-89234',
                    'date_facture': timezone.now().date() - timedelta(days=28),
                    'date_echeance': timezone.now().date() + timedelta(days=2),
                    'montant_ht': ca_livree.montant_ht,
                    'montant_tva': ca_livree.montant_tva,
                    'montant_ttc': ca_livree.montant_ttc,
                    'montant_paye': ca_livree.montant_ttc,
                    'montant_restant': Decimal('0'),
                    'statut': 'payee',
                    'cree_par': user,
                }
            )

            # Facture en attente
            if len(self.commandes_achat) > 2:
                ca2 = self.commandes_achat[2]
                montant = ca2.montant_ttc or Decimal('2000')
                FactureFournisseur.objects.get_or_create(
                    numero_facture='FAC-2025-0058',
                    defaults={
                        'fournisseur': ca2.fournisseur,
                        'commande_achat': ca2,
                        'numero_facture_fournisseur': 'MS-10045',
                        'date_facture': timezone.now().date() - timedelta(days=5),
                        'date_echeance': timezone.now().date() + timedelta(days=40),
                        'montant_ht': ca2.montant_ht or Decimal('1800'),
                        'montant_tva': ca2.montant_tva or Decimal('180'),
                        'montant_ttc': montant,
                        'montant_paye': Decimal('0'),
                        'montant_restant': montant,
                        'statut': 'emise',
                        'cree_par': user,
                    }
                )

        self.stdout.write(f'   {len(self.fournisseurs)} fournisseurs, {len(commandes_achat)} commandes d\'achat créés.')

    # ─────────────────────────────────────────────
    #  COMMANDES CLIENTS
    # ─────────────────────────────────────────────

    def creer_commandes(self):
        from commandes.models import Commande, LigneCommande, SuiviCommande
        from clients.models import Client, AdresseClient

        self.stdout.write('🛒 Création des commandes clients...')

        clients = list(Client.objects.all()[:5])
        if not clients:
            self.stdout.write(self.style.WARNING('   ⚠️  Aucun client trouvé — chargez fixtures_clients.json d\'abord.'))
            return

        if hasattr(self, 'produits') and self.produits:
            produits = self.produits
        else:
            from produits.models import Produit
            produits = list(Produit.objects.all())

        if not produits:
            self.stdout.write(self.style.WARNING('   ⚠️  Aucun produit trouvé.'))
            return

        user = getattr(self, 'gestionnaire', None) or User.objects.first()

        scenarios = [
            # (client_idx, statut, jours_passés, lignes: [(prod_idx, qte, remise%)])
            (0, 'livree',        45, [(0, 3, 0), (1, 2, 0), (6, 1, 0)]),
            (0, 'payee',         10, [(2, 5, 0), (3, 2, 5)]),
            (1, 'en_preparation', 2, [(9, 2, 0), (10, 1, 0)]),
            (2, 'validee',        1, [(12, 10, 10), (13, 5, 10)]),
            (3, 'panier',         0, [(4, 3, 0), (5, 2, 0)]),
            (1, 'annulee',       20, [(7, 1, 0)]),
        ]

        nb = 0
        for ci, statut, jours, lignes_data in scenarios:
            client = clients[ci % len(clients)]
            adresse = AdresseClient.objects.filter(client=client).first()
            if not adresse:
                continue

            date_creation = timezone.now() - timedelta(days=jours)

            cmd, created = Commande.objects.get_or_create(
                client=client,
                statut=statut,
                adresse_facturation=adresse,
                adresse_livraison=adresse,
                defaults={
                    'mode_livraison': random.choice(['standard', 'retrait']),
                    'frais_livraison': Decimal('150') if statut != 'retrait' else Decimal('0'),
                    'preparee_par': user if statut in ('en_preparation', 'prete', 'livree') else None,
                }
            )

            if created:
                for pi, qte, remise in lignes_data:
                    if pi < len(produits):
                        prod = produits[pi]
                        prix = prod.prix_vente if hasattr(prod, 'prix_vente') else prod.prix_achat * Decimal('1.3')
                        LigneCommande.objects.create(
                            commande=cmd,
                            produit=prod,
                            quantite=qte,
                            prix_unitaire=prix,
                            remise_pourcentage=Decimal(str(remise)),
                            quantite_preparee=qte if statut in ('prete', 'livree') else 0,
                            quantite_livree=qte if statut == 'livree' else 0,
                        )

                cmd.calculer_montants()
                cmd.save()

                # Suivi
                etapes = {
                    'livree':         ['validee', 'payee', 'en_preparation', 'prete', 'en_livraison', 'livree'],
                    'en_preparation': ['validee', 'payee', 'en_preparation'],
                    'validee':        ['validee'],
                    'payee':          ['validee', 'payee'],
                    'annulee':        ['validee', 'annulee'],
                    'panier':         [],
                }
                for etape in etapes.get(statut, []):
                    SuiviCommande.objects.create(
                        commande=cmd,
                        statut=etape,
                        commentaire=f'Passage au statut {etape}',
                        utilisateur=user,
                    )
                nb += 1

        self.stdout.write(f'   {nb} commandes clients créées.')