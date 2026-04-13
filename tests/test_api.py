"""
Tests de integración para la API REST.
"""
import pytest
from decimal import Decimal

from apps.catalog.models import Supermarket, Product, CanonicalProduct
from apps.prices.models import PriceSnapshot
from apps.alerts.models import Alert


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestAuthAPI:
    def test_register(self, api_client):
        resp = api_client.post('/api/auth/register/', {
            'username': 'newuser',
            'email': 'new@example.com',
            'password': 'securepass123',
        })
        assert resp.status_code == 201
        assert resp.data['username'] == 'newuser'

    def test_register_duplicate_username(self, api_client, user):
        resp = api_client.post('/api/auth/register/', {
            'username': 'testuser',
            'email': 'other@example.com',
            'password': 'securepass123',
        })
        assert resp.status_code == 400

    def test_token_obtain(self, api_client, user):
        resp = api_client.post('/api/auth/token/', {
            'username': 'testuser',
            'password': 'testpass123',
        })
        assert resp.status_code == 200
        assert 'access' in resp.data
        assert 'refresh' in resp.data

    def test_token_wrong_password(self, api_client, user):
        resp = api_client.post('/api/auth/token/', {
            'username': 'testuser',
            'password': 'wrongpass',
        })
        assert resp.status_code == 401

    def test_me_requires_auth(self, api_client):
        resp = api_client.get('/api/auth/me/')
        assert resp.status_code == 401

    def test_me_returns_user(self, auth_client, user):
        resp = auth_client.get('/api/auth/me/')
        assert resp.status_code == 200
        assert resp.data['username'] == 'testuser'


# ---------------------------------------------------------------------------
# Catálogo
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestSupermarketAPI:
    def test_list_is_public(self, api_client, supermarket):
        resp = api_client.get('/api/supermarkets/')
        assert resp.status_code == 200
        assert resp.data['count'] == 1
        assert resp.data['results'][0]['slug'] == 'mercadona'

    def test_inactive_supermarket_excluded(self, api_client, supermarket):
        supermarket.is_active = False
        supermarket.save()
        resp = api_client.get('/api/supermarkets/')
        assert resp.data['count'] == 0


@pytest.mark.django_db
class TestProductAPI:
    def test_list_requires_auth(self, api_client, product):
        resp = api_client.get('/api/products/')
        assert resp.status_code == 401

    def test_list_returns_products(self, auth_client, product, price_snapshot):
        resp = auth_client.get('/api/products/')
        assert resp.status_code == 200
        assert resp.data['count'] == 1
        result = resp.data['results'][0]
        assert result['name'] == 'Manzana Fuji'
        assert result['current_price']['price'] == Decimal('1.99')

    def test_filter_by_supermarket(self, auth_client, supermarket, product):
        other_super = Supermarket.objects.create(
            name='Lidl', slug='lidl', base_url='https://www.lidl.es'
        )
        Product.objects.create(
            supermarket=other_super, external_id='lidl-1', name='Pan Lidl'
        )
        resp = auth_client.get('/api/products/?supermarket=mercadona')
        assert resp.data['count'] == 1
        assert resp.data['results'][0]['name'] == 'Manzana Fuji'

    def test_search_by_name(self, auth_client, product):
        resp = auth_client.get('/api/products/?search=Manzana')
        assert resp.data['count'] == 1

        resp = auth_client.get('/api/products/?search=Patatas')
        assert resp.data['count'] == 0

    def test_detail(self, auth_client, product):
        resp = auth_client.get(f'/api/products/{product.pk}/')
        assert resp.status_code == 200
        assert resp.data['name'] == 'Manzana Fuji'

    def test_price_history(self, auth_client, product, price_snapshot, offer_snapshot):
        resp = auth_client.get(f'/api/products/{product.pk}/prices/')
        assert resp.status_code == 200
        assert resp.data['count'] == 2


# ---------------------------------------------------------------------------
# Canonical products
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCanonicalSearchAPI:
    def test_search_returns_results(self, api_client, canonical_product):
        resp = api_client.get('/api/search/?q=Manzana')
        assert resp.status_code == 200
        assert resp.data['count'] == 1
        assert resp.data['results'][0]['name'] == 'Manzana Fuji'

    def test_search_empty_q_returns_empty(self, api_client, canonical_product):
        resp = api_client.get('/api/search/?q=a')
        assert resp.status_code == 200
        assert resp.data['count'] == 0

    def test_search_no_match(self, api_client, canonical_product):
        resp = api_client.get('/api/search/?q=Patatas')
        assert resp.status_code == 200
        assert resp.data['count'] == 0

    def test_canonical_detail(self, api_client, canonical_product, product, price_snapshot):
        resp = api_client.get(f'/api/canonical/{canonical_product.pk}/')
        assert resp.status_code == 200
        assert resp.data['name'] == 'Manzana Fuji'
        assert 'current_best_price' in resp.data
        assert 'prices_by_supermarket' in resp.data

    def test_canonical_price_history(self, api_client, canonical_product, product, price_snapshot, offer_snapshot):
        resp = api_client.get(f'/api/canonical/{canonical_product.pk}/prices/')
        assert resp.status_code == 200
        assert resp.data['count'] == 2


# ---------------------------------------------------------------------------
# Alertas (usuarios con cuenta)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestAlertAPI:
    def test_list_requires_auth(self, api_client):
        resp = api_client.get('/api/alerts/')
        assert resp.status_code == 401

    def test_create_alert(self, auth_client, canonical_product):
        resp = auth_client.post('/api/alerts/', {
            'canonical_product': canonical_product.pk,
            'target_price': '1.50',
        })
        assert resp.status_code == 201
        assert Alert.objects.count() == 1

    def test_list_own_alerts_only(self, auth_client, alert, canonical_product, db):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        other_user = User.objects.create_user(username='other', password='pass')
        Alert.objects.create(user=other_user, canonical_product=canonical_product, target_price='1.00')

        resp = auth_client.get('/api/alerts/')
        assert resp.data['count'] == 1
        assert resp.data['results'][0]['target_price'] == '1.50'

    def test_delete_alert(self, auth_client, alert):
        resp = auth_client.delete(f'/api/alerts/{alert.pk}/')
        assert resp.status_code == 204
        assert Alert.objects.count() == 0

    def test_cannot_delete_other_users_alert(self, api_client, alert, db):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        other = User.objects.create_user(username='other2', password='pass')
        api_client.force_authenticate(user=other)
        resp = api_client.delete(f'/api/alerts/{alert.pk}/')
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Alertas anónimas (sin cuenta)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestAnonymousAlertAPI:
    def test_create_anonymous_alert(self, api_client, canonical_product):
        resp = api_client.post('/api/alerts/anonymous/', {
            'email': 'user@example.com',
            'canonical_product': canonical_product.pk,
            'target_price': '1.20',
        })
        assert resp.status_code == 201
        assert Alert.objects.filter(email='user@example.com').exists()
        alert = Alert.objects.get(email='user@example.com')
        assert alert.token is not None
        assert alert.user is None

    def test_create_anonymous_alert_requires_email(self, api_client, canonical_product):
        resp = api_client.post('/api/alerts/anonymous/', {
            'canonical_product': canonical_product.pk,
            'target_price': '1.20',
        })
        assert resp.status_code == 400
        assert 'email' in resp.data

    def test_manage_alert_by_token(self, api_client, anonymous_alert):
        resp = api_client.get(f'/api/alerts/manage/{anonymous_alert.token}/')
        assert resp.status_code == 200
        assert resp.data['target_price'] == '1.50'

    def test_manage_invalid_token_returns_404(self, api_client):
        resp = api_client.get('/api/alerts/manage/00000000-0000-0000-0000-000000000000/')
        assert resp.status_code == 404

    def test_cancel_alert_by_token(self, api_client, anonymous_alert):
        resp = api_client.delete(f'/api/alerts/cancel/{anonymous_alert.token}/')
        assert resp.status_code == 200
        anonymous_alert.refresh_from_db()
        assert anonymous_alert.is_active is False

    def test_cancel_invalid_token_returns_404(self, api_client):
        resp = api_client.delete('/api/alerts/cancel/00000000-0000-0000-0000-000000000000/')
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Servicio de sincronización
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestSyncService:
    def test_sync_creates_products_and_snapshots(self):
        from unittest.mock import patch, MagicMock
        from apps.scrapers.service import sync_supermarket

        mock_scraper = MagicMock()
        mock_scraper.supermarket_slug = 'test-super'
        mock_scraper.base_url = 'https://test.example.com'
        mock_scraper.fetch_categories.return_value = [
            {'id': 'c1', 'name': 'Frutas', 'parent_id': None},
        ]
        mock_scraper.fetch_products.return_value = [
            {
                'id': 'p1',
                'name': 'Naranja',
                'brand': '',
                'description': '',
                'thumbnail_url': '',
                'unit': 'kg',
                'price': 1.20,
                'unit_price': None,
                'is_on_offer': False,
                'offer_description': '',
                'ean': '',
            }
        ]

        summary = sync_supermarket(mock_scraper)

        assert summary['products'] == 1
        assert summary['snapshots'] == 1
        assert summary['errors'] == 0
        assert Product.objects.filter(external_id='p1').exists()
        assert PriceSnapshot.objects.filter(product__external_id='p1').exists()

    def test_sync_idempotent(self):
        """Llamar sync dos veces no duplica productos ni snapshots si el precio no cambia."""
        from unittest.mock import MagicMock
        from apps.scrapers.service import sync_supermarket

        def make_scraper():
            mock = MagicMock()
            mock.supermarket_slug = 'test-idem'
            mock.base_url = 'https://idem.example.com'
            mock.fetch_categories.return_value = [{'id': 'c1', 'name': 'Cat', 'parent_id': None}]
            mock.fetch_products.return_value = [
                {'id': 'p1', 'name': 'Pan', 'brand': '', 'description': '', 'thumbnail_url': '',
                 'unit': 'ud', 'price': 0.90, 'unit_price': None, 'is_on_offer': False,
                 'offer_description': '', 'ean': ''}
            ]
            return mock

        sync_supermarket(make_scraper())
        sync_supermarket(make_scraper())

        # Solo 1 producto (idempotente)
        assert Product.objects.filter(external_id='p1', supermarket__slug='test-idem').count() == 1
        # Solo 1 snapshot (precio no cambió — dedup activo)
        assert PriceSnapshot.objects.filter(product__external_id='p1').count() == 1

    def test_snapshot_dedup_no_save_if_price_unchanged(self):
        """Si el precio no cambia, no se crea un segundo snapshot."""
        from unittest.mock import MagicMock
        from apps.scrapers.service import sync_supermarket

        def make_scraper():
            mock = MagicMock()
            mock.supermarket_slug = 'test-dedup'
            mock.base_url = 'https://dedup.example.com'
            mock.fetch_categories.return_value = [{'id': 'c1', 'name': 'Cat', 'parent_id': None}]
            mock.fetch_products.return_value = [
                {'id': 'p1', 'name': 'Leche', 'brand': '', 'description': '', 'thumbnail_url': '',
                 'unit': 'L', 'price': 0.80, 'unit_price': None, 'is_on_offer': False,
                 'offer_description': '', 'ean': ''}
            ]
            return mock

        sync_supermarket(make_scraper())
        sync_supermarket(make_scraper())  # mismo precio

        assert PriceSnapshot.objects.filter(product__external_id='p1').count() == 1

    def test_snapshot_saved_when_price_changes(self):
        """Si el precio cambia, se crea un nuevo snapshot."""
        from unittest.mock import MagicMock
        from apps.scrapers.service import sync_supermarket

        def make_scraper(price):
            mock = MagicMock()
            mock.supermarket_slug = 'test-change'
            mock.base_url = 'https://change.example.com'
            mock.fetch_categories.return_value = [{'id': 'c1', 'name': 'Cat', 'parent_id': None}]
            mock.fetch_products.return_value = [
                {'id': 'p1', 'name': 'Agua', 'brand': '', 'description': '', 'thumbnail_url': '',
                 'unit': 'L', 'price': price, 'unit_price': None, 'is_on_offer': False,
                 'offer_description': '', 'ean': ''}
            ]
            return mock

        sync_supermarket(make_scraper(0.50))
        sync_supermarket(make_scraper(0.45))  # precio bajó

        assert PriceSnapshot.objects.filter(product__external_id='p1').count() == 2


# ---------------------------------------------------------------------------
# Evaluación de alertas
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestEvaluateAlerts:
    def test_alert_triggered_when_price_at_target(self, user, product, canonical_product):
        PriceSnapshot.objects.create(product=product, price='1.20')
        alert = Alert.objects.create(
            user=user, canonical_product=canonical_product, target_price='1.50'
        )

        from apps.scrapers.tasks import evaluate_alerts
        triggered = evaluate_alerts()

        assert triggered == 1
        alert.refresh_from_db()
        assert alert.is_active is False
        assert alert.triggered_at is not None

    def test_alert_not_triggered_when_price_above_target(self, user, product, canonical_product):
        PriceSnapshot.objects.create(product=product, price='2.50')
        Alert.objects.create(
            user=user, canonical_product=canonical_product, target_price='1.50'
        )

        from apps.scrapers.tasks import evaluate_alerts
        triggered = evaluate_alerts()

        assert triggered == 0

