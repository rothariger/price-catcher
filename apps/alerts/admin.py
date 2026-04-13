from django.contrib import admin
from django.utils.html import format_html

from .models import Alert


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('who', 'canonical_product', 'target_price',
                    'current_price', 'status_badge', 'triggered_at', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'email', 'canonical_product__name')
    readonly_fields = ('token', 'triggered_at', 'created_at')
    autocomplete_fields = ('user', 'canonical_product')
    actions = ['reactivate']

    @admin.display(description='Usuario / Email')
    def who(self, obj):
        return obj.user.username if obj.user else obj.email

    @admin.display(description='Precio actual')
    def current_price(self, obj):
        best = (
            obj.canonical_product.products
            .prefetch_related('price_snapshots')
            .order_by('price_snapshots__price')
            .first()
        )
        if best:
            snap = best.price_snapshots.order_by('-captured_at').first()
            return f'{snap.price} €' if snap else '—'
        return '—'

    @admin.display(description='Estado')
    def status_badge(self, obj):
        if obj.triggered_at:
            return format_html('<span style="color:green;font-weight:bold;">✔ Disparada</span>')
        if obj.is_active:
            return format_html('<span style="color:orange;">⏳ Activa</span>')
        return format_html('<span style="color:gray;">✘ Inactiva</span>')

    @admin.action(description='Reactivar alertas seleccionadas')
    def reactivate(self, request, queryset):
        updated = queryset.update(is_active=True, triggered_at=None)
        self.message_user(request, f'{updated} alerta(s) reactivada(s).')

