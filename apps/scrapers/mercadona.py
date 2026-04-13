"""
Scraper para Mercadona.

Utiliza la API REST no oficial de tienda.mercadona.es.

Estructura actual de la API (3 niveles):
  GET /api/categories/
    → results[]: sección (ej: "Agua y refrescos")
        categories[]: subcategoría (ej: "Agua")
            NO tiene productos directamente

  GET /api/categories/{subcat_id}/
    → categories[]: grupos de productos (ej: "Agua sin gas")
        products[]: lista de productos con precios
"""
from .base import BaseScraper


class MercadonaScraper(BaseScraper):
    supermarket_slug = 'mercadona'
    base_url = 'https://tienda.mercadona.es'

    def __init__(self):
        super().__init__()
        self.client.headers.update({'Accept-Language': 'es'})

    def fetch_categories(self) -> list[dict]:
        resp = self.client.get(f'{self.base_url}/api/categories/')
        resp.raise_for_status()
        data = resp.json()

        categories = []
        for top in data.get('results', []):
            categories.append({
                'id': str(top['id']),
                'name': top['name'],
                'parent_id': None,
            })
            for sub in top.get('categories', []):
                categories.append({
                    'id': str(sub['id']),
                    'name': sub['name'],
                    'parent_id': str(top['id']),
                })
        return categories

    def fetch_products(self, category_id: str) -> list[dict]:
        """
        La API devuelve la subcategoría con grupos de productos anidados:
        { categories: [{ name: "Agua sin gas", products: [...] }, ...] }
        Iteramos todos los grupos y aplanamos los productos.
        """
        resp = self.client.get(f'{self.base_url}/api/categories/{category_id}/')
        resp.raise_for_status()
        data = resp.json()

        products = []

        # Los productos pueden estar en `products` (nivel raíz) o en sub-grupos `categories[].products`
        raw_products = data.get('products', [])
        for group in data.get('categories', []):
            raw_products = raw_products + group.get('products', [])

        for product in raw_products:
            price_info = product.get('price_instructions', {})
            unit_price_raw = price_info.get('unit_price', 0)
            ref_price_raw = price_info.get('reference_price', 0)

            try:
                unit_price = float(unit_price_raw) if unit_price_raw else 0.0
            except (ValueError, TypeError):
                unit_price = 0.0

            try:
                ref_price = float(ref_price_raw) if ref_price_raw else None
            except (ValueError, TypeError):
                ref_price = None

            # Detectar oferta: precio bajado o nuevo
            is_on_offer = bool(
                price_info.get('price_decreased') or price_info.get('is_new')
            )
            prev_price = price_info.get('previous_unit_price')
            offer_desc = f'Antes {prev_price}€' if prev_price else (
                'Novedad' if price_info.get('is_new') else ''
            )

            unit_size = price_info.get('unit_size', '')
            size_format = price_info.get('size_format', '')
            packaging = product.get('packaging', '') or ''
            size = f"{unit_size} {size_format}".strip() if unit_size else packaging

            products.append({
                'id': str(product['id']),
                'name': product.get('display_name', ''),
                'brand': product.get('brand', ''),
                'description': '',
                'thumbnail_url': product.get('thumbnail', ''),
                'unit': size_format or packaging,
                'size': size,
                'price': unit_price,
                'unit_price': ref_price,
                'is_on_offer': is_on_offer,
                'offer_description': offer_desc,
                'ean': '',  # Mercadona no expone EAN en su API
            })

        return products

