from rest_framework import serializers
from django.db.models import Min

from apps.catalog.models import Supermarket, Category, Product, CanonicalProduct
from apps.prices.models import PriceSnapshot


class SupermarketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supermarket
        fields = ('id', 'name', 'slug', 'base_url', 'is_active')


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'external_id', 'name', 'parent')


class ProductListSerializer(serializers.ModelSerializer):
    supermarket_name = serializers.CharField(source='supermarket.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    current_price = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ('id', 'external_id', 'name', 'brand', 'thumbnail_url',
                  'unit', 'supermarket_name', 'category_name', 'current_price')

    def get_current_price(self, obj) -> dict | None:
        snapshot = obj.price_snapshots.order_by('-captured_at').first()
        if snapshot:
            return {
                'price': snapshot.price,
                'is_on_offer': snapshot.is_on_offer,
                'offer_description': snapshot.offer_description,
                'captured_at': snapshot.captured_at,
            }
        return None


class ProductDetailSerializer(ProductListSerializer):
    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + ('description', 'created_at', 'updated_at')


class PriceSnapshotSerializer(serializers.ModelSerializer):
    product = serializers.SerializerMethodField()

    class Meta:
        model = PriceSnapshot
        fields = ('id', 'price', 'unit_price', 'currency', 'is_on_offer',
                  'offer_description', 'captured_at', 'product')

    def get_product(self, obj) -> dict | None:
        if hasattr(obj, 'product') and obj.product:
            return {
                'supermarket': obj.product.supermarket.name,
                'supermarket_slug': obj.product.supermarket.slug,
            }
        return None


# ── Canonical ────────────────────────────────────────────────────────────────

class CanonicalProductSearchSerializer(serializers.ModelSerializer):
    """Serializer ligero para resultados de búsqueda/autocomplete."""
    current_best_price = serializers.SerializerMethodField()
    supermarket_count = serializers.SerializerMethodField()

    class Meta:
        model = CanonicalProduct
        fields = ('id', 'ean', 'name', 'brand', 'variant', 'size', 'unit',
                  'current_best_price', 'supermarket_count')

    def get_current_best_price(self, obj):
        best = None
        for product in obj.products.filter(is_active=True):
            snap = product.price_snapshots.order_by('-captured_at').first()
            if snap and (best is None or snap.price < best):
                best = snap.price
        return best  # plain decimal or None

    def get_supermarket_count(self, obj) -> int:
        return obj.products.filter(is_active=True).values('supermarket').distinct().count()


class PriceBySupermercatSerializer(serializers.Serializer):
    """Precio actual de un producto en un supermercado específico."""
    supermarket = serializers.CharField(source='supermarket.name')
    supermarket_slug = serializers.CharField(source='supermarket.slug')
    product_id = serializers.IntegerField(source='id')
    product_name = serializers.CharField(source='name')
    thumbnail_url = serializers.URLField()
    current_price = serializers.SerializerMethodField()
    is_on_offer = serializers.SerializerMethodField()
    offer_description = serializers.SerializerMethodField()

    def _latest_snap(self, obj):
        return obj.price_snapshots.order_by('-captured_at').first()

    def get_current_price(self, obj):
        snap = self._latest_snap(obj)
        return snap.price if snap else None

    def get_is_on_offer(self, obj):
        snap = self._latest_snap(obj)
        return snap.is_on_offer if snap else False

    def get_offer_description(self, obj):
        snap = self._latest_snap(obj)
        return snap.offer_description if snap else ''


class CanonicalProductDetailSerializer(serializers.ModelSerializer):
    prices_by_supermarket = serializers.SerializerMethodField()
    current_best_price = serializers.SerializerMethodField()
    all_time_low = serializers.SerializerMethodField()

    class Meta:
        model = CanonicalProduct
        fields = ('id', 'ean', 'name', 'brand', 'variant', 'size', 'unit',
                  'current_best_price', 'all_time_low', 'prices_by_supermarket', 'created_at')

    def get_current_best_price(self, obj) -> float | None:
        best = None
        for product in obj.products.filter(is_active=True):
            snap = product.price_snapshots.order_by('-captured_at').first()
            if snap and (best is None or snap.price < best):
                best = snap.price
        return best

    def get_all_time_low(self, obj) -> float | None:
        result = PriceSnapshot.objects.filter(
            product__canonical=obj
        ).aggregate(min_price=Min('price'))
        return result['min_price']

    def get_prices_by_supermarket(self, obj) -> list:
        products = obj.products.filter(is_active=True).select_related('supermarket')
        serializer = PriceBySupermercatSerializer(products, many=True)
        return serializer.data

