"""
Management command para gestionar los schedules de sincronización.

Uso:
    python manage.py schedules               # lista schedules actuales
    python manage.py schedules --register    # registra/actualiza schedules (hora defecto: 2 AM)
    python manage.py schedules --register --hour 6   # primer sync a las 06:00
    python manage.py schedules --delete      # elimina todos los schedules
"""
from django.core.management.base import BaseCommand
from django_q.models import Schedule


class Command(BaseCommand):
    help = 'Lista, registra o elimina los schedules de sincronización de Django Q'

    def add_arguments(self, parser):
        parser.add_argument('--register', action='store_true', help='Registra/actualiza los schedules')
        parser.add_argument('--delete', action='store_true', help='Elimina todos los schedules')
        parser.add_argument('--hour', type=int, default=2, help='Hora de inicio del primer sync (0-23)')

    def handle(self, *args, **options):
        if options['delete']:
            count, _ = Schedule.objects.filter(
                name__in=[f'sync_{s}' for s in ['mercadona', 'lidl', 'dia', 'carrefour', 'alcampo']]
                + ['evaluate_alerts']
            ).delete()
            self.stdout.write(self.style.WARNING(f'Eliminados {count} schedules.'))
            return

        if options['register']:
            from apps.scrapers.tasks import register_schedules
            hour = options['hour']
            register_schedules(start_hour=hour)
            self.stdout.write(self.style.SUCCESS(
                f'Schedules registrados. Primer sync a las {hour:02d}:00 (cada 30 min entre supers).'
            ))
            self.stdout.write('  → Asegúrate de que qcluster está corriendo: python manage.py qcluster\n')

        # Listar schedules actuales
        schedules = Schedule.objects.all().order_by('name')
        if not schedules:
            self.stdout.write('No hay schedules registrados.')
            self.stdout.write('  Ejecuta: python manage.py schedules --register')
            return

        self.stdout.write(f'\n{"Nombre":<25} {"Cron":<15} {"Proxima ejecucion":<22} {"Estado"}')
        self.stdout.write('-' * 75)
        for s in schedules:
            next_run = s.next_run.strftime('%d/%m/%Y %H:%M') if s.next_run else '-'
            status = 'Activo' if s.repeats != 0 else 'Detenido'
            cron_str = s.cron if s.cron else s.schedule_type
            self.stdout.write(f'{s.name:<25} {cron_str:<15} {next_run:<22} {status}')
        self.stdout.write('')
