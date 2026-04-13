from rest_framework import generics, filters
from rest_framework.permissions import AllowAny

from .models import Supermarket, Product, CanonicalProduct
from .serializers import (
    SupermarketSerializer, ProductListSerializer, ProductDetailSerializer,
    PriceSnapshotSerializer, CanonicalProductSearchSerializer, CanonicalProductDetailSerializer,
)
from apps.prices.models import PriceSnapshot


class SupermarketListView(generics.ListAPIView):
    queryset = Supermarket.objects.filter(is_active=True)
    serializer_class = SupermarketSerializer
    permission_classes = (AllowAny,)


class ProductListView(generics.ListAPIView):
    serializer_class = ProductListSerializer
    filter_backends = (filters.SearchFilter,)
    search_fields = ('name', 'brand', 'description')

    def get_queryset(self):
        qs = Product.objects.filter(is_active=True).select_related('supermarket', 'category')
        supermarket = self.request.query_params.get('supermarket')
        category = self.request.query_params.get('category')
        if supermarket:
            qs = qs.filter(supermarket__slug=supermarket)
        if category:
            qs = qs.filter(category__id=category)
        return qs


class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.filter(is_active=True).select_related('supermarket', 'category')
    serializer_class = ProductDetailSerializer


class ProductPriceHistoryView(generics.ListAPIView):
    serializer_class = PriceSnapshotSerializer

    def get_queryset(self):
        return (
            PriceSnapshot.objects
            .filter(product_id=self.kwargs['pk'])
            .order_by('-captured_at')
        )


# ── Canonical ─────────────────────────────────────────────────────────────────

class CanonicalProductSearchView(generics.ListAPIView):
    """
    GET /api/search/?q=coca+cola
    Búsqueda de productos canónicos para el autocomplete del frontend.
    """
    serializer_class = CanonicalProductSearchSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        q = self.request.query_params.get('q', '').strip()
        if len(q) < 2:
            return CanonicalProduct.objects.none()
        return (
            CanonicalProduct.objects
            .filter(name__icontains=q)
            .prefetch_related('products__price_snapshots', 'products__supermarket')
            .order_by('brand', 'name', 'variant', 'size')[:20]
        )


class CanonicalProductDetailView(generics.RetrieveAPIView):
    """
    GET /api/canonical/{id}/
    Detalle completo: mejor precio, tabla comparativa entre supers, mínimo histórico.
    """
    queryset = CanonicalProduct.objects.prefetch_related(
        'products__supermarket', 'products__price_snapshots'
    )
    serializer_class = CanonicalProductDetailSerializer
    permission_classes = (AllowAny,)


class CanonicalPriceHistoryView(generics.ListAPIView):
    """
    GET /api/canonical/{id}/prices/?supermarket=mercadona
    Historial de snapshots de todos los products del canonical (o filtrado por super).
    """
    serializer_class = PriceSnapshotSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        canonical_id = self.kwargs['pk']
        qs = PriceSnapshot.objects.filter(
            product__canonical_id=canonical_id
        ).select_related('product__supermarket').order_by('-captured_at')

        supermarket = self.request.query_params.get('supermarket')
        if supermarket:
            qs = qs.filter(product__supermarket__slug=supermarket)
        return qs
