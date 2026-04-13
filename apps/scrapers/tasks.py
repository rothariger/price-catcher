"""
Tareas Django Q para sincronización de precios y evaluación de alertas.

Para registrar el schedule ejecutar:
    python manage.py shell -c "from apps.scrapers.tasks import register_schedules; register_schedules()"
"""
import logging

from django_q.models import Schedule

logger = logging.getLogger(__name__)

SCRAPERS = {
    'mercadona': 'apps.scrapers.mercadona.MercadonaScraper',
    'dia': 'apps.scrapers.dia.DiaScraper',
    'carrefour': 'apps.scrapers.carrefour.CarrefourScraper',
    'alcampo': 'apps.scrapers.alcampo.AlcampoScraper',
}


def sync_supermarket_prices(slug: str, progress_callback=None, cancel_event=None) -> dict:
    """
    Tarea que instancia el scraper correspondiente y ejecuta la sincronización.

    Dos fases para evitar conflicto entre Playwright (asyncio) y Django ORM:
      Fase 1 (dentro del with): Scraping de datos con el browser activo.
      Fase 2 (fuera del with): Persistencia en BD (sin Playwright corriendo).

    progress_callback(current, total, cat_name, n_products) — opcional.
    cancel_event (threading.Event) — si se activa, la fase 1 se interrumpe limpiamente.
    """
    import importlib
    from apps.scrapers.service import _collect_data, _persist_data

    scraper_path = SCRAPERS.get(slug)
    if not scraper_path:
        logger.error('Scraper no encontrado para slug: %s', slug)
        return {}

    module_path, class_name = scraper_path.rsplit('.', 1)
    module = importlib.import_module(module_path)
    scraper_class = getattr(module, class_name)

    # Fase 1: Scraping (Playwright puede estar activo aquí)
    with scraper_class() as scraper:
        raw_cats, raw_products_by_cat, errors = _collect_data(scraper, progress_callback, cancel_event)
        base_url = scraper.base_url

    # Fase 2: Persistencia en BD (Playwright ya cerrado)
    return _persist_data(slug, base_url, raw_cats, raw_products_by_cat, errors)


def evaluate_alerts() -> int:
    """
    Evalúa todas las alertas activas y marca las que han alcanzado su precio objetivo.
    Busca el mejor precio actual entre TODOS los supers del CanonicalProduct.
    Retorna el número de alertas disparadas.
    """
    from django.utils import timezone
    from django.db.models import Min
    from apps.alerts.models import Alert
    from apps.prices.models import PriceSnapshot

    triggered = 0
    active_alerts = (
        Alert.objects
        .filter(is_active=True, canonical_product__isnull=False)
        .select_related('canonical_product', 'user')
    )

    for alert in active_alerts:
        # Obtener el precio más bajo actual entre todos los productos del canonical
        # "actual" = el último snapshot de cada product
        products = alert.canonical_product.products.filter(is_active=True)
        best_price = None

        for product in products:
            latest = (
                PriceSnapshot.objects
                .filter(product=product)
                .order_by('-captured_at')
                .first()
            )
            if latest:
                if best_price is None or latest.price < best_price:
                    best_price = latest.price

        if best_price is not None and best_price <= alert.target_price:
            alert.triggered_at = timezone.now()
            alert.is_active = False
            alert.save(update_fields=['triggered_at', 'is_active'])
            triggered += 1

            who = alert.user.username if alert.user else alert.email
            logger.info(
                'Alerta disparada: who=%s canonical=%s mejor_precio=%s <= objetivo=%s',
                who,
                alert.canonical_product,
                best_price,
                alert.target_price,
            )

            # Enviar email de notificación
            try:
                from apps.alerts.email import send_alert_triggered
                send_alert_triggered(alert, best_price)
            except Exception as exc:
                logger.error('Error enviando email de alerta %s: %s', alert.pk, exc)

    return triggered


def register_schedules(start_hour: int = 2):
    """
    Registra los schedules de Django Q usando cron expressions.
    Cada supermercado se sincroniza en la misma hora base con 30 min de separación.

    Args:
        start_hour: Hora de inicio del primer sync (0-23, por defecto 2 AM)

    Ejemplos:
        register_schedules()          # 02:00, 02:30, 03:00, 03:30, 04:00
        register_schedules(6)         # 06:00, 06:30, 07:00, 07:30, 08:00
    """
    offset_minutes = 0
    for slug in SCRAPERS:
        total_minutes = start_hour * 60 + offset_minutes
        hour = (total_minutes // 60) % 24
        minute = total_minutes % 60
        cron = f'{minute} {hour} * * *'  # ej: "0 2 * * *" = todos los días a las 2:00

        Schedule.objects.update_or_create(
            name=f'sync_{slug}',
            defaults={
                'func': 'apps.scrapers.tasks.sync_supermarket_prices',
                'args': f'"{slug}"',
                'schedule_type': Schedule.CRON,
                'cron': cron,
                'repeats': -1,
            },
        )
        logger.info('Schedule %s: cron="%s"', slug, cron)
        offset_minutes += 30

    # Evaluación de alertas: cada hora en el minuto 45
    Schedule.objects.update_or_create(
        name='evaluate_alerts',
        defaults={
            'func': 'apps.scrapers.tasks.evaluate_alerts',
            'schedule_type': Schedule.CRON,
            'cron': '45 * * * *',  # cada hora, en el minuto :45
            'repeats': -1,
        },
    )

    logger.info('Schedules registrados: %d supermercados + evaluate_alerts', len(SCRAPERS))

