"""
Tests unitarios para los scrapers (con HTTP mockeado via httpx).
"""
import json
from unittest.mock import MagicMock, patch

import pytest

from apps.scrapers.mercadona import MercadonaScraper
from apps.scrapers.dia import DiaScraper
from apps.scrapers.alcampo import AlcampoScraper


def make_response(data: dict | list, status_code: int = 200):
    """Helper: crea un mock de httpx.Response."""
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = data
    mock.raise_for_status = MagicMock()
    return mock


# ---------------------------------------------------------------------------
# Mercadona
# ---------------------------------------------------------------------------

MERCADONA_CATEGORIES = {
    'count': 1,
    'next': None,
    'previous': None,
    'results': [
        {
            'id': 10,
            'name': 'Frutas y verduras',
            'categories': [
                {'id': 101, 'name': 'Frutas', 'order': 1, 'layout': 1, 'published': True, 'is_extended': False},
                {'id': 102, 'name': 'Verduras', 'order': 2, 'layout': 1, 'published': True, 'is_extended': False},
            ],
        }
    ],
}

MERCADONA_PRODUCTS = {
    'products': [
        {
            'id': '1001',
            'display_name': 'Manzana Fuji',
            'brand': '',
            'thumbnail': 'https://img.example.com/1001.jpg',
            'details': {'description': 'Manzana de alta calidad'},
            'price_instructions': {
                'unit_name': 'kg',
                'unit_price': 1.99,
                'reference_price': 1.99,
                'is_new': False,
            },
        }
    ]
}


class TestMercadonaScraper:
    def test_fetch_categories_returns_flat_list(self):
        scraper = MercadonaScraper()
        with patch.object(scraper.client, 'get', return_value=make_response(MERCADONA_CATEGORIES)):
            cats = scraper.fetch_categories()

        assert len(cats) == 3  # 1 padre + 2 hijos
        parent = next(c for c in cats if c['id'] == '10')
        assert parent['parent_id'] is None
        assert parent['name'] == 'Frutas y verduras'

        child = next(c for c in cats if c['id'] == '101')
        assert child['parent_id'] == '10'
        assert child['name'] == 'Frutas'

    def test_fetch_products_parses_price(self):
        scraper = MercadonaScraper()
        with patch.object(scraper.client, 'get', return_value=make_response(MERCADONA_PRODUCTS)):
            products = scraper.fetch_products('101')

        assert len(products) == 1
        p = products[0]
        assert p['id'] == '1001'
        assert p['name'] == 'Manzana Fuji'
        assert p['price'] == 1.99
        assert p['is_on_offer'] is False

    def test_fetch_products_empty_category(self):
        scraper = MercadonaScraper()
        with patch.object(scraper.client, 'get', return_value=make_response({'products': []})):
            products = scraper.fetch_products('999')
        assert products == []


# ---------------------------------------------------------------------------
# Dia (Playwright-based - testeamos solo el parsing, sin browser)
# ---------------------------------------------------------------------------

DIA_PRODUCTS_RESPONSE = {
    'products': [
        {
            'code': 'd001',
            'name': 'Yogur natural',
            'brandName': 'Dia',
            'price': {'value': 0.45},
            'pricePerUnit': {'value': 0.45},
            'image': {'url': 'https://img.dia.es/d001.jpg'},
            'unit': 'ud',
            'potentialPromotions': [],
        }
    ]
}


class TestDiaScraper:
    def test_extract_products_from_response(self):
        """Testea el parser de respuesta JSON sin necesitar Playwright."""
        scraper = DiaScraper()
        products = scraper._extract_products_from_response(DIA_PRODUCTS_RESPONSE)
        assert len(products) == 1
        p = products[0]
        assert p['id'] == 'd001'
        assert p['name'] == 'Yogur natural'
        assert p['price'] == 0.45
        assert p['is_on_offer'] is False

    def test_extract_products_handles_nested_data(self):
        """Testea extracción con datos anidados en 'data'."""
        scraper = DiaScraper()
        data = {'data': {'products': DIA_PRODUCTS_RESPONSE['products']}}
        products = scraper._extract_products_from_response(data)
        assert len(products) == 1

    def test_extract_products_empty(self):
        scraper = DiaScraper()
        assert scraper._extract_products_from_response({}) == []
        assert scraper._extract_products_from_response([]) == []


# ---------------------------------------------------------------------------
# Alcampo (httpx para categorías - testeamos sin Playwright)
# ---------------------------------------------------------------------------

ALCAMPO_CATEGORIES = [
    {
        'categoryId': 'cat-alc-1',
        'name': 'Bebidas',
        'retailerCategoryId': 'BEB',
        'productCount': 150,
        'childCategories': [
            {
                'categoryId': 'cat-alc-2',
                'name': 'Aguas',
                'retailerCategoryId': 'AGU',
                'productCount': 30,
                'childCategories': [],
            }
        ],
    }
]

ALCAMPO_PRODUCTS_V5 = {
    'totalProducts': 1,
    'productGroups': [
        {
            'products': [
                {
                    'product': {
                        'productId': 'uuid-alc-001',
                        'retailerProductId': 'alc-001',
                        'name': 'Agua Bezoya 1.5L',
                        'brand': 'Bezoya',
                        'packSizeDescription': '1.5L',
                        'price': {'amount': '0.65', 'currency': 'EUR'},
                        'unitPrice': {'price': {'amount': '0.43', 'currency': 'EUR'}, 'unit': 'fop.price.per.l'},
                        'promotions': [],
                    }
                }
            ]
        }
    ],
}


class TestAlcampoScraper:
    def test_fetch_categories_flattens_tree(self):
        """Testea que fetch_categories aplana 2 niveles de jerarquía."""
        scraper = AlcampoScraper()
        with patch.object(scraper.client, 'get', return_value=make_response(ALCAMPO_CATEGORIES)):
            cats = scraper.fetch_categories()
        assert len(cats) == 2
        ids = {c['id'] for c in cats}
        assert 'cat-alc-1' in ids
        assert 'cat-alc-2' in ids

    def test_parse_item(self):
        """Testea el parser de un item v5."""
        scraper = AlcampoScraper()
        item = ALCAMPO_PRODUCTS_V5['productGroups'][0]['products'][0]['product']
        parsed = scraper._parse_item(item)
        assert parsed['id'] == 'alc-001'
        assert parsed['name'] == 'Agua Bezoya 1.5L'
        assert parsed['price'] == 0.65
        assert parsed['unit_price'] == 0.43
        assert parsed['is_on_offer'] is False

    def test_fetch_products_uses_v5_structure(self):
        """Testea que fetch_products parsea la estructura productGroups de v5."""
        scraper = AlcampoScraper()
        with patch.object(scraper.client, 'get', return_value=make_response(ALCAMPO_PRODUCTS_V5)):
            prods = scraper.fetch_products('cat-alc-2')
        assert len(prods) == 1
        assert prods[0]['price'] == 0.65

