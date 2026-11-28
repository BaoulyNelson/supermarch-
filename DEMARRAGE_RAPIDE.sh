#!/bin/bash

# Script de démarrage rapide du projet Supermarché Django
# Auteur: Assistant Claude
# Date: Décembre 2024

echo "=========================================="
echo "🛒 CONFIGURATION PROJET SUPERMARCHÉ"
echo "=========================================="
echo ""

# Couleurs
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 1. Créer l'environnement virtuel
echo -e "${BLUE}📦 Étape 1/10: Création de l'environnement virtuel...${NC}"
python -m venv venv

# Activer l'environnement (instructions selon l'OS)
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    echo "Pour Windows, exécutez: venv\\Scripts\\activate"
    source venv/Scripts/activate 2>/dev/null || echo "Activez manuellement: venv\\Scripts\\activate"
else
    source venv/bin/activate
fi

echo -e "${GREEN}✓ Environnement virtuel créé${NC}"
echo ""

# 2. Installer Django
echo -e "${BLUE}📦 Étape 2/10: Installation de Django...${NC}"
pip install django
echo -e "${GREEN}✓ Django installé${NC}"
echo ""

# 3. Créer le projet
echo -e "${BLUE}📦 Étape 3/10: Création du projet Django...${NC}"
django-admin startproject config .
echo -e "${GREEN}✓ Projet créé${NC}"
echo ""

# 4. Créer toutes les applications
echo -e "${BLUE}📦 Étape 4/10: Création des applications...${NC}"
python manage.py startapp produits
python manage.py startapp stocks
python manage.py startapp ventes
python manage.py startapp clients
python manage.py startapp commandes
python manage.py startapp fournisseurs
python manage.py startapp employes
python manage.py startapp paiements
python manage.py startapp comptabilite
python manage.py startapp reduction_coupons
python manage.py startapp inventaire
python manage.py startapp dashboard_admin
python manage.py startapp api
echo -e "${GREEN}✓ 13 applications créées${NC}"
echo ""

# 5. Créer les dossiers nécessaires
echo -e "${BLUE}📦 Étape 5/10: Création des dossiers...${NC}"
mkdir -p templates/{produits,stocks,ventes,clients,commandes,fournisseurs,employes,paiements,comptabilite,coupons,inventaire,dashboard}
mkdir -p static/{css,js,img}
mkdir -p media/{produits,categories,marques,employes,documents}
mkdir -p logs
mkdir -p scripts
echo -e "${GREEN}✓ Dossiers créés${NC}"
echo ""

# 6. Créer le fichier .env
echo -e "${BLUE}📦 Étape 6/10: Création du fichier .env...${NC}"
cat > .env << 'EOF'
# Django Configuration
SECRET_KEY=django-insecure-cle-de-developpement-a-changer-en-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Base de données (utiliser SQLite pour le développement)
USE_SQLITE=True

# Si vous voulez utiliser PostgreSQL:
# USE_SQLITE=False
# DB_NAME=supermarche_db
# DB_USER=postgres
# DB_PASSWORD=votre_mot_de_passe
# DB_HOST=localhost
# DB_PORT=5432

# Redis
REDIS_URL=redis://127.0.0.1:6379/1
CELERY_BROKER_URL=redis://localhost:6379/0

# Email Configuration
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=votre_email@gmail.com
EMAIL_HOST_PASSWORD=votre_mot_de_passe_app
DEFAULT_FROM_EMAIL=noreply@supermarche.com
EOF
echo -e "${GREEN}✓ Fichier .env créé${NC}"
echo ""

# 7. Installer toutes les dépendances
echo -e "${BLUE}📦 Étape 7/10: Installation des dépendances...${NC}"
pip install -r requirements.txt
echo -e "${GREEN}✓ Dépendances installées${NC}"
echo ""

# 8. Appliquer les migrations
echo -e "${BLUE}📦 Étape 8/10: Création de la base de données...${NC}"
python manage.py makemigrations
python manage.py migrate
echo -e "${GREEN}✓ Base de données créée${NC}"
echo ""

# 9. Collecter les fichiers statiques
echo -e "${BLUE}📦 Étape 9/10: Collection des fichiers statiques...${NC}"
python manage.py collectstatic --noinput
echo -e "${GREEN}✓ Fichiers statiques collectés${NC}"
echo ""

# 10. Créer un superutilisateur
echo -e "${BLUE}📦 Étape 10/10: Création du superutilisateur...${NC}"
echo "Veuillez créer un compte administrateur:"
python manage.py createsuperuser
echo -e "${GREEN}✓ Superutilisateur créé${NC}"
echo ""

echo "=========================================="
echo -e "${GREEN}✅ INSTALLATION TERMINÉE !${NC}"
echo "=========================================="
echo ""
echo "📋 Prochaines étapes:"
echo ""
echo "1. Copiez tous les fichiers fournis dans leur emplacement:"
echo "   - config/settings.py"
echo "   - config/urls.py"
echo "   - Tous les models.py, views.py, forms.py, urls.py, admin.py"
echo "   - templates/base.html"
echo ""
echo "2. Relancez les migrations:"
echo "   python manage.py makemigrations"
echo "   python manage.py migrate"
echo ""
echo "3. (Optionnel) Générez des données de test:"
echo "   python manage.py shell < scripts/generer_donnees_test.py"
echo ""
echo "4. Lancez le serveur de développement:"
echo "   python manage.py runserver"
echo ""
echo "5. Accédez à l'application:"
echo "   - Admin: http://127.0.0.1:8000/admin/"
echo "   - Dashboard: http://127.0.0.1:8000/dashboard/"
echo "   - API: http://127.0.0.1:8000/api/"
echo ""
echo "=========================================="
echo -e "${BLUE}📚 Documentation complète dans:${NC}"
echo "   - GUIDE_INSTALLATION.md"
echo "   - PROJET_COMPLET_RESUME.md"
echo "=========================================="