from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit
from .models import Coupon, Promotion

class CouponForm(forms.ModelForm):
    class Meta:
        model = Coupon
        fields = ['code', 'nom', 'description', 'type_coupon', 'valeur',
                  'montant_minimum_achat', 'date_debut', 'date_fin',
                  'nombre_utilisations_max', 'statut']
        widgets = {
            'date_debut': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'date_fin': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer'))

class PromotionForm(forms.ModelForm):
    class Meta:
        model = Promotion
        fields = ['nom', 'description', 'type_promotion', 'reduction_pourcentage',
                  'date_debut', 'date_fin', 'statut']
        widgets = {
            'date_debut': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'date_fin': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }