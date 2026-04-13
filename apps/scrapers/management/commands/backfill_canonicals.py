"""
Backfill de CanonicalProduct para productos existentes sin canonical asignado.

Uso:
    python manage.py backfill_canonicals
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Product, CanonicalProduct


class Command(BaseCommand):
    help = 'Crea CanonicalProduct para productos existentes que no tienen uno asignado'

    def handle(self, *args, **options):
        products = list(
            Product.objects.filter(canonical__isnull=True)
            .select_related('supermarket')
            .only('id', 'name', 'brand', 'unit', 'ean', 'external_id', 'supermarket')
        )
        total = len(products)
        self.stdout.write(f'Productos sin canonical: {total}')
        if not total:
            self.stdout.write('Nada que hacer.')
            return

        # 1. Construir mapa ean → datos, evitando duplicados
        ean_to_data: dict[str, dict] = {}
        product_ean_map: list[tuple[int, str]] = []  # (product_id, ean)

        for p in products:
            ean = (p.ean or '').strip()
            if not ean:
                ean = f'_{p.supermarket.slug}_{p.external_id}'
            ean_to_data.setdefault(ean, {
                'name': p.name,
                'brand': p.brand or '',
                'variant': '',
                'size': p.unit or '',
                'unit': p.unit or '',
            })
            product_ean_map.append((p.id, ean))

        # 2. Canonicals ya existentes en BD
        existing_eans = set(
            CanonicalProduct.objects.filter(ean__in=ean_to_data.keys())
            .values_list('ean', flat=True)
        )

        # 3. Bulk-create solo los que no existen (deduplicado)
        new_eans = set(ean_to_data.keys()) - existing_eans
        if new_eans:
            self.stdout.write(f'Creando {len(new_eans)} CanonicalProducts...')
            # Deduplicamos la lista (por si acaso) y creamos en lotes
            seen = set()
            to_create = []
            for ean in new_eans:
                if ean not in seen:
                    seen.add(ean)
                    to_create.append(CanonicalProduct(ean=ean, **ean_to_data[ean]))

            chunk = 200
            for i in range(0, len(to_create), chunk):
                CanonicalProduct.objects.bulk_create(to_create[i:i + chunk])

        # 4. Construir mapa ean → canonical pk
        ean_to_pk = dict(
            CanonicalProduct.objects.filter(ean__in=ean_to_data.keys())
            .values_list('ean', 'id')
        )

        # 5. Bulk-update products
        self.stdout.write(f'Actualizando {total} productos...')
        to_update = []
        for product_id, ean in product_ean_map:
            canonical_pk = ean_to_pk.get(ean)
            if canonical_pk:
                p = Product(id=product_id)
                p.canonical_id = canonical_pk
                to_update.append(p)

        chunk = 500
        updated = 0
        for i in range(0, len(to_update), chunk):
            batch = to_update[i:i + chunk]
            Product.objects.bulk_update(batch, ['canonical_id'])
            updated += len(batch)

        self.stdout.write(self.style.SUCCESS(
            f'Backfill completado: {len(new_eans)} canonicos creados, {updated} productos actualizados.'
        ))

