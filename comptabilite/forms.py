from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit
from .models import Charge

class ChargeForm(forms.ModelForm):
    class Meta:
        model = Charge
        fields = ['date_charge', 'categorie', 'libelle', 'description',
                  'montant', 'beneficiaire', 'mode_paiement', 'document']
        widgets = {
            'date_charge': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer'))