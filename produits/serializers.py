from rest_framework import serializers
from .models import Produit, Categorie, Marque, VarianteProduit, ImageProduit


class CategorieSerializer(serializers.ModelSerializer):
    parent_nom = serializers.CharField(source='parent.nom', read_only=True)
    chemin_complet = serializers.CharField(source='obtenir_chemin_complet', read_only=True)
    nombre_produits = serializers.SerializerMethodField()
    
    class Meta:
        model = Categorie
        fields = [
            'id', 'nom', 'slug', 'description', 'parent', 'parent_nom',
            'chemin_complet', 'image', 'ordre', 'actif', 'nombre_produits',
            'date_creation'
        ]
        read_only_fields = ['slug', 'date_creation']
    
    def get_nombre_produits(self, obj):
        return obj.produits.filter(actif=True).count()


class MarqueSerializer(serializers.ModelSerializer):
    nombre_produits = serializers.SerializerMethodField()
    
    class Meta:
        model = Marque
        fields = [
            'id', 'nom', 'slug', 'description', 'logo', 'site_web',
            'actif', 'nombre_produits', 'date_creation'
        ]
        read_only_fields = ['slug', 'date_creation']
    
    def get_nombre_produits(self, obj):
        return obj.produits.filter(actif=True).count()


class ImageProduitSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImageProduit
        fields = ['id', 'image', 'alt_text', 'ordre', 'date_ajout']


class VarianteProduitSerializer(serializers.ModelSerializer):
    produit_nom = serializers.CharField(source='produit.nom', read_only=True)
    prix_total = serializers.SerializerMethodField()
    
    class Meta:
        model = VarianteProduit
        fields = [
            'id', 'produit', 'produit_nom', 'nom', 'valeur', 'sku',
            'code_barre', 'prix_supplement', 'prix_total', 'stock',
            'actif', 'date_creation'
        ]
    
    def get_prix_total(self, obj):
        return obj.produit.prix_vente + obj.prix_supplement


class ProduitListSerializer(serializers.ModelSerializer):
    """Serializer léger pour les listes de produits"""
    categorie_nom = serializers.CharField(source='categorie.nom', read_only=True)
    marque_nom = serializers.CharField(source='marque.nom', read_only=True)
    prix_ttc = serializers.DecimalField(
        source='calculer_prix_ttc',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    marge = serializers.DecimalField(
        source='calculer_marge',
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    
    class Meta:
        model = Produit
        fields = [
            'id', 'reference', 'nom', 'categorie_nom', 'marque_nom',
            'prix_vente', 'prix_ttc', 'marge', 'image_principale',
            'actif', 'en_promotion', 'nouveaute'
        ]


class ProduitDetailSerializer(serializers.ModelSerializer):
    """Serializer complet pour les détails d'un produit"""
    categorie = CategorieSerializer(read_only=True)
    marque = MarqueSerializer(read_only=True)
    images = ImageProduitSerializer(many=True, read_only=True)
    variantes = VarianteProduitSerializer(many=True, read_only=True)
    
    categorie_id = serializers.PrimaryKeyRelatedField(
        queryset=Categorie.objects.all(),
        source='categorie',
        write_only=True,
        required=False
    )
    marque_id = serializers.PrimaryKeyRelatedField(
        queryset=Marque.objects.all(),
        source='marque',
        write_only=True,
        required=False
    )
    
    prix_ttc = serializers.DecimalField(
        source='calculer_prix_ttc',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    marge = serializers.DecimalField(
        source='calculer_marge',
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    
    stock_total = serializers.SerializerMethodField()
    
    class Meta:
        model = Produit
        fields = [
            'id', 'reference', 'nom', 'slug', 'description_courte',
            'description_longue', 'categorie', 'categorie_id', 'marque',
            'marque_id', 'code_barre', 'sku', 'prix_achat', 'prix_vente',
            'prix_ttc', 'marge', 'tva', 'unite_mesure', 'poids',
            'image_principale', 'images', 'variantes', 'date_expiration',
            'jours_avant_expiration', 'actif', 'en_promotion', 'nouveaute',
            'produit_vedette', 'stock_total', 'date_creation', 'date_modification'
        ]
        read_only_fields = ['slug', 'date_creation', 'date_modification']
    
    def get_stock_total(self, obj):
        return sum(stock.quantite_disponible for stock in obj.stocks.all())
    
    def validate(self, data):
        """Validation personnalisée"""
        prix_achat = data.get('prix_achat')
        prix_vente = data.get('prix_vente')
        
        if prix_achat and prix_vente:
            if prix_vente < prix_achat:
                raise serializers.ValidationError(
                    "Le prix de vente ne peut pas être inférieur au prix d'achat."
                )
        
        return data


class ProduitCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour créer/modifier un produit"""
    
    class Meta:
        model = Produit
        fields = [
            'reference', 'nom', 'description_courte', 'description_longue',
            'categorie', 'marque', 'code_barre', 'sku', 'prix_achat',
            'prix_vente', 'tva', 'unite_mesure', 'poids', 'image_principale',
            'date_expiration', 'jours_avant_expiration', 'actif', 'en_promotion',
            'nouveaute', 'produit_vedette'
        ]
    
    def validate_reference(self, value):
        """Vérifier l'unicité de la référence"""
        instance = self.instance
        if instance:
            # En mode édition, exclure l'instance actuelle
            if Produit.objects.exclude(pk=instance.pk).filter(reference=value).exists():
                raise serializers.ValidationError("Cette référence existe déjà.")
        else:
            # En mode création
            if Produit.objects.filter(reference=value).exists():
                raise serializers.ValidationError("Cette référence existe déjà.")
        
        return value.upper()
    
    def validate_sku(self, value):
        """Vérifier l'unicité du SKU"""
        instance = self.instance
        if instance:
            if Produit.objects.exclude(pk=instance.pk).filter(sku=value).exists():
                raise serializers.ValidationError("Ce SKU existe déjà.")
        else:
            if Produit.objects.filter(sku=value).exists():
                raise serializers.ValidationError("Ce SKU existe déjà.")
        
        return value.upper()


class ProduitStatsSerializer(serializers.Serializer):
    """Serializer pour les statistiques d'un produit"""
    produit_id = serializers.IntegerField()
    nom = serializers.CharField()
    quantite_vendue = serializers.IntegerField()
    chiffre_affaires = serializers.DecimalField(max_digits=12, decimal_places=2)
    nombre_ventes = serializers.IntegerField()
    stock_actuel = serializers.IntegerField()


class ProduitImportSerializer(serializers.Serializer):
    """Serializer pour l'import de produits"""
    reference = serializers.CharField(max_length=50)
    nom = serializers.CharField(max_length=300)
    description = serializers.CharField(required=False, allow_blank=True)
    categorie = serializers.CharField(max_length=200, required=False)
    marque = serializers.CharField(max_length=200, required=False)
    sku = serializers.CharField(max_length=100)
    prix_achat = serializers.DecimalField(max_digits=10, decimal_places=2)
    prix_vente = serializers.DecimalField(max_digits=10, decimal_places=2)
    tva = serializers.DecimalField(max_digits=5, decimal_places=2, default=10.00)
    
    def validate(self, data):
        if data['prix_vente'] < data['prix_achat']:
            raise serializers.ValidationError(
                "Le prix de vente ne peut pas être inférieur au prix d'achat."
            )
        return data
    
    def create(self, validated_data):
        """Créer ou mettre à jour un produit lors de l'import"""
        # Récupérer ou créer la catégorie
        categorie = None
        if validated_data.get('categorie'):
            categorie, _ = Categorie.objects.get_or_create(
                nom=validated_data.pop('categorie')
            )
        
        # Récupérer ou créer la marque
        marque = None
        if validated_data.get('marque'):
            marque, _ = Marque.objects.get_or_create(
                nom=validated_data.pop('marque')
            )
        
        # Créer ou mettre à jour le produit
        produit, created = Produit.objects.update_or_create(
            reference=validated_data['reference'],
            defaults={
                **validated_data,
                'categorie': categorie,
                'marque': marque,
            }
        )
        
        return produit