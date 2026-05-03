import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from norapp.attendance.models import Activity
from norapp.attendance.models import Session
from norapp.members.models import ServiceUser


class Command(BaseCommand):
    help = "Populates the database with random mock sessions."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=50,
            help="Number of mock sessions to create (default is 50)",
        )

    def handle(self, *args, **options):
        count = options["count"]

        activities = list(Activity.objects.all())
        service_users = list(ServiceUser.objects.all())

        # Safety checks to ensure we have the necessary foreign key data
        if not activities:
            self.stdout.write(
                self.style.ERROR(
                    "No Activities found. Please run 'populate_activities' first."
                )
            )
            return

        if not service_users:
            self.stdout.write(
                self.style.ERROR(
                    "No Service Users found. "
                    "Please create some in the members app first."
                )
            )
            return

        # Extract all available states from the enum
        states = [state[0] for state in Session.State.choices] + [
            Session.State.COMPLETED.value
        ] * 5

        # A small list of random notes to make the data look realistic
        notes_samples = [
            "",  # Often left blank
            "",
            "User was highly engaged today.",
            "Arrived a bit late due to transport issues.",
            "Requested a short break during the activity.",
            "Seemed tired, but completed the session.",
            "Excellent progress noted.",
        ]

        sessions_to_create = []
        now = timezone.now()

        self.stdout.write(f"Generating {count} mock sessions...")

        for _ in range(count):
            # Generate a random date between 30 days ago and 30 days in the future
            days_offset = random.randint(-30, 30)
            # Pick a random hour during the workday (9 AM to 5 PM)
            hour = random.randint(9, 17)
            # Pick a clean minute interval
            minute = random.choice([0, 15, 30, 45])

            session_datetime = now + timedelta(days=days_offset)
            session_datetime = session_datetime.replace(
                hour=hour, minute=minute, second=0, microsecond=0
            )

            sessions_to_create.append(
                Session(
                    activity=random.choice(activities),
                    service_user=random.choice(service_users),
                    datetime=session_datetime,
                    state=random.choice(states),
                    notes=random.choice(notes_samples),
                )
            )

        # Bulk create is much faster and safer than saving inside the loop
        Session.objects.bulk_create(sessions_to_create)

        self.stdout.write(
            self.style.SUCCESS(f"Successfully generated {count} random sessions!")
        )
