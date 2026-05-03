from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import CheckConstraint
from django.db.models import Q
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Address(models.Model):
    street_address = models.CharField(max_length=250, verbose_name=_("Street Address"))
    city = models.CharField(max_length=100, verbose_name=_("City"))
    postal_code = models.CharField(max_length=20, verbose_name=_("Postal Code"))
    province = models.CharField(max_length=100, verbose_name=_("Province"))
    additional_info = models.CharField(
        max_length=250,
        blank=True,
        verbose_name=_("Floor, Door, etc."),
    )

    class Meta:
        verbose_name = _("Address")
        verbose_name_plural = _("Addresses")
        unique_together = [["street_address", "city", "postal_code", "province"]]

    def __str__(self):
        return (
            f"{self.street_address}, {self.postal_code} {self.city} ({self.province})"
        )


class PersonBase(models.Model):
    dni = models.CharField(max_length=20, unique=True, verbose_name=_("DNI"))
    name = models.CharField(max_length=100, verbose_name=_("Name"))
    surname = models.CharField(max_length=150, verbose_name=_("Surname"))
    phone = models.CharField(
        max_length=20,
        verbose_name=_("Phone"),
        blank=True,
        default="",
    )
    email = models.EmailField(verbose_name=_("Email"), blank=True, default="")
    email_notifications = models.BooleanField(
        default=False,
        verbose_name=_("Email Notifications"),
    )
    comment = models.TextField(verbose_name=_("Comments"), blank=True, default="")

    registration_date = models.DateField(
        default=timezone.now,
        verbose_name=_("Registration Date"),
    )
    deactivation_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Deactivation Date"),
    )

    address = models.ForeignKey(
        Address,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_residents",
    )

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self.name} {self.surname} ({self.dni})"


class DisabilityData(models.Model):
    class Degree(models.TextChoices):
        GRADE_I = "I", _("Grade I")
        GRADE_II = "II", _("Grade II")
        GRADE_III = "III", _("Grade III")

    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00")),
            MaxValueValidator(Decimal("100.00")),
        ],
        help_text=_("Percentage from 0.00 to 100.00"),
    )
    degree = models.CharField(
        max_length=3,
        choices=Degree.choices,
        verbose_name=_("Degree"),
    )
    center = models.CharField(max_length=200, verbose_name=_("Study center"))
    diagnostic = models.TextField(verbose_name=_("Diagnostic"))

    def __str__(self):
        return _("Diagnostic: %(diagnostic)s (%(percentage)s%%)") % {
            "diagnostic": self.diagnostic[:30],
            "percentage": self.percentage,
        }


class ServiceUser(PersonBase):
    MAX_SPONSORS = 2

    birth_date = models.DateField(verbose_name=_("Date of Birth"))
    disability_data = models.OneToOneField(
        DisabilityData,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="service_user",
    )
    sponsors = models.ManyToManyField(
        "Sponsor",
        blank=True,
        related_name="sponsored_users",
        verbose_name=_("Sponsors"),
    )
    brothers = models.ManyToManyField(
        "self",
        blank=True,
        symmetrical=True,
        verbose_name=_("Brothers"),
    )

    class Meta:
        verbose_name = _("Service User")
        verbose_name_plural = _("Service Users")


class Company(models.Model):
    cif = models.CharField(
        max_length=20, unique=True, verbose_name=_("CIF / VAT Number")
    )
    legal_name = models.CharField(max_length=150, verbose_name=_("Legal Name"))
    email = models.EmailField(verbose_name=_("Email"), blank=True, default="")
    email_notifications = models.BooleanField(
        default=False,
        verbose_name=_("Email Notifications"),
    )
    comment = models.TextField(verbose_name=_("Comments"), blank=True, default="")

    registration_date = models.DateField(
        default=timezone.now,
        verbose_name=_("Registration date"),
    )
    deactivation_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Deactivation date"),
    )

    address = models.ForeignKey(
        Address,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="companies",
    )

    class Meta:
        verbose_name = _("Company")
        verbose_name_plural = _("Companies")

    def __str__(self):
        return self.legal_name


class Individual(PersonBase):
    class Meta:
        verbose_name = _("Individual")
        verbose_name_plural = _("Individuals")


class Sponsor(models.Model):
    sponsor_number = models.AutoField(
        primary_key=True, verbose_name=_("Sponsor Number")
    )
    observations = models.TextField(blank=True, verbose_name=_("Observations"))

    individual = models.OneToOneField(
        Individual,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="sponsor_profile",
    )
    company = models.OneToOneField(
        Company,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="sponsor_profile",
    )

    class Meta:
        verbose_name = _("Sponsor")
        verbose_name_plural = _("Sponsors")
        constraints = [
            CheckConstraint(
                condition=(
                    (Q(individual__isnull=False) & Q(company__isnull=True))
                    | (Q(individual__isnull=True) & Q(company__isnull=False))
                ),
                name="sponsor_must_be_either_individual_or_company",
            ),
        ]

    def __str__(self):
        return _("Sponsor #%(number)s: %(name)s") % {
            "number": self.sponsor_number,
            "name": self.name,
        }

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def clean(self):
        if self.individual and self.company:
            msg = _("A sponsor cannot be both an individual and a company.")
            raise ValidationError(msg)

        if not self.individual and not self.company:
            msg = _("A sponsor must be linked to either an individual or a company.")
            raise ValidationError(msg)

    @property
    def name(self):
        if self.company:
            return self.company.legal_name
        return f"{self.individual.name} {self.individual.surname}"


@receiver(m2m_changed, sender=ServiceUser.sponsors.through)
def limit_sponsors(sender, instance, action, **kwargs):
    if action == "pre_add":
        current_count = instance.sponsors.count()
        adding_count = len(kwargs.get("pk_set", []))
        if current_count + adding_count > ServiceUser.MAX_SPONSORS:
            msg = _(
                "A Service User can only be related to a maximum of %(max)s sponsors."
            ) % {"max": ServiceUser.MAX_SPONSORS}
            raise ValidationError(msg)
