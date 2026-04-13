"""
Scraper para Alcampo (Auchan España).

Estrategia: httpx puro (sin Playwright).
  - Categorías: GET /api/webproductpagews/v1/categories (no requiere auth)
  - Productos: GET /api/webproductpagews/v5/product-pages?categoryId={uuid}
    (no requiere regionId — funciona con la v5 sin sesión de entrega)
"""
import logging

from .base import BaseScraper

logger = logging.getLogger(__name__)

BASE = 'https://www.compraonline.alcampo.es'


class AlcampoScraper(BaseScraper):
    supermarket_slug = 'alcampo'
    base_url = BASE

    HEADERS = {
        'Accept': 'application/json',
        'Accept-Language': 'es-ES,es;q=0.9',
        'Origin': BASE,
        'Referer': f'{BASE}/',
    }
    PAGE_SIZE = 50

    def __init__(self):
        super().__init__()
        self.client.headers.update(self.HEADERS)

    def fetch_categories(self) -> list[dict]:
        """Obtiene categorías hasta 2 niveles de profundidad via httpx."""
        resp = self.client.get(
            f'{BASE}/api/webproductpagews/v1/categories',
            params={'decoration': 'false', 'categoryDepth': 2},
        )
        resp.raise_for_status()
        raw = resp.json()

        categories = []

        def collect(cats, parent_id=None, depth=0):
            for cat in cats:
                if not isinstance(cat, dict):
                    continue
                cid = cat.get('categoryId', '')
                name = cat.get('name', '')
                if not cid or not name:
                    continue
                # Ignorar categorías de folletos/promociones temporales
                if 'Folleto' in name or 'Folletos' in name:
                    continue
                categories.append({'id': cid, 'name': name, 'parent_id': parent_id})
                if depth < 1:
                    children = cat.get('childCategories', [])
                    if children:
                        collect(children, parent_id=cid, depth=depth + 1)

        collect(raw)
        logger.info('[alcampo] %d categorias', len(categories))
        return categories

    def fetch_products(self, category_id: str) -> list[dict]:
        """
        Obtiene productos de una categoría via API v5 (sin regionId).
        Los productos están bajo productGroups[].products[].product
        """
        products = []
        page_num = 0

        while True:
            try:
                resp = self.client.get(
                    f'{BASE}/api/webproductpagews/v5/product-pages',
                    params={
                        'categoryId': category_id,
                        'limit': self.PAGE_SIZE,
                        'page': page_num,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
            except Exception as exc:
                logger.error('[alcampo] Error categoria %s page %d: %s', category_id, page_num, exc)
                break

            total = data.get('totalProducts', 0) if isinstance(data, dict) else 0
            product_groups = data.get('productGroups', []) if isinstance(data, dict) else []

            batch = []
            for group in product_groups:
                for item_wrapper in group.get('products', []):
                    item = item_wrapper.get('product', item_wrapper)
                    parsed = self._parse_item(item)
                    if parsed:
                        batch.append(parsed)

            products.extend(batch)

            if not batch or len(products) >= total:
                break
            page_num += 1

        logger.debug('[alcampo] Categoria %s: %d productos', category_id, len(products))
        return products

    def _parse_item(self, item: dict) -> dict | None:
        if not isinstance(item, dict):
            return None

        price_info = item.get('price', {})
        if isinstance(price_info, dict):
            price = float(price_info.get('amount', 0) or 0)
        else:
            price = float(price_info or 0)

        unit_price_info = item.get('unitPrice', {})
        unit_price = None
        if isinstance(unit_price_info, dict):
            inner = unit_price_info.get('price', {})
            if isinstance(inner, dict):
                unit_price = float(inner.get('amount', 0) or 0) or None

        promotions = item.get('promotions', [])
        is_on_offer = bool(promotions)
        offer_description = '; '.join(
            p.get('description', '') for p in promotions if isinstance(p, dict)
        )

        product_id = item.get('productId', '')
        thumbnail_url = (
            f'{BASE}/images/products/{product_id}/200x200.jpg'
            if product_id
            else ''
        )

        return {
            'id': str(item.get('retailerProductId', product_id)),
            'name': item.get('name', ''),
            'brand': item.get('brand', ''),
            'description': item.get('packSizeDescription', ''),
            'thumbnail_url': thumbnail_url,
            'unit': item.get('packSizeDescription', ''),
            'price': price,
            'unit_price': unit_price,
            'is_on_offer': is_on_offer,
            'offer_description': offer_description,
        }
