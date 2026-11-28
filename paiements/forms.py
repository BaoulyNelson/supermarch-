from django import forms
from .models import Paiement, ModePaiement

class PaiementForm(forms.ModelForm):
    class Meta:
        model = Paiement
        fields = ['mode_paiement', 'montant', 'reference_transaction']