from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.utils import timezone
from .models import Inventaire, LigneInventaire, AjustementStock, ControleQualite, RapportInventaire
from .forms import (
    InventaireForm, ComptageForm,
    AjustementForm, ControleQualiteForm, RapportInventaireForm
)


# ═══════════════════════════════════════════
#  INVENTAIRES
# ═══════════════════════════════════════════

@login_required
def liste_inventaires(request):
    inventaires = Inventaire.objects.select_related('entrepot', 'responsable').order_by('-date_creation')

    statut = request.GET.get('statut')
    if statut:
        inventaires = inventaires.filter(statut=statut)

    context = {'inventaires': inventaires[:50]}
    return render(request, 'inventaire/liste.html', context)


@login_required
def detail_inventaire(request, pk):
    inventaire = get_object_or_404(
        Inventaire.objects.prefetch_related('lignes__stock__produit'),
        pk=pk
    )
    lignes = inventaire.lignes.all()
    context = {'inventaire': inventaire, 'lignes': lignes}
    return render(request, 'inventaire/detail.html', context)


@login_required
@permission_required('inventaire.add_inventaire')
def creer_inventaire(request):
    if request.method == 'POST':
        form = InventaireForm(request.POST)
        if form.is_valid():
            inventaire = form.save(commit=False)
            inventaire.responsable = request.user
            inventaire.save()
            form.save_m2m()

            from stocks.models import Stock
            stocks = Stock.objects.filter(entrepot=inventaire.entrepot)
            for stock in stocks:
                LigneInventaire.objects.create(
                    inventaire=inventaire,
                    stock=stock,
                    quantite_theorique=stock.quantite_disponible
                )
            inventaire.nombre_lignes_total = stocks.count()
            inventaire.save()

            messages.success(request, f'Inventaire {inventaire.numero_inventaire} créé avec succès.')
            return redirect('inventaire:detail', pk=inventaire.pk)
    else:
        form = InventaireForm()
    return render(request, 'inventaire/creer.html', {'form': form})


@login_required
@permission_required('inventaire.change_inventaire')
def update_inventaire(request, pk):
    inventaire = get_object_or_404(Inventaire, pk=pk)

    if inventaire.statut == 'valide':
        messages.error(request, 'Un inventaire validé ne peut plus être modifié.')
        return redirect('inventaire:detail', pk=pk)

    if request.method == 'POST':
        form = InventaireForm(request.POST, instance=inventaire)
        if form.is_valid():
            form.save()
            messages.success(request, 'Inventaire modifié avec succès.')
            return redirect('inventaire:detail', pk=inventaire.pk)
    else:
        form = InventaireForm(instance=inventaire)

    return render(request, 'inventaire/update.html', {
        'form': form,
        'inventaire': inventaire,
    })


@login_required
def demarrer_inventaire(request, pk):
    inventaire = get_object_or_404(Inventaire, pk=pk)
    if inventaire.statut != 'planifie':
        messages.error(request, 'Cet inventaire ne peut pas être démarré.')
        return redirect('inventaire:detail', pk=pk)
    inventaire.statut = 'en_cours'
    inventaire.date_debut = timezone.now()
    inventaire.save()
    messages.success(request, 'Inventaire démarré.')
    return redirect('inventaire:detail', pk=pk)


@login_required
def terminer_inventaire(request, pk):
    inventaire = get_object_or_404(Inventaire, pk=pk)
    if inventaire.statut != 'en_cours':
        messages.error(request, 'Cet inventaire n\'est pas en cours.')
        return redirect('inventaire:detail', pk=pk)
    inventaire.statut = 'termine'
    inventaire.date_fin = timezone.now()
    inventaire.calculer_statistiques()
    messages.success(request, 'Inventaire terminé.')
    return redirect('inventaire:detail', pk=pk)


@login_required
def valider_inventaire(request, pk):
    inventaire = get_object_or_404(Inventaire, pk=pk)
    if inventaire.statut != 'termine':
        messages.error(request, 'L\'inventaire doit être terminé avant validation.')
        return redirect('inventaire:detail', pk=pk)
    inventaire.statut = 'valide'
    inventaire.save()
    messages.success(request, 'Inventaire validé.')
    return redirect('inventaire:detail', pk=pk)


# ═══════════════════════════════════════════
#  LIGNES D'INVENTAIRE
# ═══════════════════════════════════════════

@login_required
def compter_ligne(request, pk):
    ligne = get_object_or_404(LigneInventaire, pk=pk)

    if request.method == 'POST':
        form = ComptageForm(request.POST, request.FILES, instance=ligne)
        if form.is_valid():
            ligne = form.save(commit=False)
            ligne.comptee_par = request.user
            ligne.date_comptage = timezone.now()
            ligne.statut = 'compte'
            ligne.save()
            messages.success(request, 'Comptage enregistré.')
            return redirect('inventaire:detail', pk=ligne.inventaire.pk)
    else:
        form = ComptageForm(instance=ligne)

    return render(request, 'inventaire/comptage_form.html', {'form': form, 'ligne': ligne})


@login_required
def verifier_ligne(request, pk):
    ligne = get_object_or_404(LigneInventaire, pk=pk)
    if ligne.statut not in ['compte', 'verifie']:
        messages.error(request, 'Cette ligne doit d\'abord être comptée.')
        return redirect('inventaire:detail', pk=ligne.inventaire.pk)
    ligne.verifiee_par = request.user
    ligne.date_verification = timezone.now()
    ligne.statut = 'verifie'
    ligne.save()
    messages.success(request, 'Ligne vérifiée.')
    return redirect('inventaire:detail', pk=ligne.inventaire.pk)


# ═══════════════════════════════════════════
#  AJUSTEMENTS DE STOCK
# ═══════════════════════════════════════════

@login_required
def liste_ajustements(request):
    ajustements = AjustementStock.objects.select_related(
        'stock__produit', 'effectue_par', 'approuve_par'
    ).order_by('-date_ajustement')[:100]
    context = {'ajustements': ajustements}
    return render(request, 'inventaire/ajustements_liste.html', context)


@login_required
def detail_ajustement(request, pk):
    ajustement = get_object_or_404(AjustementStock, pk=pk)
    context = {'ajustement': ajustement}
    return render(request, 'inventaire/ajustement_detail.html', context)


@login_required
@permission_required('inventaire.add_ajustementstock')
def creer_ajustement(request):
    if request.method == 'POST':
        form = AjustementForm(request.POST, request.FILES)
        if form.is_valid():
            ajustement = form.save(commit=False)
            stock = ajustement.stock
            ajustement.quantite_avant = stock.quantite_disponible
            ajustement.quantite_apres = stock.quantite_disponible + ajustement.quantite_ajustement
            ajustement.effectue_par = request.user

            # Vérifier que le stock ne passe pas en négatif
            if ajustement.quantite_apres < 0:
                form.add_error('quantite_ajustement',
                               f'Stock insuffisant. Disponible : {stock.quantite_disponible}')
            else:
                ajustement.save()
                # Mettre à jour le stock
                stock.quantite_disponible = ajustement.quantite_apres
                stock.save()
                messages.success(request, f'Ajustement {ajustement.numero_ajustement} créé.')
                return redirect('inventaire:detail_ajustement', pk=ajustement.pk)
    else:
        form = AjustementForm()

    return render(request, 'inventaire/ajustement_form.html', {
        'form': form,
        'action': 'Nouvel ajustement',
    })


@login_required
@permission_required('inventaire.change_ajustementstock')
def update_ajustement(request, pk):
    ajustement = get_object_or_404(AjustementStock, pk=pk)

    if ajustement.approuve_par:
        messages.error(request, 'Un ajustement approuvé ne peut plus être modifié.')
        return redirect('inventaire:detail_ajustement', pk=pk)

    if request.method == 'POST':
        form = AjustementForm(request.POST, request.FILES, instance=ajustement)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ajustement modifié.')
            return redirect('inventaire:detail_ajustement', pk=ajustement.pk)
    else:
        form = AjustementForm(instance=ajustement)

    return render(request, 'inventaire/ajustement_form.html', {
        'form': form,
        'ajustement': ajustement,
        'action': 'Modifier l\'ajustement',
    })


# ═══════════════════════════════════════════
#  CONTRÔLES QUALITÉ
# ═══════════════════════════════════════════

@login_required
def liste_controles(request):
    controles = ControleQualite.objects.select_related(
        'inventaire', 'ligne_inventaire__stock__produit', 'controleur'
    ).order_by('-date_controle')

    inventaire_id = request.GET.get('inventaire')
    if inventaire_id:
        controles = controles.filter(inventaire_id=inventaire_id)

    resultat = request.GET.get('resultat')
    if resultat:
        controles = controles.filter(resultat=resultat)

    context = {
        'controles': controles[:100],
        'inventaires': Inventaire.objects.order_by('-date_creation')[:20],
    }
    return render(request, 'inventaire/controles_liste.html', context)


@login_required
def detail_controle(request, pk):
    controle = get_object_or_404(
        ControleQualite.objects.select_related(
            'inventaire', 'ligne_inventaire__stock__produit', 'controleur'
        ),
        pk=pk
    )
    return render(request, 'inventaire/controle_detail.html', {'controle': controle})


@login_required
@permission_required('inventaire.add_controlequalite')
def creer_controle(request, inventaire_pk=None):
    inventaire = get_object_or_404(Inventaire, pk=inventaire_pk) if inventaire_pk else None

    if request.method == 'POST':
        form = ControleQualiteForm(request.POST, request.FILES, inventaire=inventaire)
        if form.is_valid():
            controle = form.save(commit=False)
            controle.controleur = request.user
            controle.save()
            messages.success(request, 'Contrôle qualité enregistré.')
            if inventaire:
                return redirect('inventaire:detail', pk=inventaire.pk)
            return redirect('inventaire:liste_controles')
    else:
        form = ControleQualiteForm(inventaire=inventaire)

    return render(request, 'inventaire/controle_form.html', {
        'form': form,
        'inventaire': inventaire,
        'action': 'Nouveau contrôle qualité',
    })


@login_required
@permission_required('inventaire.change_controlequalite')
def update_controle(request, pk):
    controle = get_object_or_404(ControleQualite, pk=pk)

    if request.method == 'POST':
        form = ControleQualiteForm(request.POST, request.FILES, instance=controle)
        if form.is_valid():
            form.save()
            messages.success(request, 'Contrôle qualité modifié.')
            return redirect('inventaire:detail_controle', pk=controle.pk)
    else:
        form = ControleQualiteForm(instance=controle)

    return render(request, 'inventaire/controle_form.html', {
        'form': form,
        'controle': controle,
        'action': 'Modifier le contrôle qualité',
    })


# ═══════════════════════════════════════════
#  RAPPORTS D'INVENTAIRE
# ═══════════════════════════════════════════

@login_required
def detail_rapport(request, pk):
    rapport = get_object_or_404(
        RapportInventaire.objects.select_related('inventaire', 'genere_par'),
        pk=pk
    )
    return render(request, 'inventaire/rapport_detail.html', {'rapport': rapport})


@login_required
@permission_required('inventaire.add_rapportinventaire')
def creer_rapport(request, pk):
    inventaire = get_object_or_404(Inventaire, pk=pk)

    # Un rapport existe déjà ?
    if hasattr(inventaire, 'rapport'):
        messages.warning(request, 'Un rapport existe déjà pour cet inventaire.')
        return redirect('inventaire:detail_rapport', pk=inventaire.rapport.pk)

    if request.method == 'POST':
        form = RapportInventaireForm(request.POST, request.FILES, inventaire=inventaire)
        if form.is_valid():
            rapport = form.save(commit=False)
            rapport.inventaire = inventaire
            rapport.genere_par = request.user
            rapport.save()
            messages.success(request, 'Rapport généré avec succès.')
            return redirect('inventaire:detail_rapport', pk=rapport.pk)
    else:
        # Pré-remplir automatiquement depuis les stats de l'inventaire
        lignes = inventaire.lignes.all()
        nb_sans_ecart = lignes.filter(ecart=0).count()
        taux = round((nb_sans_ecart / lignes.count() * 100), 2) if lignes.count() else 0

        form = RapportInventaireForm(
            inventaire=inventaire,
            initial={
                'taux_precision': taux,
                'nombre_produits_manquants': lignes.filter(ecart__lt=0).count(),
                'nombre_produits_excedents': lignes.filter(ecart__gt=0).count(),
            }
        )

    return render(request, 'inventaire/rapport_form.html', {
        'form': form,
        'inventaire': inventaire,
        'action': 'Générer le rapport',
    })


@login_required
@permission_required('inventaire.change_rapportinventaire')
def update_rapport(request, pk):
    rapport = get_object_or_404(RapportInventaire, pk=pk)

    if request.method == 'POST':
        form = RapportInventaireForm(request.POST, request.FILES, instance=rapport)
        if form.is_valid():
            form.save()
            messages.success(request, 'Rapport modifié.')
            return redirect('inventaire:detail_rapport', pk=rapport.pk)
    else:
        form = RapportInventaireForm(instance=rapport)

    return render(request, 'inventaire/rapport_form.html', {
        'form': form,
        'rapport': rapport,
        'inventaire': rapport.inventaire,
        'action': 'Modifier le rapport',
    })


@login_required
def generer_rapport(request, pk):
    """Redirection vers creer_rapport (compatibilité ancienne URL)"""
    return redirect('inventaire:rapport_creer', pk=pk)