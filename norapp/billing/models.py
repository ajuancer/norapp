from django.core.exceptions import ValidationError
from django.db import models
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

# ==========================================
# PAYMEANT CONFIGURATION
# ==========================================


class BankAccount(models.Model):
    """
    Unified Bank Account model.
    Links to EITHER a ServiceUser OR a Sponsor.
    """

    class Cadence(models.TextChoices):
        YEARLY = "YEARLY", _("Yearly")
        TRIMESTRAL = "TRIMESTRAL", _("Trimestral (Quarterly)")
        SEMESTRAL = "SEMESTRAL", _("Semestral (Biannual)")

    service_user = models.OneToOneField(
        "members.ServiceUser",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="bank_account",
        verbose_name=_("Service User"),
    )
    sponsor = models.OneToOneField(
        "members.Sponsor",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="bank_account",
        verbose_name=_("Sponsor"),
    )

    country_code = models.CharField(_("Country code"), max_length=2)
    control_digit_1 = models.CharField(_("Control Digit 1"), max_length=2)
    bank_entity = models.CharField(_("Bank Entity"), max_length=4)
    branch_code = models.CharField(_("Branch Code"), max_length=4)
    control_digit_2 = models.CharField(_("Control Digit 2"), max_length=2)
    account_number = models.CharField(_("Account Number"), max_length=10)

    observations = models.TextField(_("Observations"), blank=True)

    cadence = models.CharField(
        _("Cadence"),
        max_length=20,
        choices=Cadence.choices,
        blank=True,
        help_text=_("Required if linked to a Sponsor."),
        default="",
    )

    def __str__(self):
        owner = self.service_user or self.sponsor
        return f"{owner} - {self.account_number}"

    def clean(self):
        super().clean()

        if self.service_user and self.sponsor:
            raise ValidationError(
                _(
                    "A bank account cannot be linked to "
                    "both a Service User and a Sponsor."
                )
            )
        if not self.service_user and not self.sponsor:
            raise ValidationError(
                _(
                    "A bank account must be linked "
                    "to either a Service User or a Sponsor."
                )
            )
        if self.sponsor and not self.cadence:
            raise ValidationError(_("Cadence is required for Sponsor bank accounts."))


# ==========================================
# PRICING CONFIGURATION
# ==========================================


class ActivityPrice(models.Model):
    """
    Financial configuration for an operational activity.
    """

    activity = models.OneToOneField(
        "attendance.Activity",
        on_delete=models.CASCADE,
        related_name="billing_price",
        verbose_name=_("Activity"),
    )
    price_per_session = models.DecimalField(
        _("Price Per Session"), max_digits=10, decimal_places=2, default=0.00
    )

    class Meta:
        verbose_name = _("Activity Price")
        verbose_name_plural = _("Activity Prices")

    def __str__(self):
        return f"{self.activity.name} - {self.price_per_session}€"


# ==========================================
# RECEIPT INFRASTRUCTURE
# ==========================================


class ReceiptSequence(models.Model):
    """
    Singleton model to store and edit the current seed for receipt generation.
    """

    current_seed = models.PositiveIntegerField(_("Current Seed"), default=1)

    class Meta:
        verbose_name = _("Receipt Sequence Configuration")
        verbose_name_plural = _("Receipt Sequence Configurations")

    def __str__(self):
        return f"{self.current_seed}"

    @classmethod
    def get_next_number(cls, year):
        """Safely increments and returns the next reference number string."""
        with transaction.atomic():
            # select_for_update prevents race conditions
            # if multiple receipts generate at the exact same millisecond
            sequence, _ = cls.objects.select_for_update().get_or_create(pk=1)
            next_num = sequence.current_seed
            sequence.current_seed += 1
            sequence.save()
            return f"{next_num}/{year}"


class Receipt(models.Model):
    service_user = models.ForeignKey(
        "members.ServiceUser",
        on_delete=models.PROTECT,  # prevents deleting if financial records
        related_name="receipts",
        verbose_name=_("Service User"),
    )

    date_range_start = models.DateField(_("Date Range Start"))
    date_range_end = models.DateField(_("Date Range End"))
    generation_date = models.DateTimeField(_("Generation Date"), default=timezone.now)

    reference_number = models.CharField(
        _("Receipt Reference Number"), max_length=50, unique=True, editable=False
    )

    # stored for historical accuracy
    total = models.DecimalField(
        _("Total"), max_digits=6, decimal_places=2, default=0.00
    )

    class Meta:
        verbose_name = _("Receipt")
        verbose_name_plural = _("Receipts")
        ordering = ["-generation_date"]

    def __str__(self):
        return f"Receipt {self.reference_number} | {self.service_user}"

    def save(self, *args, **kwargs):
        # Auto-generate reference number on first creation
        if not self.pk and not self.reference_number:
            year = timezone.now().year
            self.reference_number = ReceiptSequence.get_next_number(year)
        super().save(*args, **kwargs)

    def calculate_total(self):
        """Calculates the total based on line items minus discounts."""
        items_sum = sum(item.total for item in self.line_items.all())
        discounts_sum = sum(discount.value for discount in self.discounts.all())

        # Ensures the receipt total cannot drop below 0
        self.total = max(items_sum - discounts_sum, 0)
        self.save()


class ReceiptRow(models.Model):
    """
    Represents a single line item on a receipt.
    Calculates the cost of a specific activity for the given billing period.
    """

    receipt = models.ForeignKey(
        Receipt,
        on_delete=models.CASCADE,
        related_name="line_items",
        verbose_name=_("Receipt"),
    )
    activity = models.ForeignKey(
        "attendance.Activity",
        on_delete=models.SET_NULL,
        null=True,
        related_name="receipt_line_items",
        verbose_name=_("Activity"),
    )
    number_of_sessions = models.PositiveIntegerField(_("Number of Sessions"))
    price_per_session = models.DecimalField(
        _("Price Per Session"), max_digits=6, decimal_places=2
    )

    # Derivative attribute for the line item
    total = models.DecimalField(_("Line Item Total"), max_digits=6, decimal_places=2)

    class Meta:
        verbose_name = _("Receipt Line Item")
        verbose_name_plural = _("Receipt Line Items")

    def __str__(self):
        activity_name = self.activity.name if self.activity else "Deleted Activity"
        return (
            f"{self.number_of_sessions}x {activity_name} "
            f"for {self.receipt.reference_number}"
        )

    def save(self, *args, **kwargs):
        # Calculate the total for this specific line item before saving
        self.total = self.number_of_sessions * self.price_per_session
        super().save(*args, **kwargs)


class Discount(models.Model):
    receipt = models.ForeignKey(
        Receipt,
        on_delete=models.CASCADE,
        related_name="discounts",
        verbose_name=_("Receipt"),
    )
    name = models.CharField(_("Discount Name"), max_length=255)
    value = models.DecimalField(_("Discount Value"), max_digits=6, decimal_places=2)

    class Meta:
        verbose_name = _("Discount")
        verbose_name_plural = _("Discounts")

    def __str__(self):
        return f"{self.name} (-{self.value}€)"
