"""
Management command para sincronizar precios de supermercados.

Uso:
    python manage.py sync_prices                   # todos los supers
    python manage.py sync_prices --super mercadona # solo uno (con barra de progreso)
    python manage.py sync_prices --super mercadona carrefour
"""
import importlib
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from django.core.management.base import BaseCommand

from apps.scrapers.tasks import sync_supermarket_prices, SCRAPERS

BAR_WIDTH = 28


def _make_bar(current: int, total: int) -> str:
    pct = current / total if total else 0
    filled = int(BAR_WIDTH * pct)
    bar = '=' * filled + ('>' if filled < BAR_WIDTH else '=') + ' ' * (BAR_WIDTH - filled)
    return f'[{bar}] {int(pct * 100):3d}%'


def _is_playwright(slug: str) -> bool:
    from apps.scrapers.base import PlaywrightBaseScraper
    path = SCRAPERS[slug]
    mod_path, cls_name = path.rsplit('.', 1)
    mod = importlib.import_module(mod_path)
    return issubclass(getattr(mod, cls_name), PlaywrightBaseScraper)


class _MultiProgress:
    """
    Dibuja una línea fija por supermercado en el terminal.
    Cada update mueve el cursor hacia arriba y sobreescribe las líneas.
    Solo activo si stdout es un TTY real.
    """

    def __init__(self, slugs: list[str], stream):
        self._slugs = slugs
        self._stream = stream
        self._tty = getattr(stream, 'isatty', lambda: False)()
        self._lock = threading.Lock()
        self._state: dict[str, dict] = {
            s: {'current': 0, 'total': 0, 'cat': 'Iniciando...', 'done': False, 'ok': True}
            for s in slugs
        }
        for s in slugs:
            self._stream.write(f'  {self._render(s)}\n')
        self._stream.flush()

    def _render(self, slug: str) -> str:
        st = self._state[slug]
        label = f'{slug:>10}'
        if st['done']:
            icon = '✓' if st['ok'] else '✗'
            return f'[{label}] {icon}  {st["cat"]}'
        bar = _make_bar(st['current'], st['total'])
        cur = f'{st["current"]:>4}/{st["total"] or "?":>4}'
        cat = st['cat'][:35].ljust(35)
        return f'[{label}] {bar}  {cur}  {cat}'

    def update(self, slug: str, current: int, total: int, cat: str, n_prods: int):
        with self._lock:
            self._state[slug].update(current=current, total=total, cat=f'{cat} ({n_prods})')
            self._redraw()

    def finish(self, slug: str, summary: dict | None, error: str | None = None):
        with self._lock:
            if error:
                self._state[slug].update(done=True, ok=False, cat=f'Error: {error[:60]}')
            else:
                p = summary or {}
                self._state[slug].update(
                    done=True, ok=True,
                    cat=(
                        f'productos={p.get("products", 0)}'
                        f'  snaps={p.get("snapshots", 0)}'
                        f'  omit={p.get("skipped", 0)}'
                        f'  err={p.get("errors", 0)}'
                    ),
                )
            self._redraw()

    def cancel(self, slug: str):
        with self._lock:
            self._state[slug].update(done=True, ok=False, cat='Cancelado')
            self._redraw()

    def _redraw(self):
        n = len(self._slugs)
        out = []
        if self._tty:
            out.append(f'\033[{n}A')
        for s in self._slugs:
            line = f'  {self._render(s)}'
            if self._tty:
                out.append(f'\r\033[2K{line}\n')
            else:
                out.append(f'{line}\n')
        self._stream.write(''.join(out))
        self._stream.flush()


class Command(BaseCommand):
    help = 'Sincroniza precios desde las APIs de supermercados'

    def add_arguments(self, parser):
        parser.add_argument(
            '--super', nargs='+', dest='supers',
            choices=list(SCRAPERS.keys()),
            help='Supermercados a sincronizar (por defecto: todos)',
        )

    def handle(self, *args, **options):
        slugs = options['supers'] or list(SCRAPERS.keys())

        if len(slugs) == 1:
            self._run_single(slugs[0])
        else:
            self._run_multi(slugs)

        self.stdout.write('\nSync completado.')

    # ------------------------------------------------------------------ #
    #  Un solo supermercado — barra de progreso simple en una línea
    # ------------------------------------------------------------------ #
    def _run_single(self, slug: str):
        self.stdout.write(f'\n==> Sincronizando {slug}...\n')
        self.stdout.flush()

        is_tty = getattr(self.stdout, 'isatty', lambda: False)()
        cancel = threading.Event()

        def on_progress(current, total, cat_name, n_prods):
            bar = _make_bar(current, total)
            line = f'\r  {bar}  {current:>4}/{total}  {cat_name[:35]:<35}  {n_prods} prods'
            if is_tty:
                self.stdout.write(line, ending='')
            else:
                self.stdout.write(line + '\n')
            self.stdout.flush()

        try:
            summary = sync_supermarket_prices(slug, progress_callback=on_progress, cancel_event=cancel)
            if is_tty:
                self.stdout.write('\n')
            self.stdout.write(self.style.SUCCESS(
                f'  OK  productos={summary.get("products", 0)}'
                f'  snapshots={summary.get("snapshots", 0)}'
                f'  omitidos={summary.get("skipped", 0)}'
                f'  errores={summary.get("errors", 0)}'
            ))
        except KeyboardInterrupt:
            cancel.set()
            if is_tty:
                self.stdout.write('\n')
            self.stdout.write(self.style.WARNING('  Cancelado (Ctrl+C).'))

    # ------------------------------------------------------------------ #
    #  Múltiples supermercados — progreso multi-línea
    #  httpx scrapers: paralelo  |  Playwright scrapers: secuencial al final
    # ------------------------------------------------------------------ #
    def _run_multi(self, slugs: list[str]):
        httpx_slugs = [s for s in slugs if not _is_playwright(s)]
        pw_slugs    = [s for s in slugs if     _is_playwright(s)]

        self.stdout.write(
            f'\n==> Sincronizando: {", ".join(slugs)}'
            + (f'\n    (paralelo: {", ".join(httpx_slugs)} | secuencial: {", ".join(pw_slugs)})'
               if httpx_slugs and pw_slugs else '')
            + '\n'
        )

        cancel = threading.Event()
        progress = _MultiProgress(slugs, self.stdout)
        results: dict[str, dict] = {}

        def cb(slug):
            return lambda c, t, n, p: progress.update(slug, c, t, n, p)

        try:
            # --- fase 1: httpx en paralelo ---
            if httpx_slugs:
                with ThreadPoolExecutor(max_workers=len(httpx_slugs)) as pool:
                    fmap = {
                        pool.submit(sync_supermarket_prices, s, cb(s), cancel): s
                        for s in httpx_slugs
                    }
                    for fut in as_completed(fmap):
                        slug = fmap[fut]
                        try:
                            results[slug] = fut.result()
                            progress.finish(slug, results[slug])
                        except Exception as exc:
                            results[slug] = {'error': str(exc)}
                            progress.finish(slug, None, error=str(exc))

            # --- fase 2: Playwright uno por uno ---
            for slug in pw_slugs:
                if cancel.is_set():
                    progress.cancel(slug)
                    continue
                try:
                    results[slug] = sync_supermarket_prices(slug, cb(slug), cancel)
                    progress.finish(slug, results[slug])
                except Exception as exc:
                    results[slug] = {'error': str(exc)}
                    progress.finish(slug, None, error=str(exc))

        except KeyboardInterrupt:
            cancel.set()
            self.stdout.write(self.style.WARNING(
                '\n  Ctrl+C recibido — esperando que los scrapers activos terminen la categoría actual...'
            ))
            self.stdout.flush()
            # Marcar como cancelado los slugs que no llegaron a completarse
            for slug in slugs:
                if slug not in results:
                    progress.cancel(slug)
