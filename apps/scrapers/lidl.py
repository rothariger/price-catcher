"""
Scraper para Lidl España.

Lidl expone una API JSON para sus ofertas semanales y catálogo.
  - GET https://www.lidl.es/c/api/sections    → secciones/categorías
  - Las páginas de producto son HTML, se parsean con BeautifulSoup
"""
from .base import BaseScraper


class LidlScraper(BaseScraper):
    supermarket_slug = 'lidl'
    base_url = 'https://www.lidl.es'

    SECTIONS_URL = 'https://www.lidl.es/c/api/sections'
    PRODUCTS_URL = 'https://www.lidl.es/c/api/sections/{section_id}/products'

    def fetch_categories(self) -> list[dict]:
        resp = self.client.get(self.SECTIONS_URL)
        resp.raise_for_status()
        data = resp.json()

        categories = []
        for section in data if isinstance(data, list) else data.get('sections', []):
            categories.append({
                'id': str(section.get('id', section.get('key', ''))),
                'name': section.get('name', section.get('title', '')),
                'parent_id': None,
            })
        return categories

    def fetch_products(self, category_id: str) -> list[dict]:
        url = self.PRODUCTS_URL.format(section_id=category_id)
        resp = self.client.get(url)
        resp.raise_for_status()
        data = resp.json()

        products = []
        items = data if isinstance(data, list) else data.get('products', data.get('items', []))
        for item in items:
            price = item.get('price', item.get('currentRetailPrice', 0))
            products.append({
                'id': str(item.get('id', item.get('productId', ''))),
                'name': item.get('name', item.get('fullName', '')),
                'brand': item.get('brand', 'Lidl'),
                'description': item.get('description', ''),
                'thumbnail_url': item.get('imageUrl', item.get('image', '')),
                'unit': item.get('unit', item.get('baseUnit', '')),
                'price': float(price) if price else 0.0,
                'unit_price': None,
                'is_on_offer': bool(item.get('isOffer', item.get('isDiscount', False))),
                'offer_description': item.get('offerBadge', ''),
            })
        return products
