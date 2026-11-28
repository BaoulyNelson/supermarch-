from django.utils import timezone
from django.db.models import Sum

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import Client, CarteFidelite, SegmentClient, AdresseClient, HistoriquePointsFidelite
from .forms import ClientForm, CarteFideliteForm, AdresseClientForm
from django.contrib.auth.models import User

@login_required
def liste_clients(request):
    """Liste des clients"""
    clients = Client.objects.select_related('segment').filter(actif=True)
    
    # Recherche
    query = request.GET.get('q')
    if query:
        clients = clients.filter(
            Q(nom__icontains=query) |
            Q(prenom__icontains=query) |
            Q(email__icontains=query) |
            Q(telephone__icontains=query) |
            Q(numero_client__icontains=query)
        )
    
    # Filtres
    segment_id = request.GET.get('segment')
    if segment_id:
        clients = clients.filter(segment_id=segment_id)
    
    type_client = request.GET.get('type')
    if type_client:
        clients = clients.filter(type_client=type_client)
    
    # Tri
    tri = request.GET.get('tri', '-date_creation')
    clients = clients.order_by(tri)
    
    # Pagination
    paginator = Paginator(clients, 50)
    page = request.GET.get('page')
    clients_page = paginator.get_page(page)
    
    # Statistiques
    stats = {
        'total_clients': clients.count(),
        'total_ca': clients.aggregate(total=Sum('total_achats'))['total'] or 0,
        'nouveaux_mois': clients.filter(
            date_creation__month=timezone.now().month
        ).count(),
    }
    
    context = {
        'clients': clients_page,
        'segments': SegmentClient.objects.filter(actif=True),
        'stats': stats,
        'query': query,
    }
    
    return render(request, 'clients/liste.html', context)


@login_required
def detail_client(request, pk):
    """Détail d'un client"""
    client = get_object_or_404(
        Client.objects.prefetch_related('ventes', 'adresses', 'commandes'),
        pk=pk
    )
    
    # Historique d'achats
    ventes = client.ventes.filter(statut='validee').order_by('-date_vente')[:10]
    
    # Commandes
    commandes = client.commandes.exclude(statut='panier').order_by('-date_creation')[:10]
    
    # Carte de fidélité
    carte = client.carte_fidelite if hasattr(client, 'carte_fidelite') else None
    
    context = {
        'client': client,
        'ventes': ventes,
        'commandes': commandes,
        'carte': carte,
    }
    
    return render(request, 'clients/detail.html', context)


@login_required
@permission_required('clients.add_client')
def creer_client(request):
    """Créer un nouveau client"""
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            client = form.save(commit=False)
            client.cree_par = request.user
            client.save()
            form.save_m2m()
            
            # Créer automatiquement une carte de fidélité
            CarteFidelite.objects.create(
                client=client,
                niveau='Bronze',
                statut='active'
            )
            
            messages.success(request, f'Client {client.nom_complet()} créé avec succès.')
            return redirect('clients:detail', pk=client.pk)
    else:
        form = ClientForm()
    
    return render(request, 'clients/creer.html', {'form': form, 'action': 'Créer'})


@login_required
@permission_required('clients.change_client')
def modifier_client(request, pk):
    """Modifier un client"""
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            messages.success(request, f'Client {client.nom_complet()} modifié avec succès.')
            return redirect('clients:detail', pk=client.pk)
    else:
        form = ClientForm(instance=client)
    
    return render(request, 'clients/creer.html', {'form': form, 'client': client, 'action': 'Modifier'})


@login_required
def carte_fidelite_detail(request, pk):
    """Détail de la carte de fidélité"""
    carte = get_object_or_404(CarteFidelite, pk=pk)
    
    # Historique des points
    historique = carte.historique_points.order_by('-date_operation')[:20]
    
    context = {
        'carte': carte,
        'historique': historique,
    }
    
    return render(request, 'clients/carte_fidelite.html', context)


@login_required
@permission_required('clients.change_cartefidelite')
def ajouter_points(request, pk):
    """Ajouter des points de fidélité"""
    carte = get_object_or_404(CarteFidelite, pk=pk)
    
    if request.method == 'POST':
        points = int(request.POST.get('points', 0))
        motif = request.POST.get('motif', '')
        
        if points > 0:
            solde_avant = carte.points_actuels
            points_ajoutes = carte.ajouter_points(points)
            
            # Enregistrer dans l'historique
            HistoriquePointsFidelite.objects.create(
                carte_fidelite=carte,
                type_operation='gain',
                points=points_ajoutes,
                solde_avant=solde_avant,
                solde_apres=carte.points_actuels,
                motif=motif
            )
            
            messages.success(request, f'{points_ajoutes} points ajoutés.')
        else:
            messages.error(request, 'Le nombre de points doit être positif.')
        
        return redirect('clients:carte_fidelite', pk=carte.pk)
    
    return render(request, 'clients/ajouter_points.html', {'carte': carte})


@login_required
@permission_required('clients.change_cartefidelite')
def utiliser_points(request, pk):
    """Utiliser des points de fidélité"""
    carte = get_object_or_404(CarteFidelite, pk=pk)
    
    if request.method == 'POST':
        points = int(request.POST.get('points', 0))
        motif = request.POST.get('motif', '')
        
        if points > 0:
            if carte.retirer_points(points):
                # Enregistrer dans l'historique
                HistoriquePointsFidelite.objects.create(
                    carte_fidelite=carte,
                    type_operation='utilisation',
                    points=-points,
                    solde_avant=carte.points_actuels + points,
                    solde_apres=carte.points_actuels,
                    motif=motif
                )
                
                messages.success(request, f'{points} points utilisés.')
            else:
                messages.error(request, 'Points insuffisants.')
        else:
            messages.error(request, 'Le nombre de points doit être positif.')
        
        return redirect('clients:carte_fidelite', pk=carte.pk)
    
    return render(request, 'clients/utiliser_points.html', {'carte': carte})


@login_required
def ajouter_adresse(request, client_pk):
    """Ajouter une adresse à un client"""
    client = get_object_or_404(Client, pk=client_pk)
    
    if request.method == 'POST':
        form = AdresseClientForm(request.POST)
        if form.is_valid():
            adresse = form.save(commit=False)
            adresse.client = client
            
            # Si c'est la première adresse ou si par_defaut est coché
            if form.cleaned_data.get('par_defaut') or not client.adresses.exists():
                # Désactiver les autres adresses par défaut du même type
                client.adresses.filter(
                    type_adresse=adresse.type_adresse,
                    par_defaut=True
                ).update(par_defaut=False)
                adresse.par_defaut = True
            
            adresse.save()
            messages.success(request, 'Adresse ajoutée avec succès.')
            return redirect('clients:detail', pk=client.pk)
    else:
        form = AdresseClientForm()
    
    return render(request, 'clients/adresse_form.html', {'form': form, 'client': client})


@login_required
def recherche_client_ajax(request):
    """Recherche de clients pour autocomplétion"""
    query = request.GET.get('q', '')
    
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    clients = Client.objects.filter(
        Q(nom__icontains=query) |
        Q(prenom__icontains=query) |
        Q(telephone__icontains=query) |
        Q(numero_client__icontains=query),
        actif=True
    )[:10]
    
    results = [{
        'id': c.id,
        'numero_client': c.numero_client,
        'nom_complet': c.nom_complet(),
        'email': c.email,
        'telephone': c.telephone,
        'points_fidelite': c.points_fidelite,
    } for c in clients]
    
    return JsonResponse({'results': results})


@login_required
def statistiques_clients(request):
    """Statistiques des clients"""
    from django.utils import timezone
    
    # Stats globales
    stats = {
        'total_clients': Client.objects.filter(actif=True).count(),
        'nouveaux_mois': Client.objects.filter(
            date_creation__month=timezone.now().month
        ).count(),
        'avec_achats': Client.objects.filter(nombre_achats__gt=0).count(),
        'ca_total': Client.objects.aggregate(total=Sum('total_achats'))['total'] or 0,
    }
    
    # Clients par segment
    segments = SegmentClient.objects.annotate(
        nombre_clients=Count('clients')
    ).filter(actif=True)
    
    # Top 20 clients
    top_clients = Client.objects.filter(
        actif=True
    ).order_by('-total_achats')[:20]
    
    # Répartition géographique
    clients_par_ville = Client.objects.values('ville').annotate(
        nombre=Count('id')
    ).order_by('-nombre')[:10]
    
    context = {
        'stats': stats,
        'segments': segments,
        'top_clients': top_clients,
        'clients_par_ville': clients_par_ville,
    }
    
    return render(request, 'clients/statistiques.html', context)