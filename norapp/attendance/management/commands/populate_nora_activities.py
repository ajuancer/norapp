from django.core.management.base import BaseCommand

from norapp.attendance.models import Activity


class Command(BaseCommand):
    help = "Populates the database with initial default activities."

    def handle(self, *args, **options):
        activities_data = [
            {"name": "Logopedia", "description": ""},
            {"name": "Psicología", "description": ""},
            {"name": "Fisioterapia", "description": ""},
            {"name": "Terapia ocupacional", "description": ""},
            {"name": "Aula TIC", "description": ""},
            {"name": "Psicomotricidad", "description": ""},
            {"name": "Atención integral a adultos", "description": ""},
            {"name": "Taller de cocina", "description": ""},
            {"name": "Taller de peluquería", "description": ""},
            {"name": "Taller de gimnasia", "description": ""},
            {"name": "Escuela de padres", "description": ""},
            {"name": "Hipoterapia en el centro A", "description": ""},
            {"name": "Hipoterapia en el centro B", "description": ""},
        ]

        for data in activities_data:
            # get_or_create looks for an Activity with the given name.
            # If it doesn't exist, it creates it using the defaults provided.
            activity, created = Activity.objects.get_or_create(
                name=data["name"], defaults={"description": data["description"]}
            )

            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully created: "{activity.name}"')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Already exists: "{activity.name}"')
                )
