from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column, Fieldset
from .models import Stock, Entrepot, Rayon, MouvementStock

class StockForm(forms.ModelForm):
    class Meta:
        model = Stock
        fields = ['produit', 'entrepot', 'rayon', 'quantite_disponible', 
                  'quantite_minimale', 'quantite_maximale', 'emplacement']
        widgets = {
            'quantite_disponible': forms.NumberInput(attrs={'min': '0'}),
            'quantite_minimale': forms.NumberInput(attrs={'min': '0'}),
            'quantite_maximale': forms.NumberInput(attrs={'min': '0'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer', css_class='btn btn-primary'))

class MouvementStockForm(forms.Form):
    quantite = forms.IntegerField(
        min_value=1,
        label='Quantité',
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    motif = forms.CharField(
        label='Motif',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )
    reference_document = forms.CharField(
        required=False,
        label='Référence document',
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

class TransfertStockForm(forms.Form):
    stock_source = forms.ModelChoiceField(
        queryset=Stock.objects.select_related('produit', 'entrepot'),
        label='Stock source',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    entrepot_destination = forms.ModelChoiceField(
        queryset=Entrepot.objects.filter(actif=True),
        label='Entrepôt destination',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    quantite = forms.IntegerField(
        min_value=1,
        label='Quantité à transférer',
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    motif = forms.CharField(
        label='Motif du transfert',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )

class EntrepotForm(forms.ModelForm):
    class Meta:
        model = Entrepot
        fields = ['nom', 'code', 'adresse', 'ville', 'telephone', 'email', 
                  'responsable', 'capacite_max', 'actif']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer'))

class RayonForm(forms.ModelForm):
    class Meta:
        model = Rayon
        fields = ['nom', 'code', 'entrepot', 'description', 'capacite', 'actif']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer'))