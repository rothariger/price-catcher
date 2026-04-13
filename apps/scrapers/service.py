"""
Servicio de sincronización: ejecuta un scraper y persiste los datos en la BD.

Reglas clave:
- Solo se inserta un PriceSnapshot si el precio o el estado de oferta cambió.
- Cada Product con EAN se enlaza automáticamente a un CanonicalProduct.
"""
import logging

from apps.catalog.models import Supermarket, Category, Product, CanonicalProduct
from apps.prices.models import PriceSnapshot
from apps.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


def _resolve_canonical(raw_p: dict) -> CanonicalProduct:
    """
    Busca o crea el CanonicalProduct asociado a este producto.

    - Si tiene EAN: dedup fiable entre supermercados.
    - Sin EAN: crea un canonical propio usando {slug}:{external_id} como clave sintética
      (prefijado con '_' para diferenciarlo de EANs reales). Permite búsqueda aunque
      no haya comparativa cross-super.
    """
    ean = raw_p.get('ean', '').strip()

    if ean:
        canonical, _ = CanonicalProduct.objects.get_or_create(
            ean=ean,
            defaults={
                'name': raw_p.get('name', ''),
                'brand': raw_p.get('brand', ''),
                'variant': raw_p.get('variant', ''),
                'size': raw_p.get('size', ''),
                'unit': raw_p.get('unit', ''),
            },
        )
        return canonical

    # Sin EAN: clave sintética — usamos un hash corto del slug+id para no exceder max_length=20
    import hashlib
    raw_key = f"{raw_p.get('supermarket_slug', 'x')}:{raw_p['id']}"
    short_hash = hashlib.md5(raw_key.encode()).hexdigest()[:16]  # 16 hex chars = 16 bytes
    synthetic_ean = f"_{short_hash}"  # 17 chars, cabe en max_length=20
    canonical, _ = CanonicalProduct.objects.get_or_create(
        ean=synthetic_ean,
        defaults={
            'name': raw_p.get('name', ''),
            'brand': raw_p.get('brand', ''),
            'variant': '',
            'size': raw_p.get('size', raw_p.get('unit', '')),
            'unit': raw_p.get('unit', ''),
        },
    )
    return canonical


def _should_save_snapshot(product: Product, new_price: float, new_is_on_offer: bool) -> bool:
    """
    Retorna True solo si el precio o el estado de oferta cambió respecto al último snapshot.
    Esto evita insertar miles de filas duplicadas cada día.
    """
    last = PriceSnapshot.objects.filter(product=product).order_by('-captured_at').first()
    if last is None:
        return True
    return float(last.price) != new_price or last.is_on_offer != new_is_on_offer


def _collect_data(
    scraper: BaseScraper,
    progress_callback=None,
    cancel_event=None,
) -> tuple[list[dict], dict[str, list[dict]], int]:
    """
    Fase 1: Extrae categorías y productos usando el scraper (puede usar Playwright).
    Devuelve (raw_cats, raw_products_by_cat, errors) sin tocar la BD.

    progress_callback(current, total, cat_name, n_products) — se llama después de
    cada categoría para que el caller pueda mostrar progreso.

    cancel_event (threading.Event) — si se activa, se interrumpe el bucle de categorías
    limpiamente entre llamadas al scraper.
    """
    errors = 0
    try:
        raw_cats = scraper.fetch_categories()
    except Exception as exc:
        logger.error('[%s] Error al obtener categorías: %s', scraper.supermarket_slug, exc)
        return [], {}, errors

    leaf_cats = [c for c in raw_cats if c.get('parent_id')] or raw_cats
    total = len(leaf_cats)
    raw_products_by_cat: dict[str, list[dict]] = {}

    for i, raw_cat in enumerate(leaf_cats):
        if cancel_event and cancel_event.is_set():
            logger.info('[%s] Sync cancelado en categoría %d/%d', scraper.supermarket_slug, i + 1, total)
            break
        try:
            prods = scraper.fetch_products(raw_cat['id'])
            raw_products_by_cat[raw_cat['id']] = prods
            if progress_callback:
                progress_callback(i + 1, total, raw_cat.get('name', raw_cat['id']), len(prods))
        except Exception as exc:
            logger.warning('[%s] Error en categoría %s: %s', scraper.supermarket_slug, raw_cat['id'], exc)
            errors += 1
            if progress_callback:
                progress_callback(i + 1, total, raw_cat.get('name', raw_cat['id']), 0)

    return raw_cats, raw_products_by_cat, errors


def _persist_data(
    slug: str,
    base_url: str,
    raw_cats: list[dict],
    raw_products_by_cat: dict[str, list[dict]],
    scrape_errors: int,
) -> dict:
    """
    Fase 2: Persiste categorías y productos en la BD.
    Se llama DESPUÉS de que el scraper (Playwright) ya fue cerrado.
    """
    supermarket, _ = Supermarket.objects.get_or_create(
        slug=slug,
        defaults={'name': slug.capitalize(), 'base_url': base_url},
    )

    summary = {'products': 0, 'snapshots': 0, 'skipped': 0, 'errors': scrape_errors}
    cat_map: dict[str, Category] = {}

    parents = [c for c in raw_cats if not c.get('parent_id')]
    children = [c for c in raw_cats if c.get('parent_id')]

    for raw in parents:
        cat, _ = Category.objects.update_or_create(
            supermarket=supermarket,
            external_id=raw['id'],
            defaults={'name': raw['name'], 'parent': None},
        )
        cat_map[raw['id']] = cat

    for raw in children:
        parent = cat_map.get(raw['parent_id'])
        cat, _ = Category.objects.update_or_create(
            supermarket=supermarket,
            external_id=raw['id'],
            defaults={'name': raw['name'], 'parent': parent},
        )
        cat_map[raw['id']] = cat

    for cat_id, raw_products in raw_products_by_cat.items():
        for raw_p in raw_products:
            # Descartar productos sin nombre — no aportan valor
            name = raw_p.get('name', '').strip()
            if not name:
                summary['skipped'] += 1
                continue
            try:
                ean = raw_p.get('ean', '').strip()
                raw_p['supermarket_slug'] = slug
                canonical = _resolve_canonical(raw_p)

                product, _ = Product.objects.update_or_create(
                    supermarket=supermarket,
                    external_id=raw_p['id'],
                    defaults={
                        'name': raw_p.get('name', ''),
                        'brand': raw_p.get('brand', ''),
                        'description': raw_p.get('description', ''),
                        'thumbnail_url': raw_p.get('thumbnail_url', ''),
                        'unit': raw_p.get('unit', ''),
                        'ean': ean,
                        'canonical': canonical,
                        'category': cat_map.get(cat_id),
                        'is_active': True,
                    },
                )
                summary['products'] += 1

                new_price = raw_p.get('price', 0)
                new_is_on_offer = raw_p.get('is_on_offer', False)

                if new_price > 0:
                    if _should_save_snapshot(product, float(new_price), new_is_on_offer):
                        PriceSnapshot.objects.create(
                            product=product,
                            price=new_price,
                            unit_price=raw_p.get('unit_price'),
                            is_on_offer=new_is_on_offer,
                            offer_description=raw_p.get('offer_description', ''),
                        )
                        summary['snapshots'] += 1
                    else:
                        summary['skipped'] += 1

            except Exception as exc:
                logger.warning('[%s] Error al guardar producto %s: %s', slug, raw_p.get('id'), exc)
                summary['errors'] += 1

    logger.info('[%s] Sync completado: %s', slug, summary)
    return summary


def sync_supermarket(scraper: BaseScraper, progress_callback=None) -> dict:
    """
    Ejecuta el scraper completo para un supermercado.
    Útil cuando el caller ya gestiona el ciclo de vida de Playwright por separado
    (por ejemplo, en tests o en scrapers httpx-only como Mercadona).

    Retorna un resumen: {'products': N, 'snapshots': N, 'skipped': N, 'errors': N}
    """
    raw_cats, raw_products_by_cat, errors = _collect_data(scraper, progress_callback)
    return _persist_data(scraper.supermarket_slug, scraper.base_url, raw_cats, raw_products_by_cat, errors)


