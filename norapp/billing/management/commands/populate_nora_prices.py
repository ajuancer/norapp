from decimal import Decimal

from django.core.management.base import BaseCommand

from norapp.attendance.models import Activity
from norapp.billing.models import ActivityPrice


class Command(BaseCommand):
    help = "Populates the database with initial prices for existing activities."

    def handle(self, *args, **options):
        # Define specific prices for known activities.
        # Any activity not in this dictionary will fallback to the default_price.
        price_mapping = {
            "Logopedia": Decimal("12.00"),
            "Psicología": Decimal("12.00"),
            "Fisioterapia": Decimal("12.00"),
            "Terapia ocupacional": Decimal("12.00"),
            "Aula TIC": Decimal("18.00"),
            "Psicomotricidad": Decimal("12.00"),
            "Atención integral a adultos": Decimal("30.00"),
            "Taller de cocina": Decimal("6.00"),
            "Taller de peluquería": Decimal("6.00"),
            "Taller de gimnasia": Decimal("11.00"),
            "Escuela de padres": Decimal("12.00"),
            "Hipoterapia en el centro A": Decimal("40.00"),
            "Hipoterapia en el centro B": Decimal("40.00"),
        }
        default_price = Decimal("15.00")

        # Fetch all existing activities from the database
        activities = Activity.objects.all()

        if not activities.exists():
            self.stdout.write(
                self.style.ERROR(
                    "No activities found. "
                    "Please run the activity creation command first."
                )
            )
            return

        for activity in activities:
            # Look up the price for this activity, or use the default
            target_price = price_mapping.get(activity.name, default_price)

            activity_price, created = ActivityPrice.objects.get_or_create(
                activity=activity, defaults={"price_per_session": target_price}
            )

            if created:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Successfully created price for "
                        f'"{activity.name}": {target_price}€'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f"Price already exists for "
                        f'"{activity.name}": {activity_price.price_per_session}€'
                    )
                )
