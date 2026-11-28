

from django.shortcuts import redirect, render
from django.contrib import messages
from accounts.models import CandidateFile
from produits.models import Produit,Categorie
from django.core.paginator import Paginator
# core/views.py
from django.shortcuts import render, get_object_or_404

def home(request):
    # Staff → dashboard
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('dashboard_admin:dashboard')

    # Utilisateur connecté mais non staff → template connecté
    if request.user.is_authenticated:
        template = 'accounts/index.html'
    # Non connecté → template public
    else:
        template = 'core/home.html'

    return render(request, template)


def contact(request):
    if request.method == "POST":

        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        position = request.POST.get('position')
        location = request.POST.get('location')
        message_user = request.POST.get('message')
        source = request.POST.get('source')
        consent = bool(request.POST.get('consent'))

        cv_file = request.FILES.get('cv')

        # Vérification si un fichier CV a été envoyé
        if not cv_file:
            messages.error(request, "Veuillez joindre votre CV.")
            return redirect('contact')

        # Enregistrement en base
        CandidateFile.objects.create(
            fullname=fullname,
            email=email,
            phone=phone,
            position=position,
            location=location,
            message=message_user,
            source=source,
            consent=consent,
            cv=cv_file
        )

        messages.success(request, "Votre candidature a été envoyée avec succès !")
        return redirect('contact')

    return render(request, 'core/contact.html')




def catalogue_produits(request):
    produits = (
        Produit.objects
        .filter(actif=True)
        .select_related('categorie')
        .order_by('-date_creation')
    )

    # Recherche
    query = request.GET.get('q')
    if query:
        produits = produits.filter(nom__icontains=query)

    # Filtre catégorie
    categorie_id = request.GET.get('categorie')
    if categorie_id:
        produits = produits.filter(categorie_id=categorie_id)

    paginator = Paginator(produits, 12)
    produits_page = paginator.get_page(request.GET.get('page'))

    return render(request, 'core/catalogue.html', {
        'produits': produits_page
    })


# core/views.py
def detail_produit_public(request, slug):
    produit = get_object_or_404(
        Produit,
        slug=slug,
        actif=True
    )

    return render(request, 'core/detail_produit.html', {
        'produit': produit
    })


def categorie_detail(request, slug):
    categorie = get_object_or_404(
        Categorie,
        slug=slug,
        actif=True
    )

    produits = (
        Produit.objects
        .filter(actif=True, categorie=categorie)
        .select_related('categorie')
        .order_by('-date_creation')
    )

    # pagination
    paginator = Paginator(produits, 12)
    produits_page = paginator.get_page(request.GET.get('page'))

    return render(request, 'core/categorie_detail.html', {
        'categorie': categorie,
        'produits': produits_page
    })

def liste_categories(request):
    categories = Categorie.objects.filter(actif=True).order_by('ordre', 'nom')
    return render(request, 'core/liste_categories.html', {'categories': categories})
