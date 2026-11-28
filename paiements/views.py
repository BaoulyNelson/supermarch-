from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count
from django.core.paginator import Paginator
from .models import Paiement, ModePaiement, Remboursement

@login_required
def liste_paiements(request):
    paiements = Paiement.objects.select_related('vente', 'mode_paiement').order_by('-date_paiement')
    
    mode_id = request.GET.get('mode')
    if mode_id:
        paiements = paiements.filter(mode_paiement_id=mode_id)
    
    statut = request.GET.get('statut')
    if statut:
        paiements = paiements.filter(statut=statut)
    
    paginator = Paginator(paiements, 50)
    page = request.GET.get('page')
    paiements_page = paginator.get_page(page)
    
    stats = {
        'total': paiements.filter(statut='valide').aggregate(total=Sum('montant'))['total'] or 0,
        'nombre': paiements.filter(statut='valide').count(),
    }
    
    context = {'paiements': paiements_page, 'stats': stats}
    return render(request, 'paiements/liste.html', context)

@login_required
def detail_paiement(request, pk):
    paiement = get_object_or_404(Paiement, pk=pk)
    context = {'paiement': paiement}
    return render(request, 'paiements/detail.html', context)

@login_required
def liste_modes_paiement(request):
    modes = ModePaiement.objects.filter(actif=True).annotate(
        nombre_paiements=Count('paiement'),
        montant_total=Sum('paiement__montant')
    )
    context = {'modes': modes}
    return render(request, 'paiements/modes_liste.html', context)