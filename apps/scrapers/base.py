"""
Clase base abstracta para todos los scrapers de supermercados.

Cada scraper debe implementar:
  - fetch_categories() -> list[dict]  con claves: id, name, parent_id (opt)
  - fetch_products(category_id) -> list[dict]  con claves: id, name, price,
    unit_price (opt), brand (opt), description (opt), thumbnail_url (opt),
    unit (opt), is_on_offer (opt), offer_description (opt)
"""
from abc import ABC, abstractmethod

import httpx


class BaseScraper(ABC):
    supermarket_slug: str = ''
    base_url: str = ''

    def __init__(self):
        self.client = httpx.Client(
            headers={
                'User-Agent': (
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                    'AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/124.0.0.0 Safari/537.36'
                )
            },
            timeout=30,
            follow_redirects=True,
        )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.client.close()

    @abstractmethod
    def fetch_categories(self) -> list[dict]:
        """Retorna lista de categorías del supermercado."""

    @abstractmethod
    def fetch_products(self, category_id: str) -> list[dict]:
        """Retorna lista de productos de una categoría."""

    def close(self):
        self.client.close()


class PlaywrightBaseScraper(BaseScraper):
    """
    Scraper base que usa Playwright (Chrome headless) para supermercados
    con protección anti-bot (Cloudflare, Akamai, etc.).

    Estrategia: navega cada página de categoría con Playwright e intercepta
    las llamadas XHR/fetch para capturar los datos JSON de productos.
    """

    # Subclases definen qué patrón de URL interceptar para productos
    intercept_pattern: str = ''
    # URL de la página de categorías del supermercado
    categories_page_url: str = ''

    def __init__(self):
        super().__init__()
        self._playwright = None
        self._browser = None
        self._context = None

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=True)
        self._context = self._browser.new_context(
            user_agent=(
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/124.0.0.0 Safari/537.36'
            ),
            locale='es-ES',
            extra_http_headers={'Accept-Language': 'es-ES,es;q=0.9'},
        )
        return self

    def __exit__(self, *args):
        for fn in [
            lambda: self._context and self._context.close(),
            lambda: self._browser and self._browser.close(),
            lambda: self._playwright and self._playwright.stop(),
            lambda: self.client.close(),
        ]:
            try:
                fn()
            except BaseException:
                pass

    def _new_page(self):
        return self._context.new_page()

