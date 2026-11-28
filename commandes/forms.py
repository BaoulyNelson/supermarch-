from django import forms
from django.forms import inlineformset_factory
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column, Fieldset
from .models import Commande, LigneCommande, Panier
from clients.models import Client, AdresseClient

class CommandeForm(forms.ModelForm):
    class Meta:
        model = Commande
        fields = [
            'client', 'adresse_facturation', 'adresse_livraison',
            'mode_livraison', 'date_livraison_souhaitee', 'creneau_livraison',
            'instructions_livraison', 'notes_client', 'notes_internes'
        ]
        widgets = {
            'date_livraison_souhaitee': forms.DateInput(attrs={'type': 'date'}),
            'instructions_livraison': forms.Textarea(attrs={'rows': 2}),
            'notes_client': forms.Textarea(attrs={'rows': 2}),
            'notes_internes': forms.Textarea(attrs={'rows': 2}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Fieldset(
                'Informations client',
                'client',
                Row(
                    Column('adresse_facturation', css_class='form-group col-md-6'),
                    Column('adresse_livraison', css_class='form-group col-md-6'),
                ),
            ),
            Fieldset(
                'Livraison',
                Row(
                    Column('mode_livraison', css_class='form-group col-md-4'),
                    Column('date_livraison_souhaitee', css_class='form-group col-md-4'),
                    Column('creneau_livraison', css_class='form-group col-md-4'),
                ),
                'instructions_livraison',
            ),
            Fieldset(
                'Notes',
                Row(
                    Column('notes_client', css_class='form-group col-md-6'),
                    Column('notes_internes', css_class='form-group col-md-6'),
                ),
            ),
            Submit('submit', 'Enregistrer', css_class='btn btn-primary'),
        )
        
        # Filtrer les adresses par client si la commande existe
        if self.instance.pk and self.instance.client:
            self.fields['adresse_facturation'].queryset = AdresseClient.objects.filter(
                client=self.instance.client
            )
            self.fields['adresse_livraison'].queryset = AdresseClient.objects.filter(
                client=self.instance.client
            )


class LigneCommandeForm(forms.ModelForm):
    class Meta:
        model = LigneCommande
        fields = ['produit', 'variante', 'quantite', 'prix_unitaire', 'remise_pourcentage']
        widgets = {
            'prix_unitaire': forms.NumberInput(attrs={'step': '0.01'}),
            'remise_pourcentage': forms.NumberInput(attrs={'step': '0.01', 'max': '100'}),
        }


# Formset pour les lignes de commande
LigneCommandeFormSet = inlineformset_factory(
    Commande,
    LigneCommande,
    form=LigneCommandeForm,
    extra=1,
    can_delete=True
)


class ValidationCommandeForm(forms.Form):
    """Formulaire de validation de commande depuis le panier"""
    adresse_facturation = forms.ModelChoiceField(
        queryset=AdresseClient.objects.none(),
        label='Adresse de facturation',
        widget=forms.RadioSelect
    )
    
    adresse_livraison = forms.ModelChoiceField(
        queryset=AdresseClient.objects.none(),
        label='Adresse de livraison',
        widget=forms.RadioSelect
    )
    
    mode_livraison = forms.ChoiceField(
        choices=Commande.MODE_LIVRAISON_CHOICES,
        label='Mode de livraison',
        widget=forms.RadioSelect
    )
    
    date_livraison_souhaitee = forms.DateField(
        required=False,
        label='Date de livraison souhaitée',
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    
    creneau_livraison = forms.CharField(
        required=False,
        label='Créneau horaire',
        max_length=50
    )
    
    instructions_livraison = forms.CharField(
        required=False,
        label='Instructions de livraison',
        widget=forms.Textarea(attrs={'rows': 3})
    )
    
    conditions_acceptees = forms.BooleanField(
        required=True,
        label='J\'accepte les conditions générales de vente'
    )
    
    def __init__(self, client, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrer les adresses du client
        self.fields['adresse_facturation'].queryset = AdresseClient.objects.filter(
            client=client,
            type_adresse='facturation'
        )
        self.fields['adresse_livraison'].queryset = AdresseClient.objects.filter(
            client=client,
            type_adresse='livraison'
        )
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Valider la commande', css_class='btn btn-success btn-lg'))


class RechercheCommandeForm(forms.Form):
    """Formulaire de recherche de commandes"""
    query = forms.CharField(
        required=False,
        label='Recherche',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'N° commande, client...'
        })
    )
    
    statut = forms.ChoiceField(
        required=False,
        choices=[('', 'Tous les statuts')] + list(Commande.STATUT_CHOICES),
        label='Statut',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    mode_livraison = forms.ChoiceField(
        required=False,
        choices=[('', 'Tous les modes')] + list(Commande.MODE_LIVRAISON_CHOICES),
        label='Mode de livraison',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date_debut = forms.DateField(
        required=False,
        label='Date début',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    date_fin = forms.DateField(
        required=False,
        label='Date fin',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    montant_min = forms.DecimalField(
        required=False,
        label='Montant minimum',
        widget=forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control'})
    )
    
    montant_max = forms.DecimalField(
        required=False,
        label='Montant maximum',
        widget=forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control'})
    )