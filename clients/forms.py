from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column, Fieldset
from .models import Client, CarteFidelite, AdresseClient, SegmentClient

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = [
            'type_client', 'genre', 'prenom', 'nom', 'date_naissance',
            'email', 'telephone', 'telephone_secondaire',
            'adresse_ligne1', 'adresse_ligne2', 'ville', 'code_postal', 'pays',
            'nom_entreprise', 'numero_siret', 'numero_tva',
            'segment', 'newsletter', 'sms_marketing', 'notes', 'actif'
        ]
        widgets = {
            'date_naissance': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Fieldset(
                'Type de client',
                Row(
                    Column('type_client', css_class='form-group col-md-6'),
                    Column('segment', css_class='form-group col-md-6'),
                ),
            ),
            Fieldset(
                'Informations personnelles',
                Row(
                    Column('genre', css_class='form-group col-md-4'),
                    Column('prenom', css_class='form-group col-md-4'),
                    Column('nom', css_class='form-group col-md-4'),
                ),
                'date_naissance',
            ),
            Fieldset(
                'Contact',
                Row(
                    Column('email', css_class='form-group col-md-6'),
                    Column('telephone', css_class='form-group col-md-6'),
                ),
                'telephone_secondaire',
            ),
            Fieldset(
                'Adresse',
                'adresse_ligne1',
                'adresse_ligne2',
                Row(
                    Column('ville', css_class='form-group col-md-6'),
                    Column('code_postal', css_class='form-group col-md-6'),
                ),
                'pays',
            ),
            Fieldset(
                'Entreprise (si professionnel)',
                'nom_entreprise',
                Row(
                    Column('numero_siret', css_class='form-group col-md-6'),
                    Column('numero_tva', css_class='form-group col-md-6'),
                ),
            ),
            Fieldset(
                'Préférences',
                Row(
                    Column('newsletter', css_class='form-group col-md-4'),
                    Column('sms_marketing', css_class='form-group col-md-4'),
                    Column('actif', css_class='form-group col-md-4'),
                ),
                'notes',
            ),
            Submit('submit', 'Enregistrer', css_class='btn btn-primary'),
        )

class CarteFideliteForm(forms.ModelForm):
    class Meta:
        model = CarteFidelite
        fields = ['niveau', 'multiplicateur_points', 'statut']

class AdresseClientForm(forms.ModelForm):
    class Meta:
        model = AdresseClient
        fields = [
            'type_adresse', 'nom_destinataire',
            'adresse_ligne1', 'adresse_ligne2',
            'ville', 'code_postal', 'pays',
            'telephone', 'par_defaut', 'instructions_livraison'
        ]
        widgets = {
            'instructions_livraison': forms.Textarea(attrs={'rows': 2}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer'))