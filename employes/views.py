from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Employe, Departement, Conge, Planning
from .forms import EmployeForm, CongeForm, PlanningForm

@login_required
def liste_employes(request):
    employes = Employe.objects.select_related('poste', 'departement').filter(statut='actif')
    
    query = request.GET.get('q')
    if query:
        employes = employes.filter(
            Q(nom__icontains=query) | Q(prenom__icontains=query) | Q(matricule__icontains=query)
        )
    
    paginator = Paginator(employes.order_by('nom'), 50)
    page = request.GET.get('page')
    employes_page = paginator.get_page(page)
    
    context = {'employes': employes_page}
    return render(request, 'employes/liste.html', context)

@login_required
def detail_employe(request, pk):
    employe = get_object_or_404(Employe, pk=pk)
    conges = employe.conges.order_by('-date_demande')[:10]
    context = {'employe': employe, 'conges': conges}
    return render(request, 'employes/detail.html', context)

@login_required
@permission_required('employes.add_employe')
def creer_employe(request):
    if request.method == 'POST':
        form = EmployeForm(request.POST, request.FILES)
        if form.is_valid():
            employe = form.save()
            messages.success(request, f'Employé {employe.nom_complet()} créé.')
            return redirect('employes:detail', pk=employe.pk)
    else:
        form = EmployeForm()
    return render(request, 'employes/form.html', {'form': form})

@login_required
def planning(request):
    from django.utils import timezone
    date = request.GET.get('date', timezone.now().date())
    plannings = Planning.objects.filter(date=date).select_related('employe')
    context = {'plannings': plannings, 'date': date}
    return render(request, 'employes/planning.html', context)

@login_required
def liste_conges(request):
    conges = Conge.objects.select_related('employe').order_by('-date_demande')
    
    statut = request.GET.get('statut')
    if statut:
        conges = conges.filter(statut=statut)
    
    paginator = Paginator(conges, 50)
    page = request.GET.get('page')
    conges_page = paginator.get_page(page)
    
    context = {'conges': conges_page}
    return render(request, 'employes/conges_liste.html', context)