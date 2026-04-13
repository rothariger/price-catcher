from django.urls import path

from .views import (
    SupermarketListView, ProductListView, ProductDetailView, ProductPriceHistoryView,
    CanonicalProductSearchView, CanonicalProductDetailView, CanonicalPriceHistoryView,
)

urlpatterns = [
    path('search/', CanonicalProductSearchView.as_view(), name='canonical-search'),
    path('supermarkets/', SupermarketListView.as_view(), name='supermarket-list'),
    path('products/', ProductListView.as_view(), name='product-list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='product-detail'),
    path('products/<int:pk>/prices/', ProductPriceHistoryView.as_view(), name='product-prices'),
    path('canonical/<int:pk>/', CanonicalProductDetailView.as_view(), name='canonical-detail'),
    path('canonical/<int:pk>/prices/', CanonicalPriceHistoryView.as_view(), name='canonical-prices'),
]
