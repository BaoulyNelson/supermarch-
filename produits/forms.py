from django import forms
from django.core.exceptions import ValidationError
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column, Field, Fieldset, HTML
from .models import Produit, Categorie, Marque, VarianteProduit, ImageProduit


class ProduitForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = [
            'reference', 'nom', 'description_courte', 'description_longue',
            'categorie', 'marque', 'code_barre', 'sku',
            'prix_achat', 'prix_vente', 'tva', 'unite_mesure', 'poids',
            'image_principale', 'date_expiration', 'jours_avant_expiration',
            'actif', 'en_promotion', 'nouveaute', 'produit_vedette'
        ]
        widgets = {
            'description_courte': forms.Textarea(attrs={'rows': 2}),
            'description_longue': forms.Textarea(attrs={'rows': 5}),
            'date_expiration': forms.DateInput(attrs={'type': 'date'}),
            'prix_achat': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'prix_vente': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'tva': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '100'}),
            'poids': forms.NumberInput(attrs={'step': '0.001', 'min': '0'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Crispy Forms Helper
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_class = 'form-horizontal'
        self.helper.label_class = 'col-lg-3'
        self.helper.field_class = 'col-lg-9'
        
        self.helper.layout = Layout(
            Fieldset(
                'Informations générales',
                Row(
                    Column('reference', css_class='form-group col-md-6'),
                    Column('sku', css_class='form-group col-md-6'),
                ),
                'nom',
                'description_courte',
                'description_longue',
                Row(
                    Column('categorie', css_class='form-group col-md-6'),
                    Column('marque', css_class='form-group col-md-6'),
                ),
            ),
            Fieldset(
                'Prix et TVA',
                Row(
                    Column('prix_achat', css_class='form-group col-md-4'),
                    Column('prix_vente', css_class='form-group col-md-4'),
                    Column('tva', css_class='form-group col-md-4'),
                ),
                Row(
                    Column('unite_mesure', css_class='form-group col-md-6'),
                    Column('poids', css_class='form-group col-md-6'),
                ),
            ),
            Fieldset(
                'Identifiants et images',
                'code_barre',
                'image_principale',
            ),
            Fieldset(
                'Produit périssable',
                Row(
                    Column('date_expiration', css_class='form-group col-md-6'),
                    Column('jours_avant_expiration', css_class='form-group col-md-6'),
                ),
            ),
            Fieldset(
                'Paramètres',
                Row(
                    Column('actif', css_class='form-group col-md-3'),
                    Column('en_promotion', css_class='form-group col-md-3'),
                    Column('nouveaute', css_class='form-group col-md-3'),
                    Column('produit_vedette', css_class='form-group col-md-3'),
                ),
            ),
            Submit('submit', 'Enregistrer', css_class='btn btn-primary'),
        )
        
        # Personnaliser les placeholders
        self.fields['reference'].widget.attrs.update({'placeholder': 'Ex: PROD-001'})
        self.fields['nom'].widget.attrs.update({'placeholder': 'Nom du produit'})
        self.fields['sku'].widget.attrs.update({'placeholder': 'SKU unique'})
        self.fields['code_barre'].widget.attrs.update({'placeholder': 'Code-barres EAN13'})
        
        # Messages d'aide
        self.fields['prix_achat'].help_text = 'Prix d\'achat HT'
        self.fields['prix_vente'].help_text = 'Prix de vente HT'
        self.fields['tva'].help_text = 'Taux de TVA en %'
    
    def clean_reference(self):
        reference = self.cleaned_data.get('reference')
        if not reference:
            raise ValidationError('La référence est obligatoire.')
        
        # Vérifier l'unicité (sauf pour le produit en cours de modification)
        qs = Produit.objects.filter(reference=reference)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        
        if qs.exists():
            raise ValidationError('Cette référence existe déjà.')
        
        return reference.upper()
    
    def clean(self):
        cleaned_data = super().clean()
        prix_achat = cleaned_data.get('prix_achat')
        prix_vente = cleaned_data.get('prix_vente')
        
        if prix_achat and prix_vente:
            if prix_vente < prix_achat:
                raise ValidationError('Le prix de vente ne peut pas être inférieur au prix d\'achat.')
        
        return cleaned_data


class CategorieForm(forms.ModelForm):
    class Meta:
        model = Categorie
        fields = ['nom', 'description', 'parent', 'image', 'ordre', 'actif']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer', css_class='btn btn-primary'))
        
        # Exclure la catégorie en cours de modification de la liste des parents possibles
        if self.instance.pk:
            self.fields['parent'].queryset = Categorie.objects.exclude(pk=self.instance.pk)


class MarqueForm(forms.ModelForm):
    class Meta:
        model = Marque
        fields = ['nom', 'description', 'logo', 'site_web', 'actif']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'site_web': forms.URLInput(attrs={'placeholder': 'https://www.exemple.com'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Enregistrer', css_class='btn btn-primary'))


class VarianteForm(forms.ModelForm):
    class Meta:
        model = VarianteProduit
        fields = ['nom', 'valeur', 'sku', 'code_barre', 'prix_supplement', 'stock', 'actif']
        widgets = {
            'prix_supplement': forms.NumberInput(attrs={'step': '0.01'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.produit = kwargs.pop('produit', None)
        super().__init__(*args, **kwargs)
        
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Row(
                Column('nom', css_class='form-group col-md-6'),
                Column('valeur', css_class='form-group col-md-6'),
            ),
            Row(
                Column('sku', css_class='form-group col-md-6'),
                Column('code_barre', css_class='form-group col-md-6'),
            ),
            Row(
                Column('prix_supplement', css_class='form-group col-md-4'),
                Column('stock', css_class='form-group col-md-4'),
                Column('actif', css_class='form-group col-md-4'),
            ),
            Submit('submit', 'Enregistrer', css_class='btn btn-primary'),
        )
        
        self.fields['nom'].help_text = 'Ex: Taille, Couleur, Poids'
        self.fields['valeur'].help_text = 'Ex: M, Rouge, 500g'
        self.fields['prix_supplement'].help_text = 'Prix additionnel par rapport au produit de base'
    
    def clean_sku(self):
        sku = self.cleaned_data.get('sku')
        if not sku:
            raise ValidationError('Le SKU est obligatoire.')
        
        # Vérifier l'unicité
        qs = VarianteProduit.objects.filter(sku=sku)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        
        if qs.exists():
            raise ValidationError('Ce SKU existe déjà.')
        
        return sku.upper()


class ImageProduitForm(forms.ModelForm):
    class Meta:
        model = ImageProduit
        fields = ['image', 'alt_text', 'ordre']
    
    def __init__(self, *args, **kwargs):
        self.produit = kwargs.pop('produit', None)
        super().__init__(*args, **kwargs)


class RechercheProduitsForm(forms.Form):
    """Formulaire de recherche avancée de produits"""
    query = forms.CharField(
        required=False,
        label='Recherche',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nom, référence, code-barres...'
        })
    )
    
    categorie = forms.ModelChoiceField(
        queryset=Categorie.objects.filter(actif=True),
        required=False,
        label='Catégorie',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    marque = forms.ModelChoiceField(
        queryset=Marque.objects.filter(actif=True),
        required=False,
        label='Marque',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    prix_min = forms.DecimalField(
        required=False,
        label='Prix minimum',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01'
        })
    )
    
    prix_max = forms.DecimalField(
        required=False,
        label='Prix maximum',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01'
        })
    )
    
    en_promotion = forms.BooleanField(
        required=False,
        label='En promotion',
        widget=forms.CheckboxInput()
    )
    
    nouveaute = forms.BooleanField(
        required=False,
        label='Nouveauté',
        widget=forms.CheckboxInput()
    )
    
    tri = forms.ChoiceField(
        required=False,
        label='Trier par',
        choices=[
            ('-date_creation', 'Plus récent'),
            ('date_creation', 'Plus ancien'),
            ('nom', 'Nom A-Z'),
            ('-nom', 'Nom Z-A'),
            ('prix_vente', 'Prix croissant'),
            ('-prix_vente', 'Prix décroissant'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class ImportProduitsCsvForm(forms.Form):
    """Formulaire d'import de produits via CSV"""
    fichier = forms.FileField(
        label='Fichier CSV',
        help_text='Format : reference,nom,description,categorie,marque,sku,prix_achat,prix_vente,tva',
        widget=forms.FileInput(attrs={'accept': '.csv'})
    )
    
    ecraser_existants = forms.BooleanField(
        required=False,
        initial=False,
        label='Écraser les produits existants',
        help_text='Si coché, les produits avec la même référence seront mis à jour'
    )
    
    def clean_fichier(self):
        fichier = self.cleaned_data.get('fichier')
        if not fichier.name.endswith('.csv'):
            raise ValidationError('Le fichier doit être au format CSV.')
        
        # Vérifier la taille (max 5MB)
        if fichier.size > 5 * 1024 * 1024:
            raise ValidationError('Le fichier est trop volumineux (max 5MB).')
        
        return fichier