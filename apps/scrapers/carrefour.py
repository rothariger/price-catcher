"""
Scraper para Carrefour España.

Usa Playwright (Chrome headless) para bypass de Cloudflare WAF.
Estrategia:
  - Categorías: del sitemap XML (obtenido vía Playwright)
  - Productos: navega cada página de categoría, extrae datos del HTML SSR
    (atributos app_price en .product-card__parent) y EAN del dataLayer GTM.
"""
import logging
import random
import re
import time

from .base import PlaywrightBaseScraper

logger = logging.getLogger(__name__)

BASE = 'https://www.carrefour.es'
SITEMAP_URL = f'{BASE}/sitemap/food/categories/categorySitemap-00000-of-00001.xml'
# Delay entre categorías para evitar bloqueo de Cloudflare (segundos)
REQUEST_DELAY_MIN = 2.5
REQUEST_DELAY_MAX = 4.5


class CarrefourScraper(PlaywrightBaseScraper):
    supermarket_slug = 'carrefour'
    base_url = BASE

    def fetch_categories(self) -> list[dict]:
        """Obtiene categorias del sitemap XML de Carrefour via Playwright."""
        page = self._new_page()
        categories = []
        try:
            logger.info('[carrefour] Obteniendo sitemap de categorias...')
            page.goto(SITEMAP_URL, wait_until='domcontentloaded', timeout=30_000)
            content = page.content()
            urls = re.findall(r'<loc>\s*(https://www\.carrefour\.es[^<]+)\s*</loc>', content)
            if not urls:
                urls = re.findall(r'https://www\.carrefour\.es/[^\s<"\']+', content)
            for url in urls:
                segs = url.rstrip('/').split('/')
                if len(segs) >= 8:
                    cat_id = url.replace(BASE, '')
                    name = segs[-3].replace('-', ' ').title()
                    categories.append({'id': cat_id, 'name': name, 'parent_id': None})
            logger.info('[carrefour] %d categorias encontradas', len(categories))
        except Exception as exc:
            logger.error('[carrefour] Error obteniendo categorias: %s', exc)
        finally:
            page.close()
        return categories

    def fetch_products(self, category_path: str) -> list[dict]:
        """
        Navega la pagina de categoria de Carrefour con un contexto fresco + stealth
        para evitar el bloqueo de Cloudflare. Extrae productos del HTML SSR y
        enriquece con EAN del dataLayer GTM.
        """
        from playwright_stealth import Stealth
        stealth = Stealth()

        # Contexto fresco por categoría para reset de fingerprint/cookies
        ctx = self._browser.new_context(
            user_agent=(
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            ),
            locale='es-ES',
            extra_http_headers={'Accept-Language': 'es-ES,es;q=0.9'},
            viewport={'width': 1280, 'height': 1080},
        )
        stealth.apply_stealth_sync(ctx)
        page = ctx.new_page()
        products = []
        try:
            url = f'{BASE}{category_path}'
            logger.debug('[carrefour] Scraping: %s', url)
            page.goto(url, wait_until='domcontentloaded', timeout=30_000)
            page.wait_for_timeout(4000)

            if 'Cloudflare' in page.title() or 'Attention Required' in page.title():
                logger.warning('[carrefour] Cloudflare block en %s', url)
                return []

            page_height = page.evaluate('document.body.scrollHeight')
            step = 700
            for pos in range(step, page_height + step, step):
                page.evaluate(f'window.scrollTo(0, {pos})')
                page.wait_for_timeout(150)
            page.wait_for_timeout(1000)

            ean_map = {}
            data_layer = page.evaluate('window.dataLayer || []')
            for entry in data_layer:
                if not entry:
                    continue
                items_list = (entry.get('ecommerce') or {}).get('items', [])
                for it in items_list:
                    item_id = str(it.get('item_id', ''))
                    ean = str(it.get('item_ean', ''))
                    if item_id and ean:
                        ean_map[item_id] = ean

            raw = page.evaluate("""
                () => {
                    const cards = document.querySelectorAll('.product-card__parent');
                    return Array.from(cards).map(card => {
                        const link = card.querySelector('a[href*="/supermercado/"]');
                        const href = link ? link.getAttribute('href') : '';
                        const form = card.querySelector('form[action*="/items/"]');
                        const formAction = form ? form.getAttribute('action') : '';
                        const eanMatch = formAction.match(/ean=([0-9]+)/);
                        const formEan = eanMatch ? eanMatch[1] : '';
                        const itemMatch = formAction.match(/\\/items\\/([0-9]+)/);
                        const smsId = itemMatch ? itemMatch[1].replace(/0+$/, '') : '';
                        const badge = card.querySelector('[class*="badge--offer"],[class*="badge--promo"],[class*="discount"],[class*="oferta"]');
                        return {
                            href: href,
                            smsId: smsId,
                            formEan: formEan,
                            price: card.getAttribute('app_price') || '',
                            pricePerUnit: card.getAttribute('app_price_per_unit') || '',
                            isOffer: badge !== null
                        };
                    });
                }
            """)

            for item in raw:
                parsed = self._parse_item(item, ean_map)
                if parsed and parsed.get('price', 0) > 0:
                    products.append(parsed)

        except Exception as exc:
            logger.error('[carrefour] Error scraping %s: %s', category_path, exc)
        finally:
            try:
                ctx.close()
            except BaseException:
                pass
            # Delay aleatorio para evitar detección de Cloudflare
            try:
                time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
            except BaseException:
                pass

        return products

    def _parse_item(self, item: dict, ean_map: dict) -> dict | None:
        href = item.get('href', '')
        if not href:
            return None

        parts = href.strip('/').split('/')
        name_slug = parts[1] if len(parts) >= 2 else ''
        name = name_slug.replace('-', ' ').title() if name_slug else ''

        prod_match = re.search(r'/R-([^/]+)/p', href)
        product_id = prod_match.group(1) if prod_match else name_slug

        sms_id = item.get('smsId', '')
        ean = item.get('formEan') or ean_map.get(sms_id, '')

        price_raw = item.get('price', '').replace('\u20ac', '').replace(',', '.').strip()
        try:
            price = float(price_raw)
        except (ValueError, TypeError):
            price = 0.0

        unit_raw = item.get('pricePerUnit', '').replace('\u20ac', '').replace(',', '.').split('/')[0].strip()
        try:
            unit_price = float(unit_raw) if unit_raw else None
        except (ValueError, TypeError):
            unit_price = None

        return {
            'id': product_id,
            'name': name,
            'brand': '',
            'description': '',
            'thumbnail_url': '',
            'unit': '',
            'ean': ean,
            'price': price,
            'unit_price': unit_price,
            'is_on_offer': item.get('isOffer', False),
            'offer_description': '',
        }
