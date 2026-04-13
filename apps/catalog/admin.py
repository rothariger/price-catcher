from django.contrib import admin
from django.utils.html import format_html

from .models import Supermarket, Category, Product, CanonicalProduct


@admin.register(CanonicalProduct)
class CanonicalProductAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'ean', 'brand', 'variant', 'size', 'supermarket_count', 'created_at')
    search_fields = ('name', 'brand', 'ean', 'variant')
    list_filter = ('brand',)

    @admin.display(description='Supers')
    def supermarket_count(self, obj):
        return obj.products.values('supermarket').distinct().count()


class CategoryInline(admin.TabularInline):
    model = Category
    extra = 0
    fields = ('external_id', 'name', 'parent')
    show_change_link = True


@admin.register(Supermarket)
class SupermarketAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'base_url', 'is_active', 'product_count', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [CategoryInline]
    actions = ['activate', 'deactivate', 'trigger_sync']

    @admin.display(description='Productos')
    def product_count(self, obj):
        return obj.products.count()

    @admin.action(description='Activar supermercados seleccionados')
    def activate(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} supermercado(s) activado(s).')

    @admin.action(description='Desactivar supermercados seleccionados')
    def deactivate(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} supermercado(s) desactivado(s).')

    @admin.action(description='🔄 Sincronizar precios ahora')
    def trigger_sync(self, request, queryset):
        from django_q.tasks import async_task
        count = 0
        for supermarket in queryset.filter(is_active=True):
            async_task('apps.scrapers.tasks.sync_supermarket_prices', supermarket.slug)
            count += 1
        self.message_user(request, f'Sincronización iniciada para {count} supermercado(s). Revisá el monitor de Django Q.')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'supermarket', 'parent', 'external_id', 'product_count')
    list_filter = ('supermarket',)
    search_fields = ('name', 'external_id')
    autocomplete_fields = ('supermarket', 'parent')

    @admin.display(description='Productos')
    def product_count(self, obj):
        return obj.products.count()


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'supermarket', 'category', 'brand', 'unit',
                    'current_price', 'is_on_offer', 'is_active', 'updated_at')
    list_filter = ('supermarket', 'is_active', 'category')
    search_fields = ('name', 'brand', 'external_id')
    autocomplete_fields = ('supermarket', 'category')
    readonly_fields = ('external_id', 'thumbnail_preview', 'created_at', 'updated_at')
    fieldsets = (
        ('Identificación', {
            'fields': ('supermarket', 'category', 'external_id')
        }),
        ('Datos del producto', {
            'fields': ('name', 'brand', 'description', 'unit', 'thumbnail_url', 'thumbnail_preview')
        }),
        ('Estado', {
            'fields': ('is_active', 'created_at', 'updated_at')
        }),
    )
    list_per_page = 50

    @admin.display(description='Precio actual')
    def current_price(self, obj):
        snap = obj.price_snapshots.order_by('-captured_at').first()
        if snap:
            return f'{snap.price} €'
        return '—'

    @admin.display(description='Oferta')
    def is_on_offer(self, obj):
        snap = obj.price_snapshots.order_by('-captured_at').first()
        if snap and snap.is_on_offer:
            return format_html('<span style="color:green;font-weight:bold;">✔</span>')
        return '—'

    @admin.display(description='Imagen')
    def thumbnail_preview(self, obj):
        if obj.thumbnail_url:
            return format_html('<img src="{}" style="max-height:80px;">', obj.thumbnail_url)
        return '—'
