from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column
from .models import SessionCaisse, Vente, RetourVente
from clients.models import Client

class SessionCaisseForm(forms.ModelForm):
    class Meta:
        model = SessionCaisse
        fields = ['caisse', 'montant_ouverture', 'notes_ouverture']
        widgets = {
            'montant_ouverture': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'notes_ouverture': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrer uniquement les caisses disponibles
        self.fields['caisse'].queryset = self.fields['caisse'].queryset.filter(
            actif=True,
            statut='fermee'
        )
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Ouvrir la caisse', css_class='btn btn-success btn-lg'))

class VenteForm(forms.ModelForm):
    class Meta:
        model = Vente
        fields = ['client']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['client'].required = False

class RetourVenteForm(forms.ModelForm):
    class Meta:
        model = RetourVente
        fields = ['motif', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer le retour', css_class='btn btn-warning'))