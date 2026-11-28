from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.utils import timezone
from .models import JournalVentes, JournalAchats, BilanJournalier, BilanMensuel, Charge
from .forms import ChargeForm

@login_required
def dashboard_comptabilite(request):
    today = timezone.now().date()
    
    # Bilan du jour
    bilan_jour = BilanJournalier.objects.filter(date=today).first()
    
    # Bilans récents
    bilans_recents = BilanJournalier.objects.order_by('-date')[:10]
    
    context = {
        'bilan_jour': bilan_jour,
        'bilans_recents': bilans_recents,
    }
    return render(request, 'comptabilite/dashboard.html', context)

@login_required
def journal_ventes(request):
    journaux = JournalVentes.objects.order_by('-date')
    
    date_debut = request.GET.get('date_debut')
    if date_debut:
        journaux = journaux.filter(date__gte=date_debut)
    
    date_fin = request.GET.get('date_fin')
    if date_fin:
        journaux = journaux.filter(date__lte=date_fin)
    
    context = {'journaux': journaux[:30]}
    return render(request, 'comptabilite/journal_ventes.html', context)

@login_required
def journal_achats(request):
    journaux = JournalAchats.objects.order_by('-date')[:30]
    context = {'journaux': journaux}
    return render(request, 'comptabilite/journal_achats.html', context)

@login_required
def bilan_journalier(request):
    bilans = BilanJournalier.objects.order_by('-date')[:30]
    context = {'bilans': bilans}
    return render(request, 'comptabilite/bilan_journalier.html', context)

@login_required
def bilan_mensuel(request):
    bilans = BilanMensuel.objects.order_by('-annee', '-mois')[:12]
    context = {'bilans': bilans}
    return render(request, 'comptabilite/bilan_mensuel.html', context)

@login_required
def liste_charges(request):
    charges = Charge.objects.order_by('-date_charge')
    
    categorie = request.GET.get('categorie')
    if categorie:
        charges = charges.filter(categorie=categorie)
    
    context = {'charges': charges[:50]}
    return render(request, 'comptabilite/charges_liste.html', context)