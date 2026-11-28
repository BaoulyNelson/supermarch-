"""
Script pour générer des données de test dans la base de données
Utilisation: python manage.py shell < scripts/generer_donnees_test.py
"""

from django.contrib.auth.models import User
from faker import Faker
from decimal import Decimal
import random
from datetime import datetime, timedelta

from produits.models import Categorie, Marque, Produit
from clients.models import Client, SegmentClient, CarteFidelite
from stocks.models import Entrepot, Rayon, Stock
from fournisseurs.models import Fournisseur
from employes.models import Poste, Departement, Employe
from ventes.models import Caisse

fake = Faker('fr_FR')

def creer_categories():
    """Créer des catégories de produits"""
    print("Création des catégories...")
    
    categories_principales = [
        'Alimentaire',
        'Boissons',
        'Hygiène & Beauté',
        'Entretien',
        'Électronique',
        'Vêtements',
        'Maison & Jardin'
    ]
    
    categories = []
    for nom in categories_principales:
        cat, created = Categorie.objects.get_or_create(
            nom=nom,
            defaults={
                'description': fake.text(max_nb_chars=200),
                'actif': True
            }
        )
        categories.append(cat)
        
        # Sous-catégories
        if nom == 'Alimentaire':
            sous_cats = ['Fruits', 'Légumes', 'Viandes', 'Poissons', 'Produits laitiers', 'Pains & Pâtisseries']
        elif nom == 'Boissons':
            sous_cats = ['Eau', 'Jus', 'Sodas', 'Alcools', 'Café & Thé']
        else:
            sous_cats = [f'{nom} {i}' for i in range(1, 4)]
        
        for sous_nom in sous_cats:
            Categorie.objects.get_or_create(
                nom=sous_nom,
                defaults={
                    'parent': cat,
                    'description': fake.text(max_nb_chars=150),
                    'actif': True
                }
            )
    
    print(f"✓ {Categorie.objects.count()} catégories créées")
    return categories


def creer_marques():
    """Créer des marques"""
    print("Création des marques...")
    
    noms_marques = [
        'BioNature', 'FreshFood', 'PureLife', 'GreenChoice', 'HealthyPlus',
        'TopQuality', 'EcoFriendly', 'NaturePlus', 'FreshMarket', 'OrganicWorld',
        'CleanHome', 'BeautyCare', 'TechPro', 'StyleMode', 'ComfortLife'
    ]
    
    marques = []
    for nom in noms_marques:
        marque, created = Marque.objects.get_or_create(
            nom=nom,
            defaults={
                'description': fake.text(max_nb_chars=200),
                'site_web': f'https://www.{nom.lower()}.com',
                'actif': True
            }
        )
        marques.append(marque)
    
    print(f"✓ {Marque.objects.count()} marques créées")
    return marques


def creer_produits(categories, marques, nombre=100):
    """Créer des produits"""
    print(f"Création de {nombre} produits...")
    
    produits = []
    for i in range(nombre):
        categorie = random.choice(categories)
        marque = random.choice(marques)
        
        prix_achat = Decimal(str(random.uniform(1, 100))).quantize(Decimal('0.01'))
        prix_vente = prix_achat * Decimal(str(random.uniform(1.2, 2.0))).quantize(Decimal('0.01'))
        
        produit, created = Produit.objects.get_or_create(
            reference=f'PROD{i+1:05d}',
            defaults={
                'nom': fake.catch_phrase()[:50],
                'description_courte': fake.sentence(),
                'description_longue': fake.text(max_nb_chars=500),
                'categorie': categorie,
                'marque': marque,
                'sku': f'SKU{i+1:06d}',
                'prix_achat': prix_achat,
                'prix_vente': prix_vente,
                'tva': Decimal('10.00'),
                'unite_mesure': random.choice(['piece', 'kg', 'l']),
                'actif': True,
                'en_promotion': random.choice([True, False]) if random.random() > 0.7 else False,
                'nouveaute': random.choice([True, False]) if random.random() > 0.8 else False,
            }
        )
        produits.append(produit)
    
    print(f"✓ {Produit.objects.count()} produits créés")
    return produits


def creer_entrepots():
    """Créer des entrepôts"""
    print("Création des entrepôts...")
    
    entrepots = []
    noms = ['Entrepôt Principal', 'Entrepôt Secondaire', 'Dépôt Express']
    
    for i, nom in enumerate(noms, 1):
        entrepot, created = Entrepot.objects.get_or_create(
            code=f'ENT{i:02d}',
            defaults={
                'nom': nom,
                'adresse': fake.address(),
                'ville': fake.city(),
                'telephone': fake.phone_number(),
                'email': fake.email(),
                'capacite_max': random.randint(5000, 20000),
                'actif': True
            }
        )
        entrepots.append(entrepot)
        
        # Créer des rayons
        for j in range(1, 6):
            Rayon.objects.get_or_create(
                code=f'{entrepot.code}-R{j:02d}',
                defaults={
                    'nom': f'Rayon {j}',
                    'entrepot': entrepot,
                    'capacite': random.randint(500, 2000),
                    'actif': True
                }
            )
    
    print(f"✓ {Entrepot.objects.count()} entrepôts créés")
    print(f"✓ {Rayon.objects.count()} rayons créés")
    return entrepots


def creer_stocks(produits, entrepots):
    """Créer des stocks pour les produits"""
    print("Création des stocks...")
    
    for produit in produits:
        for entrepot in entrepots:
            Stock.objects.get_or_create(
                produit=produit,
                entrepot=entrepot,
                defaults={
                    'quantite_disponible': random.randint(0, 500),
                    'quantite_reservee': 0,
                    'quantite_minimale': random.randint(10, 50),
                    'quantite_maximale': random.randint(500, 1000),
                }
            )
    
    print(f"✓ {Stock.objects.count()} stocks créés")


def creer_segments_clients():
    """Créer des segments de clients"""
    print("Création des segments clients...")
    
    segments = [
        {
            'nom': 'Bronze',
            'critere_achat_minimum': Decimal('0'),
            'critere_achat_maximum': Decimal('1000'),
            'remise_automatique': Decimal('0'),
            'couleur': '#CD7F32'
        },
        {
            'nom': 'Argent',
            'critere_achat_minimum': Decimal('1000'),
            'critere_achat_maximum': Decimal('5000'),
            'remise_automatique': Decimal('5'),
            'couleur': '#C0C0C0'
        },
        {
            'nom': 'Or',
            'critere_achat_minimum': Decimal('5000'),
            'critere_achat_maximum': Decimal('10000'),
            'remise_automatique': Decimal('10'),
            'couleur': '#FFD700'
        },
        {
            'nom': 'Platine',
            'critere_achat_minimum': Decimal('10000'),
            'critere_achat_maximum': None,
            'remise_automatique': Decimal('15'),
            'couleur': '#E5E4E2'
        }
    ]
    
    segments_list = []
    for seg_data in segments:
        seg, created = SegmentClient.objects.get_or_create(
            nom=seg_data['nom'],
            defaults=seg_data
        )
        segments_list.append(seg)
    
    print(f"✓ {SegmentClient.objects.count()} segments créés")
    return segments_list


def creer_clients(segments, nombre=50):
    """Créer des clients"""
    print(f"Création de {nombre} clients...")
    
    for i in range(nombre):
        prenom = fake.first_name()
        nom = fake.last_name()
        
        client, created = Client.objects.get_or_create(
            email=fake.email(),
            defaults={
                'prenom': prenom,
                'nom': nom,
                'genre': random.choice(['M', 'F']),
                'date_naissance': fake.date_of_birth(minimum_age=18, maximum_age=80),
                'telephone': fake.phone_number(),
                'adresse_ligne1': fake.street_address(),
                'ville': fake.city(),
                'pays': 'Haïti',
                'type_client': random.choice(['particulier', 'professionnel']),
                'segment': random.choice(segments),
                'points_fidelite': random.randint(0, 1000),
                'actif': True
            }
        )
        
        if created:
            # Créer une carte de fidélité
            CarteFidelite.objects.create(
                client=client,
                points_actuels=client.points_fidelite,
                niveau=client.segment.nom if client.segment else 'Bronze',
                statut='active'
            )
    
    print(f"✓ {Client.objects.count()} clients créés")
    print(f"✓ {CarteFidelite.objects.count()} cartes de fidélité créées")


def creer_fournisseurs(nombre=20):
    """Créer des fournisseurs"""
    print(f"Création de {nombre} fournisseurs...")
    
    for i in range(nombre):
        Fournisseur.objects.get_or_create(
            email=fake.company_email(),
            defaults={
                'nom_entreprise': fake.company(),
                'telephone': fake.phone_number(),
                'adresse': fake.address(),
                'ville': fake.city(),
                'pays': random.choice(['Haïti', 'République Dominicaine', 'États-Unis', 'France']),
                'type_fournisseur': random.choice(['local', 'national', 'international']),
                'delai_livraison_moyen': random.randint(3, 30),
                'delai_paiement': random.choice([30, 60, 90]),
                'note_qualite': Decimal(str(random.uniform(3, 5))).quantize(Decimal('0.01')),
                'note_ponctualite': Decimal(str(random.uniform(3, 5))).quantize(Decimal('0.01')),
                'note_prix': Decimal(str(random.uniform(3, 5))).quantize(Decimal('0.01')),
                'statut': 'actif'
            }
        )
    
    print(f"✓ {Fournisseur.objects.count()} fournisseurs créés")


def creer_employes(nombre=15):
    """Créer des employés"""
    print(f"Création de {nombre} employés...")
    
    # Créer des départements
    departements = []
    for nom in ['Ventes', 'Stock', 'Caisse', 'Administration', 'Marketing']:
        dept, created = Departement.objects.get_or_create(
            nom=nom,
            defaults={'code': nom[:3].upper()}
        )
        departements.append(dept)
    
    # Créer des postes
    postes = []
    for nom, niveau in [('Caissier', 1), ('Stockiste', 1), ('Vendeur', 2), ('Manager', 3), ('Directeur', 4)]:
        poste, created = Poste.objects.get_or_create(
            nom=nom,
            defaults={
                'code': nom[:3].upper(),
                'niveau': niveau,
                'salaire_minimum': Decimal(str(10000 * niveau)),
                'salaire_maximum': Decimal(str(20000 * niveau))
            }
        )
        postes.append(poste)
    
    # Créer des employés
    for i in range(nombre):
        username = fake.user_name()
        user, user_created = User.objects.get_or_create(
            username=username,
            defaults={
                'first_name': fake.first_name(),
                'last_name': fake.last_name(),
                'email': fake.email(),
                'is_staff': random.choice([True, False])
            }
        )
        
        if user_created:
            user.set_password('password123')
            user.save()
            
            Employe.objects.create(
                utilisateur=user,
                nom=user.last_name,
                prenom=user.first_name,
                date_naissance=fake.date_of_birth(minimum_age=18, maximum_age=65),
                lieu_naissance=fake.city(),
                nationalite='Haïtienne',
                telephone=fake.phone_number(),
                telephone_urgence=fake.phone_number(),
                email_personnel=fake.email(),
                adresse=fake.address(),
                ville=fake.city(),
                poste=random.choice(postes),
                departement=random.choice(departements),
                type_contrat=random.choice(['cdi', 'cdd', 'stage']),
                date_embauche=fake.date_between(start_date='-5y', end_date='today'),
                salaire_base=Decimal(str(random.randint(15000, 50000))),
                heures_semaine=Decimal('40'),
                statut='actif'
            )
    
    print(f"✓ {Departement.objects.count()} départements créés")
    print(f"✓ {Poste.objects.count()} postes créés")
    print(f"✓ {Employe.objects.count()} employés créés")


def creer_caisses():
    """Créer des caisses"""
    print("Création des caisses...")
    
    for i in range(1, 6):
        Caisse.objects.get_or_create(
            numero_caisse=f'CAISSE{i:02d}',
            defaults={
                'nom': f'Caisse {i}',
                'emplacement': f'Zone {i}',
                'fond_caisse': Decimal('500.00'),
                'montant_actuel': Decimal('500.00'),
                'statut': 'fermee',
                'actif': True
            }
        )
    
    print(f"✓ {Caisse.objects.count()} caisses créées")


def main():
    """Fonction principale"""
    print("\n" + "="*50)
    print("GÉNÉRATION DES DONNÉES DE TEST")
    print("="*50 + "\n")
    
    categories = creer_categories()
    marques = creer_marques()
    produits = creer_produits(categories, marques, nombre=100)
    entrepots = creer_entrepots()
    creer_stocks(produits, entrepots)
    segments = creer_segments_clients()
    creer_clients(segments, nombre=50)
    creer_fournisseurs(nombre=20)
    creer_employes(nombre=15)
    creer_caisses()
    
    print("\n" + "="*50)
    print("✓ GÉNÉRATION TERMINÉE AVEC SUCCÈS !")
    print("="*50 + "\n")
    
    print("Résumé:")
    print(f"  - Catégories: {Categorie.objects.count()}")
    print(f"  - Marques: {Marque.objects.count()}")
    print(f"  - Produits: {Produit.objects.count()}")
    print(f"  - Stocks: {Stock.objects.count()}")
    print(f"  - Clients: {Client.objects.count()}")
    print(f"  - Fournisseurs: {Fournisseur.objects.count()}")
    print(f"  - Employés: {Employe.objects.count()}")
    print(f"  - Caisses: {Caisse.objects.count()}")
    print()

# Exécuter le script
if __name__ == '__main__':
    main()