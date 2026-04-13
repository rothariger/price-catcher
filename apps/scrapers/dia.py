"""
Scraper para Dia España.

Usa Playwright (Chrome headless) para bypass de Akamai Bot Manager.
Estrategia:
  - Navega la página de categorías y espera las respuestas de la API interna
  - Intercepta las llamadas XHR/fetch para capturar productos JSON
"""
import json
import logging
import re

from .base import PlaywrightBaseScraper

logger = logging.getLogger(__name__)

BASE = 'https://www.dia.es'


class DiaScraper(PlaywrightBaseScraper):
    supermarket_slug = 'dia'
    base_url = BASE

    # Patrones de URL de las API internas que usa Dia
    PRODUCT_API_PATTERNS = [
        '/api/v1/search-back',
        '/api/v2/search-back',
        '/api/v1/catalog',
        '/api/v2/catalog',
        'products',
    ]

    def fetch_categories(self) -> list[dict]:
        """Obtiene las categorías de Dia navegando su sitio con Playwright."""
        page = self._new_page()
        categories = []
        try:
            logger.info('[dia] Cargando pagina de categorias...')
            page.goto(f'{BASE}/', wait_until='domcontentloaded', timeout=30_000)
            page.wait_for_timeout(3000)  # esperar que cargue el JS

            # Buscar links de categorías en el menú
            cat_links = page.query_selector_all('a[href*="/c/"], a[href*="/categoria/"], nav a')
            seen = set()
            for link in cat_links:
                href = link.get_attribute('href') or ''
                text = (link.inner_text() or '').strip()
                if href and text and href not in seen and len(text) > 2:
                    cat_id = href if href.startswith('/') else href.replace(BASE, '')
                    if cat_id and cat_id not in ('/', ''):
                        seen.add(href)
                        categories.append({'id': cat_id, 'name': text, 'parent_id': None})

            logger.info('[dia] %d categorias encontradas', len(categories))
        except Exception as exc:
            logger.error('[dia] Error obteniendo categorias: %s', exc)
        finally:
            page.close()
        return categories

    def fetch_products(self, category_path: str) -> list[dict]:
        """
        Navega la página de categoría de Dia e intercepta las respuestas de API
        para capturar los productos.
        """
        page = self._new_page()
        captured_products = []

        def handle_response(response):
            url = response.url
            if response.status != 200:
                return
            # Solo interceptar respuestas JSON con datos de productos
            ct = response.headers.get('content-type', '')
            if 'json' not in ct:
                return
            if not any(p in url for p in self.PRODUCT_API_PATTERNS):
                return
            try:
                data = response.json()
                items = self._extract_products_from_response(data)
                if items:
                    captured_products.extend(items)
                    logger.debug('[dia] %d productos capturados de %s', len(items), url)
            except Exception:
                pass

        page.on('response', handle_response)

        try:
            url = f'{BASE}{category_path}' if category_path.startswith('/') else category_path
            logger.debug('[dia] Scraping: %s', url)
            page.goto(url, wait_until='networkidle', timeout=45_000)
            # Scroll para lazy loading
            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            page.wait_for_timeout(2000)
        except Exception as exc:
            logger.error('[dia] Error scraping %s: %s', category_path, exc)
        finally:
            page.close()

        return captured_products

    def _extract_products_from_response(self, data: dict | list) -> list[dict]:
        if isinstance(data, list):
            items = data
        else:
            items = (
                data.get('products')
                or data.get('results')
                or data.get('items')
                or data.get('data', {}).get('products', [])
                or []
            )

        products = []
        for item in items:
            if not isinstance(item, dict):
                continue
            price_data = item.get('price', item.get('currentPrice', {}))
            price = (
                price_data.get('value', 0) if isinstance(price_data, dict)
                else float(price_data or 0)
            )
            unit_price_data = item.get('pricePerUnit', {})
            unit_price = unit_price_data.get('value') if isinstance(unit_price_data, dict) else None

            products.append({
                'id': str(item.get('code', item.get('id', item.get('productId', '')))),
                'name': item.get('name', item.get('title', '')),
                'brand': item.get('brandName', item.get('brand', '')),
                'description': item.get('description', ''),
                'thumbnail_url': (
                    item.get('image', {}).get('url', '')
                    if isinstance(item.get('image'), dict)
                    else item.get('imageUrl', '')
                ),
                'unit': item.get('unit', item.get('baseUnit', '')),
                'price': float(price) if price else 0.0,
                'unit_price': float(unit_price) if unit_price else None,
                'is_on_offer': item.get('isDiscount', False) or bool(item.get('potentialPromotions')),
                'offer_description': ', '.join(
                    p.get('description', '') for p in item.get('potentialPromotions', [])
                    if isinstance(p, dict)
                ),
            })
        return products

