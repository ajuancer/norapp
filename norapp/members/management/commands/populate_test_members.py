import random
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker

from norapp.members.models import Address
from norapp.members.models import Company
from norapp.members.models import DisabilityData
from norapp.members.models import Individual
from norapp.members.models import ServiceUser
from norapp.members.models import Sponsor


class Command(BaseCommand):
    help = "Populates the database with initial example data using Faker"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        fake = Faker("es_ES")
        self.stdout.write("Starting data population with Faker...")

        self.stdout.write("Creating addresses...")
        cities = ["Gijón", "Oviedo", "Avilés", "Mieres"]
        addresses = []
        for _ in range(10):
            address, _ = Address.objects.get_or_create(
                street_address=fake.street_address(),
                city=random.choice(cities),
                postal_code=fake.postcode(),
                province="Asturias",
                defaults={
                    "additional_info": f"Piso {random.randint(1, 9)} "
                    f"{random.choice(['A', 'B', 'C', 'D'])}"
                },
            )
            addresses.append(address)

        self.stdout.write("Creating 25 Service Users with Disability Data...")
        service_users = []
        for _ in range(25):
            dd = DisabilityData.objects.create(
                percentage=Decimal(random.uniform(33.0, 85.0)).quantize(
                    Decimal("0.00")
                ),
                degree=random.choice(["I", "II", "III"]),
                center=f"Centro Integrado {random.choice(cities)}",
                diagnostic=fake.sentence(nb_words=8),
            )

            su, _ = ServiceUser.objects.get_or_create(
                dni=fake.unique.nif(),
                defaults={
                    "name": fake.first_name(),
                    "surname": f"{fake.last_name()} {fake.last_name()}",
                    "phone": fake.phone_number(),
                    "email": fake.unique.email(),
                    "birth_date": fake.date_of_birth(minimum_age=18, maximum_age=80),
                    "address": random.choice(addresses),
                    "disability_data": dd,
                },
            )
            service_users.append(su)

        self.stdout.write("Assigning 3 pairs of brothers...")
        service_users[0].brothers.add(service_users[1])
        service_users[2].brothers.add(service_users[3])
        service_users[4].brothers.add(service_users[5])

        self.stdout.write("Creating 8 Sponsors...")
        individual_sponsors = []
        for _ in range(4):
            indiv, _ = Individual.objects.get_or_create(
                dni=fake.unique.nif(),
                defaults={
                    "name": fake.first_name(),
                    "surname": f"{fake.last_name()} {fake.last_name()}",
                    "phone": fake.phone_number(),
                    "email": fake.unique.email(),
                    "address": random.choice(addresses),
                },
            )
            sponsor, _ = Sponsor.objects.get_or_create(
                individual=indiv, defaults={"observations": fake.sentence(nb_words=5)}
            )
            individual_sponsors.append(sponsor)

        company_sponsors = []
        for _ in range(4):
            comp, _ = Company.objects.get_or_create(
                cif=fake.unique.cif(),
                defaults={
                    "legal_name": fake.company(),
                    "email": fake.unique.company_email(),
                    "address": random.choice(addresses),
                },
            )
            sponsor, _ = Sponsor.objects.get_or_create(
                company=comp, defaults={"observations": fake.sentence(nb_words=5)}
            )
            company_sponsors.append(sponsor)

        self.stdout.write("Linking 2 individual sponsors to service users...")

        # Picking two random unlinked users
        su_a = service_users[10]
        su_b = service_users[11]

        # Link Individual Sponsor 1 to Service User A
        su_a.sponsors.add(individual_sponsors[0])
        # Link Individual Sponsor 2 to Service User B
        su_b.sponsors.add(individual_sponsors[1])

        self.stdout.write(
            self.style.SUCCESS(
                "Successfully populated the database using Faker!\n"
                f"Created: {len(addresses)} Addresses, 25 Service Users, "
                f"4 Individual Sponsors, 4 Company Sponsors."
            )
        )
