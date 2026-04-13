from django.db import models


class Supermarket(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    base_url = models.URLField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'supermercado'
        verbose_name_plural = 'supermercados'
        ordering = ['name']

    def __str__(self):
        return self.name


class CanonicalProduct(models.Model):
    """
    Representa un producto físico único, independiente del supermercado.
    Varios Product (de distintos supers) apuntan al mismo CanonicalProduct
    cuando tienen el mismo EAN o se resuelven como equivalentes.
    """
    ean = models.CharField(max_length=20, unique=True, db_index=True, help_text='Código de barras EAN/GTIN')
    name = models.CharField(max_length=300)
    brand = models.CharField(max_length=200, blank=True)
    variant = models.CharField(max_length=200, blank=True, help_text='Ej: Zero, Original, Integral')
    size = models.CharField(max_length=100, blank=True, help_text='Ej: 2L, 500ml, 1kg')
    unit = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'producto canónico'
        verbose_name_plural = 'productos canónicos'
        ordering = ['brand', 'name', 'variant', 'size']

    def __str__(self):
        parts = [p for p in (self.brand, self.name, self.variant, self.size) if p]
        return ' — '.join(parts)


class Category(models.Model):
    supermarket = models.ForeignKey(Supermarket, on_delete=models.CASCADE, related_name='categories')
    external_id = models.CharField(max_length=100)
    name = models.CharField(max_length=200)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='children')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'categoría'
        verbose_name_plural = 'categorías'
        unique_together = ('supermarket', 'external_id')
        ordering = ['supermarket', 'name']

    def __str__(self):
        return f'{self.supermarket.slug} / {self.name}'


class Product(models.Model):
    supermarket = models.ForeignKey(Supermarket, on_delete=models.CASCADE, related_name='products')
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name='products')
    canonical = models.ForeignKey(
        CanonicalProduct, null=True, blank=True, on_delete=models.SET_NULL, related_name='products'
    )
    external_id = models.CharField(max_length=100)
    ean = models.CharField(max_length=20, blank=True, db_index=True, help_text='Código de barras EAN/GTIN')
    name = models.CharField(max_length=300)
    brand = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    thumbnail_url = models.URLField(blank=True)
    unit = models.CharField(max_length=50, blank=True, help_text='Ej: kg, ud, l')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'producto'
        verbose_name_plural = 'productos'
        unique_together = ('supermarket', 'external_id')
        ordering = ['name']

    def __str__(self):
        return f'[{self.supermarket.slug}] {self.name}'

