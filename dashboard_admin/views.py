from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Avg, F, Q
from django.utils import timezone
from datetime import timedelta, datetime
from django.http import JsonResponse
import json

from ventes.models import Vente, SessionCaisse
from produits.models import Produit
from clients.models import Client
from stocks.models import Stock, AlerteStock
from commandes.models import Commande
from comptabilite.models import BilanJournalier


@login_required
def dashboard(request):
    """Tableau de bord principal"""
    aujourd_hui = timezone.now().date()
    debut_mois = aujourd_hui.replace(day=1)
    debut_semaine = aujourd_hui - timedelta(days=aujourd_hui.weekday())
    
    # ===================
    # VENTES DU JOUR
    # ===================
    ventes_jour = Vente.objects.filter(
        date_vente__date=aujourd_hui,
        statut='validee'
    )
    
    ca_jour = ventes_jour.aggregate(total=Sum('montant_ttc'))['total'] or 0
    nb_ventes_jour = ventes_jour.count()
    panier_moyen = ca_jour / nb_ventes_jour if nb_ventes_jour > 0 else 0
    
    # ===================
    # VENTES DU MOIS
    # ===================
    ventes_mois = Vente.objects.filter(
        date_vente__date__gte=debut_mois,
        statut='validee'
    )
    
    ca_mois = ventes_mois.aggregate(total=Sum('montant_ttc'))['total'] or 0
    nb_ventes_mois = ventes_mois.count()
    
    # ===================
    # COMPARAISON AVEC HIER
    # ===================
    hier = aujourd_hui - timedelta(days=1)
    ventes_hier = Vente.objects.filter(
        date_vente__date=hier,
        statut='validee'
    )
    ca_hier = ventes_hier.aggregate(total=Sum('montant_ttc'))['total'] or 0
    
    evolution_ca = 0
    if ca_hier > 0:
        evolution_ca = ((ca_jour - ca_hier) / ca_hier) * 100
    
    # ===================
    # ALERTES DE STOCK
    # ===================
    alertes_stock = AlerteStock.objects.filter(active=True).count()
    
    stocks_faibles = Stock.objects.filter(
        quantite_disponible__lte=F('quantite_minimale')
    ).count()
    
    stocks_rupture = Stock.objects.filter(quantite_disponible=0).count()
    
    # ===================
    # COMMANDES EN ATTENTE
    # ===================
    commandes_attente = Commande.objects.filter(
        statut__in=['validee', 'en_preparation']
    ).count()
    
    # ===================
    # NOUVEAUX CLIENTS
    # ===================
    nouveaux_clients_mois = Client.objects.filter(
        date_creation__gte=debut_mois
    ).count()
    
    # ===================
    # TOP 10 PRODUITS VENDUS
    # ===================
    from django.db.models import Sum as DbSum
    
    top_produits = Produit.objects.filter(
        lignevente__vente__date_vente__date__gte=debut_mois,
        lignevente__vente__statut='validee'
    ).annotate(
        quantite_vendue=DbSum('lignevente__quantite'),
        chiffre_affaires=DbSum('lignevente__montant_total')
    ).order_by('-chiffre_affaires')[:10]
    
    # ===================
    # VENTES PAR JOUR (7 derniers jours)
    # ===================
    ventes_7_jours = []
    for i in range(6, -1, -1):
        date = aujourd_hui - timedelta(days=i)
        ventes = Vente.objects.filter(
            date_vente__date=date,
            statut='validee'
        )
        ca = ventes.aggregate(total=Sum('montant_ttc'))['total'] or 0
        
        ventes_7_jours.append({
            'date': date.strftime('%d/%m'),
            'montant': float(ca),
            'nombre': ventes.count()
        })
    
    # ===================
    # SESSIONS DE CAISSE OUVERTES
    # ===================
    sessions_ouvertes = SessionCaisse.objects.filter(
        statut='ouverte',
        date_ouverture__date=aujourd_hui
    ).select_related('caisse', 'caissier').count()
    
    # ===================
    # DERNIÈRES VENTES
    # ===================
    dernieres_ventes = Vente.objects.filter(
        statut='validee'
    ).select_related('client', 'caissier').order_by('-date_vente')[:10]
    
    context = {
        # Ventes
        'ca_jour': ca_jour,
        'nb_ventes_jour': nb_ventes_jour,
        'panier_moyen': panier_moyen,
        'ca_mois': ca_mois,
        'nb_ventes_mois': nb_ventes_mois,
        'evolution_ca': evolution_ca,
        
        # Stocks
        'alertes_stock': alertes_stock,
        'stocks_faibles': stocks_faibles,
        'stocks_rupture': stocks_rupture,
        
        # Commandes et clients
        'commandes_attente': commandes_attente,
        'nouveaux_clients_mois': nouveaux_clients_mois,
        
        # Top produits
        'top_produits': top_produits,
        
        # Graphiques
        'ventes_7_jours': json.dumps(ventes_7_jours),
        
        # Autres
        'sessions_ouvertes': sessions_ouvertes,
        'dernieres_ventes': dernieres_ventes,
        
        # Date
        'aujourd_hui': aujourd_hui,
    }
    
    return render(request, 'dashboard/dashboard.html', context)


@login_required
def statistiques_ventes(request):
    """Statistiques détaillées des ventes"""
    # Période sélectionnée
    periode = request.GET.get('periode', 'mois')
    aujourd_hui = timezone.now().date()
    
    if periode == 'jour':
        date_debut = aujourd_hui
        date_fin = aujourd_hui
    elif periode == 'semaine':
        date_debut = aujourd_hui - timedelta(days=aujourd_hui.weekday())
        date_fin = aujourd_hui
    elif periode == 'mois':
        date_debut = aujourd_hui.replace(day=1)
        date_fin = aujourd_hui
    else:  # année
        date_debut = aujourd_hui.replace(month=1, day=1)
        date_fin = aujourd_hui
    
    # Ventes de la période
    ventes = Vente.objects.filter(
        date_vente__date__gte=date_debut,
        date_vente__date__lte=date_fin,
        statut='validee'
    )
    
    # Statistiques globales
    stats = {
        'nombre_ventes': ventes.count(),
        'ca_total': ventes.aggregate(total=Sum('montant_ttc'))['total'] or 0,
        'panier_moyen': ventes.aggregate(avg=Avg('montant_ttc'))['avg'] or 0,
        'ca_ht': ventes.aggregate(total=Sum('montant_ht'))['total'] or 0,
        'tva': ventes.aggregate(total=Sum('montant_tva'))['total'] or 0,
    }
    
    # Par mode de paiement
    from paiements.models import Paiement
    paiements_stats = Paiement.objects.filter(
        vente__in=ventes,
        statut='valide'
    ).values('mode_paiement__nom').annotate(
        montant=Sum('montant')
    )
    
    # Par catégorie de produit
    from produits.models import Categorie
    categories_stats = Categorie.objects.filter(
        produits__lignevente__vente__in=ventes
    ).annotate(
        ca=Sum('produits__lignevente__montant_total'),
        quantite=Sum('produits__lignevente__quantite')
    ).order_by('-ca')[:10]
    
    context = {
        'periode': periode,
        'date_debut': date_debut,
        'date_fin': date_fin,
        'stats': stats,
        'paiements_stats': paiements_stats,
        'categories_stats': categories_stats,
    }
    
    return render(request, 'dashboard/statistiques_ventes.html', context)


@login_required
def statistiques_stocks(request):
    """Statistiques des stocks"""
    # Valeur totale du stock
    from django.db.models import F, DecimalField
    from django.db.models.functions import Coalesce
    
    valeur_stock = Stock.objects.aggregate(
        valeur=Sum(
            F('quantite_disponible') * F('produit__prix_achat'),
            output_field=DecimalField()
        )
    )['valeur'] or 0
    
    # Stocks par catégorie
    from produits.models import Categorie
    stocks_categories = Categorie.objects.annotate(
        quantite=Sum('produits__stocks__quantite_disponible'),
        valeur=Sum(
            F('produits__stocks__quantite_disponible') * F('produits__prix_achat'),
            output_field=DecimalField()
        )
    ).order_by('-valeur')
    
    # Alertes
    alertes = {
        'faible': Stock.objects.filter(
            quantite_disponible__lte=F('quantite_minimale'),
            quantite_disponible__gt=0
        ).count(),
        'rupture': Stock.objects.filter(quantite_disponible=0).count(),
        'surstockage': Stock.objects.filter(
            quantite_disponible__gte=F('quantite_maximale')
        ).count(),
    }
    
    # Produits à commander en priorité
    produits_commander = Stock.objects.filter(
        quantite_disponible__lte=F('quantite_minimale')
    ).select_related('produit').order_by('quantite_disponible')[:20]
    
    context = {
        'valeur_stock': valeur_stock,
        'stocks_categories': stocks_categories,
        'alertes': alertes,
        'produits_commander': produits_commander,
    }
    
    return render(request, 'dashboard/statistiques_stocks.html', context)


@login_required
def statistiques_clients(request):
    """Statistiques des clients"""
    # Nombre total de clients
    total_clients = Client.objects.filter(actif=True).count()
    
    # Nouveaux clients ce mois
    aujourd_hui = timezone.now().date()
    debut_mois = aujourd_hui.replace(day=1)
    nouveaux_mois = Client.objects.filter(
        date_creation__gte=debut_mois
    ).count()
    
    # Clients par segment
    from clients.models import SegmentClient
    clients_par_segment = SegmentClient.objects.annotate(
        nombre=Count('clients')
    ).order_by('-nombre')
    
    # Top 20 clients (CA)
    top_clients = Client.objects.annotate(
        ca_total=Sum('ventes__montant_ttc', filter=Q(ventes__statut='validee'))
    ).order_by('-ca_total')[:20]
    
    # Répartition géographique
    clients_par_ville = Client.objects.values('ville').annotate(
        nombre=Count('id')
    ).order_by('-nombre')[:10]
    
    context = {
        'total_clients': total_clients,
        'nouveaux_mois': nouveaux_mois,
        'clients_par_segment': clients_par_segment,
        'top_clients': top_clients,
        'clients_par_ville': clients_par_ville,
    }
    
    return render(request, 'dashboard/statistiques_clients.html', context)


@login_required
def api_ventes_graphique(request):
    """API pour les données du graphique de ventes"""
    periode = request.GET.get('periode', '7jours')
    aujourd_hui = timezone.now().date()
    
    if periode == '7jours':
        jours = 7
    elif periode == '30jours':
        jours = 30
    else:  # 12mois
        jours = 365
    
    donnees = []
    for i in range(jours - 1, -1, -1):
        date = aujourd_hui - timedelta(days=i)
        ventes = Vente.objects.filter(
            date_vente__date=date,
            statut='validee'
        )
        
        ca = ventes.aggregate(total=Sum('montant_ttc'))['total'] or 0
        
        donnees.append({
            'date': date.strftime('%d/%m/%Y'),
            'montant': float(ca),
            'nombre': ventes.count()
        })
    
    return JsonResponse({'donnees': donnees})


@login_required
def export_rapport_journalier(request):
    """Exporter le rapport journalier en PDF"""
    from django.http import HttpResponse
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import cm
    
    aujourd_hui = timezone.now().date()
    
    # Récupérer les données
    ventes_jour = Vente.objects.filter(
        date_vente__date=aujourd_hui,
        statut='validee'
    )
    
    ca_jour = ventes_jour.aggregate(total=Sum('montant_ttc'))['total'] or 0
    nb_ventes = ventes_jour.count()
    
    # Créer le PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="rapport_{aujourd_hui}.pdf"'
    
    p = canvas.Canvas(response, pagesize=A4)
    width, height = A4
    
    # Titre
    p.setFont("Helvetica-Bold", 16)
    p.drawString(2*cm, height - 2*cm, f"Rapport Journalier - {aujourd_hui}")
    
    # Contenu
    y = height - 4*cm
    p.setFont("Helvetica", 12)
    
    p.drawString(2*cm, y, f"Chiffre d'affaires : {ca_jour:.2f} HTG")
    y -= 0.7*cm
    p.drawString(2*cm, y, f"Nombre de ventes : {nb_ventes}")
    y -= 0.7*cm
    
    if nb_ventes > 0:
        p.drawString(2*cm, y, f"Panier moyen : {ca_jour/nb_ventes:.2f} HTG")
    
    p.showPage()
    p.save()
    
    return response