from django.core.management.base import BaseCommand

from norapp.attendance.models import Activity


class Command(BaseCommand):
    help = "Deletes existing activities"

    def handle(self, *args, **options):
        count, _ = Activity.objects.all().delete()
        self.stdout.write(self.style.NOTICE(f"Deleted {count} existing activities."))
