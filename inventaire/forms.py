from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit
from .models import Inventaire, LigneInventaire, AjustementStock, ControleQualite, RapportInventaire

from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

class InventaireForm(forms.ModelForm):
    class Meta:
        model = Inventaire
        fields = [
            'type_inventaire', 'entrepot', 'rayon',
            'date_prevue', 'responsable', 'equipe', 'notes'
        ]
        widgets = {
            'date_prevue': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
            'equipe': forms.SelectMultiple(attrs={'size': 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', "Créer l'inventaire"))


class ComptageForm(forms.ModelForm):
    class Meta:
        model = LigneInventaire
        fields = ['quantite_comptee', 'notes', 'photo']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

class AjustementForm(forms.ModelForm):
    class Meta:
        model = AjustementStock
        fields = [
            'stock', 'ligne_inventaire',
            'quantite_ajustement',
            'motif', 'description',
            'document_justificatif',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'quantite_ajustement': forms.NumberInput(attrs={'placeholder': 'Positif = entrée, Négatif = sortie'}),
        }

    def clean_quantite_ajustement(self):
        quantite = self.cleaned_data.get('quantite_ajustement')
        if quantite == 0:
            raise forms.ValidationError("La quantité d'ajustement ne peut pas être zéro.")
        return quantite


class ControleQualiteForm(forms.ModelForm):
    class Meta:
        model = ControleQualite
        fields = [
            'inventaire', 'ligne_inventaire', 'controleur',
            'resultat',
            'etat_emballage', 'etat_produit',
            'date_peremption_verifiee',
            'observations', 'photo',
        ]
        widgets = {
            'observations': forms.Textarea(attrs={'rows': 4}),
            'etat_emballage': forms.TextInput(attrs={'placeholder': 'Ex: bon état, abîmé…'}),
            'etat_produit': forms.TextInput(attrs={'placeholder': 'Ex: conforme, dégradé…'}),
        }

    def __init__(self, *args, inventaire=None, **kwargs):
        super().__init__(*args, **kwargs)
        if inventaire:
            self.fields['inventaire'].initial = inventaire
            self.fields['inventaire'].widget = forms.HiddenInput()
            self.fields['ligne_inventaire'].queryset = LigneInventaire.objects.filter(
                inventaire=inventaire
            ).select_related('stock__produit')


class RapportInventaireForm(forms.ModelForm):
    class Meta:
        model = RapportInventaire
        fields = [
            'inventaire',
            'resume_executif',
            'taux_precision',
            'nombre_produits_manquants',
            'nombre_produits_excedents',
            'recommandations',
            'actions_correctives',
            'document_pdf',
        ]
        widgets = {
            'resume_executif': forms.Textarea(attrs={'rows': 4}),
            'recommandations': forms.Textarea(attrs={'rows': 4}),
            'actions_correctives': forms.Textarea(attrs={'rows': 3}),
            'taux_precision': forms.NumberInput(attrs={'min': 0, 'max': 100, 'step': '0.01',
                                                       'placeholder': '0.00 – 100.00'}),
        }

    def __init__(self, *args, inventaire=None, **kwargs):
        super().__init__(*args, **kwargs)
        if inventaire:
            self.fields['inventaire'].initial = inventaire
            self.fields['inventaire'].widget = forms.HiddenInput()