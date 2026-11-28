# ============= fournisseurs/views.py =============
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from .models import Fournisseur, CommandeAchat, LigneCommandeAchat, ReceptionMarchandise
from .forms import FournisseurForm, CommandeAchatForm

@login_required
def liste_fournisseurs(request):
    fournisseurs = Fournisseur.objects.filter(statut='actif')
    
    query = request.GET.get('q')
    if query:
        fournisseurs = fournisseurs.filter(
            Q(nom_entreprise__icontains=query) | Q(code_fournisseur__icontains=query)
        )
    
    paginator = Paginator(fournisseurs.order_by('nom_entreprise'), 50)
    page = request.GET.get('page')
    fournisseurs_page = paginator.get_page(page)
    
    context = {'fournisseurs': fournisseurs_page}
    return render(request, 'fournisseurs/liste.html', context)

@login_required
def detail_fournisseur(request, pk):
    fournisseur = get_object_or_404(
        Fournisseur.objects.prefetch_related('commandes', 'factures'),
        pk=pk
    )
    context = {'fournisseur': fournisseur}
    return render(request, 'fournisseurs/detail.html', context)

@login_required
@permission_required('fournisseurs.add_fournisseur')
def creer_fournisseur(request):
    if request.method == 'POST':
        form = FournisseurForm(request.POST)
        if form.is_valid():
            fournisseur = form.save(commit=False)
            fournisseur.cree_par = request.user
            fournisseur.save()
            messages.success(request, f'Fournisseur {fournisseur.nom_entreprise} créé.')
            return redirect('fournisseurs:detail', pk=fournisseur.pk)
    else:
        form = FournisseurForm()
    
    return render(request, 'fournisseurs/form.html', {'form': form})

@login_required
def liste_commandes_achat(request):
    commandes = CommandeAchat.objects.select_related('fournisseur').order_by('-date_commande')
    
    statut = request.GET.get('statut')
    if statut:
        commandes = commandes.filter(statut=statut)
    
    paginator = Paginator(commandes, 50)
    page = request.GET.get('page')
    commandes_page = paginator.get_page(page)
    
    context = {'commandes': commandes_page}
    return render(request, 'fournisseurs/commandes_liste.html', context)

@login_required
def detail_commande_achat(request, pk):
    commande = get_object_or_404(
        CommandeAchat.objects.prefetch_related('lignes__produit'),
        pk=pk
    )
    context = {'commande': commande}
    return render(request, 'fournisseurs/commande_detail.html', context)

@login_required
@permission_required('fournisseurs.add_commandeachat')
def creer_commande_achat(request):
    if request.method == 'POST':
        form = CommandeAchatForm(request.POST)
        if form.is_valid():
            commande = form.save(commit=False)
            commande.cree_par = request.user
            commande.save()
            messages.success(request, f'Commande {commande.numero_commande} créée.')
            return redirect('fournisseurs:commande_detail', pk=commande.pk)
    else:
        form = CommandeAchatForm()
    
    return render(request, 'fournisseurs/commande_form.html', {'form': form})

