from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
import csv
import openpyxl
from .models import Produit, Categorie, Marque, VarianteProduit, HistoriqueModificationProduit
from .forms import ProduitForm, CategorieForm, MarqueForm, VarianteForm


# ============= VUES BASÉES SUR DES FONCTIONS =============

@login_required
def liste_produits(request):
    """Liste des produits avec filtres et recherche"""
    produits = Produit.objects.select_related('categorie', 'marque').filter(actif=True)
    
    # Recherche
    query = request.GET.get('q', '')
    if query:
        produits = produits.filter(
            Q(nom__icontains=query) |
            Q(reference__icontains=query) |
            Q(code_barre__icontains=query) |
            Q(description_longue__icontains=query)
        )
    
    # Filtres
    categorie_id = request.GET.get('categorie')
    if categorie_id:
        produits = produits.filter(categorie_id=categorie_id)
    
    marque_id = request.GET.get('marque')
    if marque_id:
        produits = produits.filter(marque_id=marque_id)
    
    en_promotion = request.GET.get('promotion')
    if en_promotion:
        produits = produits.filter(en_promotion=True)
    
    # Tri
    tri = request.GET.get('tri', '-date_creation')
    produits = produits.order_by(tri)
    
    # Pagination
    paginator = Paginator(produits, 50)
    page = request.GET.get('page')
    produits_page = paginator.get_page(page)
    
    # Contexte
    context = {
        'produits': produits_page,
        'categories': Categorie.objects.filter(actif=True),
        'marques': Marque.objects.filter(actif=True),
        'query': query,
        'total_produits': produits.count(),
    }
    
    return render(request, 'produits/liste.html', context)


@login_required
def detail_produit(request, pk):
    """Détail d'un produit"""
    produit = get_object_or_404(Produit.objects.prefetch_related('images', 'variantes', 'stocks'), pk=pk)
    
    # Historique des modifications
    historique = produit.historique.select_related('utilisateur').order_by('-date_modification')[:10]
    
    # Statistiques de stock
    stock_total = produit.stocks.aggregate(total=Sum('quantite_disponible'))['total'] or 0
    
    context = {
        'produit': produit,
        'historique': historique,
        'stock_total': stock_total,
    }
    
    return render(request, 'produits/categorie_detail.html', context)


@login_required
@permission_required('produits.add_produit')
def creer_produit(request):
    """Créer un nouveau produit"""
    if request.method == 'POST':
        form = ProduitForm(request.POST, request.FILES)
        if form.is_valid():
            produit = form.save(commit=False)
            produit.cree_par = request.user
            produit.save()
            form.save_m2m()
            
            # Générer le code-barres si nécessaire
            if not produit.code_barre:
                produit.generer_code_barre()
            
            messages.success(request, f'Produit "{produit.nom}" créé avec succès.')
            return redirect('produits:detail', pk=produit.pk)
    else:
        form = ProduitForm()
    
    return render(request, 'produits/creer.html', {'form': form, 'action': 'Créer'})


@login_required
@permission_required('produits.change_produit')
def modifier_produit(request, pk):
    """Modifier un produit existant"""
    produit = get_object_or_404(Produit, pk=pk)
    
    if request.method == 'POST':
        form = ProduitForm(request.POST, request.FILES, instance=produit)
        if form.is_valid():
            # Enregistrer les changements dans l'historique
            for field in form.changed_data:
                ancienne_valeur = getattr(produit, field, '')
                nouvelle_valeur = form.cleaned_data[field]
                
                HistoriqueModificationProduit.objects.create(
                    produit=produit,
                    utilisateur=request.user,
                    champ_modifie=field,
                    ancienne_valeur=str(ancienne_valeur),
                    nouvelle_valeur=str(nouvelle_valeur),
                    adresse_ip=request.META.get('REMOTE_ADDR')
                )
            
            form.save()
            messages.success(request, f'Produit "{produit.nom}" modifié avec succès.')
            return redirect('produits:detail', pk=produit.pk)
    else:
        form = ProduitForm(instance=produit)
    
    return render(request, 'produits/creer.html', {'form': form, 'produit': produit, 'action': 'Modifier'})


@login_required
@permission_required('produits.delete_produit')
def supprimer_produit(request, pk):
    """Supprimer un produit (désactivation)"""
    produit = get_object_or_404(Produit, pk=pk)
    
    if request.method == 'POST':
        produit.actif = False
        produit.save()
        messages.success(request, f'Produit "{produit.nom}" désactivé avec succès.')
        return redirect('produits:liste')
    
    return render(request, 'produits/confirmer_suppression.html', {'produit': produit})


# ============= IMPORT / EXPORT =============

@login_required
@permission_required('produits.add_produit')
def importer_produits_csv(request):
    """Importer des produits depuis un fichier CSV"""
    if request.method == 'POST' and request.FILES.get('fichier'):
        fichier = request.FILES['fichier']
        
        if not fichier.name.endswith('.csv'):
            messages.error(request, 'Le fichier doit être au format CSV.')
            return redirect('produits:importer')
        
        try:
            decoded_file = fichier.read().decode('utf-8').splitlines()
            reader = csv.DictReader(decoded_file)
            
            compteur = 0
            erreurs = []
            
            for row in reader:
                try:
                    # Récupérer ou créer la catégorie
                    categorie = None
                    if row.get('categorie'):
                        categorie, _ = Categorie.objects.get_or_create(nom=row['categorie'])
                    
                    # Récupérer ou créer la marque
                    marque = None
                    if row.get('marque'):
                        marque, _ = Marque.objects.get_or_create(nom=row['marque'])
                    
                    # Créer le produit
                    Produit.objects.create(
                        reference=row['reference'],
                        nom=row['nom'],
                        description_longue=row.get('description', ''),
                        categorie=categorie,
                        marque=marque,
                        sku=row.get('sku', row['reference']),
                        prix_achat=float(row['prix_achat']),
                        prix_vente=float(row['prix_vente']),
                        tva=float(row.get('tva', 10.0)),
                        cree_par=request.user
                    )
                    compteur += 1
                    
                except Exception as e:
                    erreurs.append(f"Ligne {reader.line_num}: {str(e)}")
            
            if erreurs:
                messages.warning(request, f'{compteur} produits importés avec {len(erreurs)} erreurs.')
                for erreur in erreurs[:10]:  # Afficher max 10 erreurs
                    messages.error(request, erreur)
            else:
                messages.success(request, f'{compteur} produits importés avec succès.')
            
            return redirect('produits:liste')
            
        except Exception as e:
            messages.error(request, f'Erreur lors de l\'importation : {str(e)}')
    
    return render(request, 'produits/importer.html')


@login_required
def exporter_produits_csv(request):
    """Exporter les produits en CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="produits_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['reference', 'nom', 'description', 'categorie', 'marque', 'sku', 
                     'prix_achat', 'prix_vente', 'tva', 'actif'])
    
    produits = Produit.objects.select_related('categorie', 'marque').all()
    
    for produit in produits:
        writer.writerow([
            produit.reference,
            produit.nom,
            produit.description_longue,
            produit.categorie.nom if produit.categorie else '',
            produit.marque.nom if produit.marque else '',
            produit.sku,
            produit.prix_achat,
            produit.prix_vente,
            produit.tva,
            produit.actif
        ])
    
    return response


@login_required
def exporter_produits_excel(request):
    """Exporter les produits en Excel"""
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="produits_export.xlsx"'
    
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = 'Produits'
    
    # En-têtes
    headers = ['Référence', 'Nom', 'Description', 'Catégorie', 'Marque', 'SKU',
               'Prix Achat', 'Prix Vente', 'TVA', 'Stock', 'Actif']
    worksheet.append(headers)
    
    # Données
    produits = Produit.objects.select_related('categorie', 'marque').prefetch_related('stocks')
    
    for produit in produits:
        stock_total = sum(s.quantite_disponible for s in produit.stocks.all())
        worksheet.append([
            produit.reference,
            produit.nom,
            produit.description_longue,
            produit.categorie.nom if produit.categorie else '',
            produit.marque.nom if produit.marque else '',
            produit.sku,
            float(produit.prix_achat),
            float(produit.prix_vente),
            float(produit.tva),
            stock_total,
            'Oui' if produit.actif else 'Non'
        ])
    
    workbook.save(response)
    return response


# ============= API AJAX =============

@login_required
def recherche_produits_ajax(request):
    """Recherche de produits pour l'autocomplétion"""
    query = request.GET.get('q', '')
    
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    produits = Produit.objects.filter(
        Q(nom__icontains=query) | 
        Q(reference__icontains=query) |
        Q(code_barre__icontains=query)
    ).filter(actif=True)[:20]
    
    results = [{
        'id': p.id,
        'reference': p.reference,
        'nom': p.nom,
        'prix_vente': str(p.prix_vente),
        'code_barre': p.code_barre,
        'stock': sum(s.quantite_disponible for s in p.stocks.all())
    } for p in produits]
    
    return JsonResponse({'results': results})


@login_required
def produit_info_ajax(request, pk):
    """Récupérer les informations d'un produit en AJAX"""
    produit = get_object_or_404(Produit, pk=pk)
    
    data = {
        'id': produit.id,
        'reference': produit.reference,
        'nom': produit.nom,
        'description': produit.description_longue,
        'prix_vente': str(produit.prix_vente),
        'prix_ttc': str(produit.calculer_prix_ttc()),
        'tva': str(produit.tva),
        'code_barre': produit.code_barre,
        'image': produit.image_principale.url if produit.image_principale else None,
        'stock_total': sum(s.quantite_disponible for s in produit.stocks.all()),
        'variantes': [
            {
                'id': v.id,
                'nom': v.nom,
                'valeur': v.valeur,
                'prix_supplement': str(v.prix_supplement),
                'stock': v.stock
            } for v in produit.variantes.filter(actif=True)
        ]
    }
    
    return JsonResponse(data)


# ============= VUES BASÉES SUR DES CLASSES =============

class CategorieListView(LoginRequiredMixin, ListView):
    model = Categorie
    template_name = 'produits/categories_liste.html'
    context_object_name = 'categories'
    paginate_by = 50
    
    def get_queryset(self):
        return Categorie.objects.filter(actif=True, parent__isnull=True).prefetch_related('sous_categories')


class CategorieCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Categorie
    form_class = CategorieForm
    template_name = 'produits/categorie_form.html'
    success_url = reverse_lazy('produits:categories')
    permission_required = 'produits.add_categorie'
    extra_context = {'action': 'Créer'}  # ← ici

    def form_valid(self, form):
        messages.success(self.request, 'Catégorie créée avec succès.')
        return super().form_valid(form)


class CategorieDetailView(DetailView):
    model = Categorie
    template_name = 'produits/categorie_detail.html'  # ← template séparé
    context_object_name = 'categorie'
    
    
class CategorieUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Categorie
    form_class = CategorieForm
    template_name = 'produits/categorie_form.html'
    success_url = reverse_lazy('produits:categories')
    permission_required = 'produits.change_categorie'
    extra_context = {'action': 'Modifier'}

    def form_valid(self, form):
        messages.success(self.request, 'Catégorie modifiée avec succès.')
        return super().form_valid(form)
    
    
class CategorieDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Categorie
    template_name = 'produits/categorie_confirm_delete.html'
    success_url = reverse_lazy('produits:categories')
    permission_required = 'produits.delete_categorie'

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Catégorie supprimée avec succès.')
        return super().delete(request, *args, **kwargs)
    
    
class MarqueListView(LoginRequiredMixin, ListView):
    model = Marque
    template_name = 'produits/marques_liste.html'
    context_object_name = 'marques'
    paginate_by = 50
    
    def get_queryset(self):
        return Marque.objects.filter(actif=True).annotate(nombre_produits=Count('produits'))


# ============= STATISTIQUES =============

@login_required
def statistiques_produits(request):
    """Statistiques sur les produits"""
    total_produits = Produit.objects.filter(actif=True).count()
    total_categories = Categorie.objects.filter(actif=True).count()
    total_marques = Marque.objects.filter(actif=True).count()
    
    produits_en_promotion = Produit.objects.filter(actif=True, en_promotion=True).count()
    produits_nouveautes = Produit.objects.filter(actif=True, nouveaute=True).count()
    
    # Top 10 catégories
    top_categories = Categorie.objects.filter(actif=True).annotate(
        nombre_produits=Count('produits')
    ).order_by('-nombre_produits')[:10]
    
    # Top 10 marques
    top_marques = Marque.objects.filter(actif=True).annotate(
        nombre_produits=Count('produits')
    ).order_by('-nombre_produits')[:10]
    
    context = {
        'total_produits': total_produits,
        'total_categories': total_categories,
        'total_marques': total_marques,
        'produits_en_promotion': produits_en_promotion,
        'produits_nouveautes': produits_nouveautes,
        'top_categories': top_categories,
        'top_marques': top_marques,
    }
    
    return render(request, 'produits/statistiques.html', context)