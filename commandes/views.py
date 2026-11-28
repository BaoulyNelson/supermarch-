from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils import timezone
from .models import Commande, LigneCommande, Panier, LignePanier, SuiviCommande
from .forms import CommandeForm, LigneCommandeFormSet
from clients.models import Client
from produits.models import Produit

@login_required
def liste_commandes(request):
    """Liste des commandes"""
    commandes = Commande.objects.select_related('client').exclude(statut='panier')
    
    # Filtres
    statut = request.GET.get('statut')
    if statut:
        commandes = commandes.filter(statut=statut)
    
    client_id = request.GET.get('client')
    if client_id:
        commandes = commandes.filter(client_id=client_id)
    
    date_debut = request.GET.get('date_debut')
    if date_debut:
        commandes = commandes.filter(date_creation__gte=date_debut)
    
    date_fin = request.GET.get('date_fin')
    if date_fin:
        commandes = commandes.filter(date_creation__lte=date_fin)
    
    # Recherche
    query = request.GET.get('q')
    if query:
        commandes = commandes.filter(
            Q(numero_commande__icontains=query) |
            Q(client__nom__icontains=query) |
            Q(client__prenom__icontains=query)
        )
    
    # Pagination
    paginator = Paginator(commandes.order_by('-date_creation'), 50)
    page = request.GET.get('page')
    commandes_page = paginator.get_page(page)
    
    context = {
        'commandes': commandes_page,
        'statuts': Commande.STATUT_CHOICES,
        'total_commandes': commandes.count(),
    }
    
    return render(request, 'commandes/liste.html', context)


@login_required
def detail_commande(request, pk):
    """Détail d'une commande"""
    commande = get_object_or_404(
        Commande.objects.prefetch_related('lignes__produit', 'suivis'),
        pk=pk
    )
    
    context = {
        'commande': commande,
        'suivis': commande.suivis.all()[:10],
    }
    
    return render(request, 'commandes/detail.html', context)


@login_required
@permission_required('commandes.add_commande')
def creer_commande(request):
    """Créer une nouvelle commande"""
    if request.method == 'POST':
        form = CommandeForm(request.POST)
        formset = LigneCommandeFormSet(request.POST)
        
        if form.is_valid() and formset.is_valid():
            commande = form.save(commit=False)
            commande.save()
            
            # Sauvegarder les lignes
            lignes = formset.save(commit=False)
            for ligne in lignes:
                ligne.commande = commande
                ligne.save()
            
            # Calculer les montants
            commande.calculer_montants()
            commande.save()
            
            messages.success(request, f'Commande {commande.numero_commande} créée avec succès.')
            return redirect('commandes:detail', pk=commande.pk)
    else:
        form = CommandeForm()
        formset = LigneCommandeFormSet()
    
    context = {
        'form': form,
        'formset': formset,
        'action': 'Créer'
    }
    
    return render(request, 'commandes/creer.html', context)


@login_required
@permission_required('commandes.change_commande')
def changer_statut_commande(request, pk):
    """Changer le statut d'une commande"""
    commande = get_object_or_404(Commande, pk=pk)
    
    if request.method == 'POST':
        nouveau_statut = request.POST.get('statut')
        commentaire = request.POST.get('commentaire', '')
        
        if nouveau_statut in dict(Commande.STATUT_CHOICES):
            ancien_statut = commande.statut
            commande.statut = nouveau_statut
            
            # Mettre à jour les dates selon le statut
            if nouveau_statut == 'validee':
                commande.date_validation = timezone.now()
            elif nouveau_statut == 'payee':
                commande.date_paiement = timezone.now()
            elif nouveau_statut == 'livree':
                commande.date_livraison_reelle = timezone.now()
            
            commande.save()
            
            # Créer un suivi
            SuiviCommande.objects.create(
                commande=commande,
                statut=nouveau_statut,
                commentaire=commentaire,
                utilisateur=request.user
            )
            
            messages.success(request, f'Statut changé de "{dict(Commande.STATUT_CHOICES)[ancien_statut]}" à "{dict(Commande.STATUT_CHOICES)[nouveau_statut]}"')
        else:
            messages.error(request, 'Statut invalide')
        
        return redirect('commandes:detail', pk=commande.pk)
    
    context = {
        'commande': commande,
        'statuts': Commande.STATUT_CHOICES,
    }
    
    return render(request, 'commandes/changer_statut.html', context)


@login_required
def mon_panier(request):
    """Afficher le panier du client"""
    if not hasattr(request.user, 'client'):
        messages.error(request, 'Vous devez être un client pour accéder au panier.')
        return redirect('dashboard_admin:dashboard')
    
    client = request.user.client
    panier, created = Panier.objects.get_or_create(client=client, actif=True)
    
    context = {
        'panier': panier,
        'lignes': panier.lignes.select_related('produit', 'variante').all(),
        'montant_total': panier.montant_total(),
    }
    
    return render(request, 'commandes/panier.html', context)


@login_required
def ajouter_au_panier(request):
    """Ajouter un produit au panier (AJAX)"""
    if request.method == 'POST':
        if not hasattr(request.user, 'client'):
            return JsonResponse({'error': 'Client non trouvé'}, status=400)
        
        client = request.user.client
        produit_id = request.POST.get('produit_id')
        quantite = int(request.POST.get('quantite', 1))
        variante_id = request.POST.get('variante_id')
        
        try:
            produit = Produit.objects.get(pk=produit_id, actif=True)
            panier, created = Panier.objects.get_or_create(client=client, actif=True)
            
            # Vérifier si le produit existe déjà dans le panier
            ligne, created = LignePanier.objects.get_or_create(
                panier=panier,
                produit=produit,
                variante_id=variante_id if variante_id else None,
                defaults={'quantite': quantite}
            )
            
            if not created:
                ligne.quantite += quantite
                ligne.save()
            
            return JsonResponse({
                'success': True,
                'message': f'{produit.nom} ajouté au panier',
                'nombre_articles': panier.nombre_articles(),
                'montant_total': float(panier.montant_total()),
            })
        
        except Produit.DoesNotExist:
            return JsonResponse({'error': 'Produit non trouvé'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)


@login_required
def modifier_ligne_panier(request, pk):
    """Modifier la quantité d'une ligne de panier"""
    ligne = get_object_or_404(LignePanier, pk=pk, panier__client__utilisateur=request.user)
    
    if request.method == 'POST':
        quantite = int(request.POST.get('quantite', 1))
        
        if quantite > 0:
            ligne.quantite = quantite
            ligne.save()
            messages.success(request, 'Quantité mise à jour')
        else:
            ligne.delete()
            messages.success(request, 'Article retiré du panier')
        
        return redirect('commandes:panier')
    
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)


@login_required
def supprimer_ligne_panier(request, pk):
    """Supprimer une ligne du panier"""
    ligne = get_object_or_404(LignePanier, pk=pk, panier__client__utilisateur=request.user)
    ligne.delete()
    messages.success(request, 'Article retiré du panier')
    return redirect('commandes:panier')


@login_required
def vider_panier(request):
    """Vider le panier"""
    if hasattr(request.user, 'client'):
        panier = Panier.objects.filter(client=request.user.client, actif=True).first()
        if panier:
            panier.lignes.all().delete()
            messages.success(request, 'Panier vidé')
    
    return redirect('commandes:panier')


@login_required
def valider_commande(request):
    """Valider le panier et créer une commande"""
    if not hasattr(request.user, 'client'):
        messages.error(request, 'Vous devez être un client.')
        return redirect('dashboard_admin:dashboard')
    
    client = request.user.client
    panier = Panier.objects.filter(client=client, actif=True).first()
    
    if not panier or not panier.lignes.exists():
        messages.error(request, 'Votre panier est vide.')
        return redirect('commandes:panier')
    
    if request.method == 'POST':
        # Récupérer les adresses
        adresse_facturation_id = request.POST.get('adresse_facturation')
        adresse_livraison_id = request.POST.get('adresse_livraison')
        mode_livraison = request.POST.get('mode_livraison', 'standard')
        
        try:
            # Créer la commande
            commande = Commande.objects.create(
                client=client,
                adresse_facturation_id=adresse_facturation_id,
                adresse_livraison_id=adresse_livraison_id,
                mode_livraison=mode_livraison,
                statut='validee',
                date_validation=timezone.now(),
            )
            
            # Transférer les lignes du panier à la commande
            for ligne_panier in panier.lignes.all():
                LigneCommande.objects.create(
                    commande=commande,
                    produit=ligne_panier.produit,
                    variante=ligne_panier.variante,
                    quantite=ligne_panier.quantite,
                    prix_unitaire=ligne_panier.prix_unitaire(),
                )
            
            # Calculer les montants
            commande.calculer_montants()
            commande.save()
            
            # Créer un suivi
            SuiviCommande.objects.create(
                commande=commande,
                statut='validee',
                commentaire='Commande validée par le client',
                utilisateur=request.user
            )
            
            # Vider le panier
            panier.lignes.all().delete()
            panier.actif = False
            panier.save()
            
            messages.success(request, f'Commande {commande.numero_commande} créée avec succès !')
            return redirect('commandes:detail', pk=commande.pk)
        
        except Exception as e:
            messages.error(request, f'Erreur lors de la validation : {str(e)}')
            return redirect('commandes:panier')
    
    # GET - Afficher le formulaire de validation
    adresses = client.adresses.all()
    
    context = {
        'panier': panier,
        'adresses': adresses,
        'modes_livraison': Commande.MODE_LIVRAISON_CHOICES,
    }
    
    return render(request, 'commandes/valider.html', context)


@login_required
def mes_commandes(request):
    """Mes commandes (client)"""
    if not hasattr(request.user, 'client'):
        messages.error(request, 'Vous devez être un client.')
        return redirect('dashboard_admin:dashboard')
    
    commandes = Commande.objects.filter(
        client=request.user.client
    ).exclude(statut='panier').order_by('-date_creation')
    
    context = {
        'commandes': commandes,
    }
    
    return render(request, 'commandes/mes_commandes.html', context)


@login_required
def annuler_commande(request, pk):
    """Annuler une commande"""
    commande = get_object_or_404(Commande, pk=pk)
    
    # Vérifier les permissions
    if not request.user.has_perm('commandes.change_commande'):
        if not hasattr(request.user, 'client') or commande.client != request.user.client:
            messages.error(request, 'Vous n\'avez pas la permission d\'annuler cette commande.')
            return redirect('commandes:detail', pk=pk)
    
    # Vérifier si la commande peut être annulée
    if commande.statut in ['livree', 'annulee']:
        messages.error(request, 'Cette commande ne peut pas être annulée.')
        return redirect('commandes:detail', pk=pk)
    
    if request.method == 'POST':
        motif = request.POST.get('motif', '')
        
        commande.statut = 'annulee'
        commande.save()
        
        SuiviCommande.objects.create(
            commande=commande,
            statut='annulee',
            commentaire=f'Annulation : {motif}',
            utilisateur=request.user
        )
        
        messages.success(request, f'Commande {commande.numero_commande} annulée.')
        return redirect('commandes:detail', pk=pk)
    
    return render(request, 'commandes/annuler.html', {'commande': commande})