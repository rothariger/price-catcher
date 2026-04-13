"""
Fixtures compartidas para todos los tests.
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.catalog.models import Supermarket, Category, Product, CanonicalProduct
from apps.prices.models import PriceSnapshot
from apps.alerts.models import Alert

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123',
    )


@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def supermarket(db):
    return Supermarket.objects.create(
        name='Mercadona',
        slug='mercadona',
        base_url='https://tienda.mercadona.es',
    )


@pytest.fixture
def category(supermarket):
    return Category.objects.create(
        supermarket=supermarket,
        external_id='cat-1',
        name='Frutas y verduras',
    )


@pytest.fixture
def canonical_product(db):
    return CanonicalProduct.objects.create(
        ean='8410188011009',
        name='Manzana Fuji',
        brand='',
        variant='',
        size='1kg',
    )


@pytest.fixture
def product(supermarket, category, canonical_product):
    return Product.objects.create(
        supermarket=supermarket,
        category=category,
        external_id='prod-1',
        name='Manzana Fuji',
        brand='',
        unit='kg',
        ean='8410188011009',
        canonical=canonical_product,
    )


@pytest.fixture
def price_snapshot(product):
    return PriceSnapshot.objects.create(
        product=product,
        price='1.99',
        unit_price='1.99',
        is_on_offer=False,
    )


@pytest.fixture
def offer_snapshot(product):
    return PriceSnapshot.objects.create(
        product=product,
        price='0.99',
        is_on_offer=True,
        offer_description='Oferta semana',
    )


@pytest.fixture
def alert(user, canonical_product):
    return Alert.objects.create(
        user=user,
        canonical_product=canonical_product,
        target_price='1.50',
    )


@pytest.fixture
def anonymous_alert(canonical_product):
    return Alert.objects.create(
        email='anon@example.com',
        canonical_product=canonical_product,
        target_price='1.50',
    )

