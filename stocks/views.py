from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import Q, Sum, F, Count
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.utils import timezone
from .models import Stock, Entrepot, Rayon, MouvementStock, AlerteStock, StockPeremption
from .forms import StockForm, MouvementStockForm, EntrepotForm, RayonForm, TransfertStockForm
from produits.models import Produit
from .models import Rayon, Entrepot,VarianteProduit

@login_required
@permission_required('stocks.add_stock')
def creer_stock(request):
    """Créer un nouveau stock"""
    if request.method == 'POST':
        form = StockForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Stock créé avec succès.")
            return redirect('stocks:liste_stocks')
    else:
        form = StockForm()
    
    context = {
        'form': form,
        'produits': Produit.objects.filter(actif=True).order_by('nom'),
        'entrepots': Entrepot.objects.filter(actif=True).order_by('nom'),
    }

    return render(request, 'stocks/creer.html', context)

@login_required
def liste_stocks(request):
    """Liste des stocks avec filtres"""
    stocks = Stock.objects.select_related('produit', 'entrepot', 'rayon').all()
    
    # Filtres
    entrepot_id = request.GET.get('entrepot')
    if entrepot_id:
        stocks = stocks.filter(entrepot_id=entrepot_id)
    
    alerte = request.GET.get('alerte')
    if alerte == 'faible':
        stocks = stocks.filter(quantite_disponible__lte=F('quantite_minimale'))
    elif alerte == 'rupture':
        stocks = stocks.filter(quantite_disponible=0)
    
    # Recherche
    query = request.GET.get('q')
    if query:
        stocks = stocks.filter(
            Q(produit__nom__icontains=query) |
            Q(produit__reference__icontains=query) |
            Q(produit__code_barre__icontains=query)
        )
    
    # Tri
    tri = request.GET.get('tri', 'produit__nom')
    stocks = stocks.order_by(tri)
    
    # Pagination
    paginator = Paginator(stocks, 50)
    page = request.GET.get('page')
    stocks_page = paginator.get_page(page)
    
    # Statistiques
    stats = {
        'total_stocks': stocks.count(),
        'valeur_totale': sum(s.valeur_stock() for s in stocks),
        'stocks_alerte': stocks.filter(quantite_disponible__lte=F('quantite_minimale')).count(),
        'stocks_rupture': stocks.filter(quantite_disponible=0).count(),
    }
    
    context = {
        'stocks': stocks_page,
        'entrepots': Entrepot.objects.filter(actif=True),
        'stats': stats,
        'query': query,
    }
    
    return render(request, 'stocks/liste.html', context)


@login_required
def detail_stock(request, pk):
    """Détail d'un stock"""
    stock = get_object_or_404(Stock.objects.select_related('produit', 'entrepot', 'rayon'), pk=pk)
    
    # Historique des mouvements
    mouvements = stock.mouvements.select_related('utilisateur').order_by('-date_mouvement')[:20]
    
    # Alertes actives
    alertes = stock.alertes.filter(active=True)
    
    context = {
        'stock': stock,
        'mouvements': mouvements,
        'alertes': alertes,
        'valeur_stock': stock.valeur_stock(),
    }
    
    return render(request, 'stocks/detail.html', context)

@login_required
@permission_required('stocks.change_stock')
def update_stock(request, pk):
    stock = get_object_or_404(Stock, pk=pk)
    form = StockForm(request.POST or None, instance=stock)
    if form.is_valid():
        form.save()
        messages.success(request, 'Stock mis à jour.')
        return redirect('stocks:detail', pk=stock.pk)
    return render(request, 'stocks/update.html', {'stock': stock, 'form': form})

@login_required
@permission_required('stocks.add_mouvementstock')
def mouvement_stock(request, pk, type_mouvement):
    """Enregistrer une entrée ou sortie de stock"""
    stock = get_object_or_404(Stock, pk=pk)
    
    if type_mouvement not in ('entree', 'sortie'):
        raise Http404
    
    if request.method == 'POST':
        form = MouvementStockForm(request.POST)
        if form.is_valid():
            quantite = form.cleaned_data['quantite']
            motif = form.cleaned_data['motif']
            reference = form.cleaned_data.get('reference_document', '')

            # Vérification uniquement pour les sorties
            if type_mouvement == 'sortie' and quantite > stock.quantite_disponible:
                messages.error(request, f'Stock insuffisant. Disponible: {stock.quantite_disponible}')
                return redirect('stocks:mouvement', pk=pk, type_mouvement='sortie')

            # Mise à jour du stock
            quantite_avant = stock.quantite_disponible
            if type_mouvement == 'entree':
                stock.quantite_disponible += quantite
                stock.date_derniere_entree = timezone.now()
            else:
                stock.quantite_disponible -= quantite
                stock.date_derniere_sortie = timezone.now()
            stock.save()

            MouvementStock.objects.create(
                stock=stock,
                type_mouvement=type_mouvement,
                quantite=quantite,
                quantite_avant=quantite_avant,
                quantite_apres=stock.quantite_disponible,
                motif=motif,
                reference_document=reference,
                cout_unitaire=stock.produit.prix_achat,
                utilisateur=request.user
            )

            # Alerte stock faible (uniquement après une sortie)
            if type_mouvement == 'sortie' and stock.en_alerte():
                AlerteStock.objects.get_or_create(
                    stock=stock,
                    active=True,
                    defaults={
                        'niveau': 'critique' if stock.en_rupture() else 'moyen',
                        'message': f'Stock faible pour {stock.produit.nom}'
                    }
                )

            action_label = 'Entrée' if type_mouvement == 'entree' else 'Sortie'
            messages.success(request, f'{action_label} de {quantite} unités enregistrée avec succès.')
            return redirect('stocks:detail', pk=stock.pk)
    else:
        form = MouvementStockForm(initial={'type_mouvement': type_mouvement})

    context = {
        'stock': stock,
        'form': form,
        'action': 'Entrée de stock' if type_mouvement == 'entree' else 'Sortie de stock',
    }

    return render(request, 'stocks/mouvement_stock.html', context)


@login_required
@permission_required('stocks.add_mouvementstock')
def transfert_stock(request):
    """Transférer du stock entre entrepôts"""
    if request.method == 'POST':
        form = TransfertStockForm(request.POST)
        if form.is_valid():
            stock_source = form.cleaned_data['stock_source']
            entrepot_destination = form.cleaned_data['entrepot_destination']
            quantite = form.cleaned_data['quantite']
            motif = form.cleaned_data['motif']
            
            # Vérifier disponibilité
            if quantite > stock_source.quantite_disponible:
                messages.error(request, 'Stock source insuffisant.')
                return redirect('stocks:transfert')
            
            # Créer ou récupérer le stock destination
            stock_destination, created = Stock.objects.get_or_create(
                produit=stock_source.produit,
                entrepot=entrepot_destination,
                defaults={
                    'quantite_disponible': 0,
                    'quantite_minimale': stock_source.quantite_minimale,
                    'quantite_maximale': stock_source.quantite_maximale,
                }
            )
            
            # Sortie du stock source
            quantite_avant_source = stock_source.quantite_disponible
            stock_source.quantite_disponible -= quantite
            stock_source.save()
            
            MouvementStock.objects.create(
                stock=stock_source,
                type_mouvement='transfert',
                quantite=quantite,
                quantite_avant=quantite_avant_source,
                quantite_apres=stock_source.quantite_disponible,
                motif=f'Transfert vers {entrepot_destination.nom}: {motif}',
                utilisateur=request.user,
                stock_destination=stock_destination
            )
            
            # Entrée dans le stock destination
            quantite_avant_dest = stock_destination.quantite_disponible
            stock_destination.quantite_disponible += quantite
            stock_destination.save()
            
            MouvementStock.objects.create(
                stock=stock_destination,
                type_mouvement='transfert',
                quantite=quantite,
                quantite_avant=quantite_avant_dest,
                quantite_apres=stock_destination.quantite_disponible,
                motif=f'Transfert depuis {stock_source.entrepot.nom}: {motif}',
                utilisateur=request.user
            )
            
            messages.success(request, f'Transfert de {quantite} unités effectué avec succès.')
            return redirect('stocks:liste_stocks')
    else:
        form = TransfertStockForm()
    
    return render(request, 'stocks/transfert_form.html', {'form': form})


@login_required
def alertes_stock(request):
    """Liste des alertes de stock"""
    alertes = AlerteStock.objects.filter(active=True).select_related('stock__produit', 'stock__entrepot')
    
    niveau = request.GET.get('niveau')
    if niveau:
        alertes = alertes.filter(niveau=niveau)
    
    context = {
        'alertes': alertes,
        'total_alertes': alertes.count(),
    }
    
    return render(request, 'stocks/alertes.html', context)


@login_required
@permission_required('stocks.change_alertestock')
def resoudre_alerte(request, pk):
    """Marquer une alerte comme résolue"""
    alerte = get_object_or_404(AlerteStock, pk=pk)
    
    alerte.active = False
    alerte.date_resolution = timezone.now()
    alerte.resolu_par = request.user
    alerte.save()
    
    messages.success(request, 'Alerte résolue.')
    return redirect('stocks:alertes')


@login_required
def produits_perimes(request):
    """Liste des produits périmés ou bientôt périmés"""
    today = timezone.now().date()
    
    perimes = StockPeremption.objects.filter(
        date_expiration__lte=today,
        traite=False
    ).select_related('stock__produit')
    
    bientot_perimes = StockPeremption.objects.filter(
        date_expiration__gt=today,
        date_expiration__lte=today + timezone.timedelta(days=30),
        traite=False
    ).select_related('stock__produit')
    
    context = {
        'perimes': perimes,
        'bientot_perimes': bientot_perimes,
    }
    
    return render(request, 'stocks/peremption.html', context)


@login_required
def liste_entrepots(request):
    """Liste des entrepôts"""
    entrepots = Entrepot.objects.annotate(
        nombre_stocks=Count('stocks'),
        valeur_totale=Sum(F('stocks__quantite_disponible') * F('stocks__produit__prix_achat'))
    )
    
    context = {'entrepots': entrepots}
    return render(request, 'stocks/entrepots_liste.html', context)


@login_required
@permission_required('stocks.add_entrepot')
def creer_entrepot(request):
    """Créer un entrepôt"""
    if request.method == 'POST':
        form = EntrepotForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Entrepôt créé avec succès.')
            return redirect('stocks:entrepots')
    else:
        form = EntrepotForm()
    
    return render(request, 'stocks/entrepot_form.html', {'form': form})


@login_required
def stock_info_ajax(request, pk):
    """Informations d'un stock en AJAX"""
    stock = get_object_or_404(Stock, pk=pk)
    
    data = {
        'id': stock.id,
        'produit': stock.produit.nom,
        'entrepot': stock.entrepot.nom,
        'quantite_disponible': stock.quantite_disponible,
        'quantite_minimale': stock.quantite_minimale,
        'en_alerte': stock.en_alerte(),
        'valeur': float(stock.valeur_stock()),
    }
    
    return JsonResponse(data)


@login_required
def statistiques_stocks(request):
    """Statistiques des stocks"""
    from django.db.models import DecimalField
    
    # Stats globales
    stats = {
        'total_produits': Stock.objects.values('produit').distinct().count(),
        'total_entrepots': Entrepot.objects.filter(actif=True).count(),
        'valeur_totale': Stock.objects.aggregate(
            valeur=Sum(F('quantite_disponible') * F('produit__prix_achat'), output_field=DecimalField())
        )['valeur'] or 0,
        'stocks_alerte': Stock.objects.filter(quantite_disponible__lte=F('quantite_minimale')).count(),
    }
    
    # Stocks par entrepôt
    stocks_entrepots = Entrepot.objects.annotate(
        nombre_produits=Count('stocks'),
        valeur=Sum(F('stocks__quantite_disponible') * F('stocks__produit__prix_achat'), output_field=DecimalField())
    ).filter(actif=True)
    
    # Mouvements récents
    mouvements_recents = MouvementStock.objects.select_related(
        'stock__produit', 'utilisateur'
    ).order_by('-date_mouvement')[:10]
    
    context = {
        'stats': stats,
        'stocks_entrepots': stocks_entrepots,
        'mouvements_recents': mouvements_recents,
    }
    
    return render(request, 'stocks/statistiques.html', context)



@login_required
def get_variantes_ajax(request):
    produit_id = request.GET.get('produit_id')
    variantes = []
    if produit_id:
        variantes = VarianteProduit.objects.filter(produit_id=produit_id).values('id', 'valeur')
    return JsonResponse(list(variantes), safe=False)





@login_required
def get_rayons_ajax(request):
    entrepot_id = request.GET.get('entrepot_id')
    rayons = []
    if entrepot_id:
        rayons = Rayon.objects.filter(entrepot_id=entrepot_id, actif=True).values('id', 'nom', 'code')
    return JsonResponse(list(rayons), safe=False)

