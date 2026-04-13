from django.contrib import admin
from django.utils.html import format_html

from .models import PriceSnapshot


@admin.register(PriceSnapshot)
class PriceSnapshotAdmin(admin.ModelAdmin):
    list_display = ('product', 'supermarket', 'colored_price', 'unit_price',
                    'currency', 'is_on_offer', 'offer_description', 'captured_at')
    list_filter = ('is_on_offer', 'currency', 'product__supermarket')
    search_fields = ('product__name', 'product__brand')
    readonly_fields = ('product', 'price', 'unit_price', 'currency',
                       'is_on_offer', 'offer_description', 'captured_at')
    date_hierarchy = 'captured_at'
    list_per_page = 100

    def has_add_permission(self, request):
        return False  # Los snapshots solo los crea el scraper

    def has_change_permission(self, request, obj=None):
        return False  # Append-only

    @admin.display(description='Supermercado')
    def supermarket(self, obj):
        return obj.product.supermarket.name

    @admin.display(description='Precio')
    def colored_price(self, obj):
        color = 'green' if obj.is_on_offer else 'black'
        return format_html('<span style="color:{};">{} €</span>', color, obj.price)
