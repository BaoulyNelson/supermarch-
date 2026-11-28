from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import Coupon, Promotion, UtilisationCoupon
from .forms import CouponForm, PromotionForm

@login_required
def liste_coupons(request):
    coupons = Coupon.objects.order_by('-date_creation')
    
    statut = request.GET.get('statut')
    if statut:
        coupons = coupons.filter(statut=statut)
    
    paginator = Paginator(coupons, 50)
    page = request.GET.get('page')
    coupons_page = paginator.get_page(page)
    
    context = {'coupons': coupons_page}
    return render(request, 'reduction_coupons/liste.html', context)

@login_required
def detail_coupon(request, pk):
    coupon = get_object_or_404(Coupon, pk=pk)
    utilisations = coupon.utilisations.select_related('client').order_by('-date_utilisation')[:20]
    context = {'coupon': coupon, 'utilisations': utilisations}
    return render(request, 'reduction_coupons/detail.html', context)

@login_required
@permission_required('reduction_coupons.add_coupon')
def creer_coupon(request):
    if request.method == 'POST':
        form = CouponForm(request.POST)
        if form.is_valid():
            coupon = form.save(commit=False)
            coupon.cree_par = request.user
            coupon.save()
            messages.success(request, f'Coupon {coupon.code} créé.')
            return redirect('coupons:detail', pk=coupon.pk)
    else:
        form = CouponForm()
    return render(request, 'coupons/form.html', {'form': form})

@login_required
def liste_promotions(request):
    promotions = Promotion.objects.order_by('-date_debut')
    
    statut = request.GET.get('statut')
    if statut:
        promotions = promotions.filter(statut=statut)
    
    context = {'promotions': promotions[:50]}
    return render(request, 'coupons/promotions_liste.html', context)