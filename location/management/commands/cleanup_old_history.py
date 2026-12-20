from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from location.models import LocationHistory


class Command(BaseCommand):
    help = 'Deletes LocationHistory rows older than LOCATION_HISTORY_RETENTION_DAYS. Run via cron/Celery beat.'

    def handle(self, *args, **options):
        cutoff = timezone.now() - timezone.timedelta(days=settings.LOCATION_HISTORY_RETENTION_DAYS)
        deleted, _ = LocationHistory.objects.filter(recorded_at__lt=cutoff).delete()
        self.stdout.write(self.style.SUCCESS(f'Deleted {deleted} location history rows older than {cutoff:%Y-%m-%d}.'))
