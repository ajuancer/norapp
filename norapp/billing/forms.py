from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import ActivityPrice
from .models import BankAccount
from .models import Receipt
from .models import ReceiptSequence

# ==========================================
# SEQUENCE CONFIGURATION FORMS
# ==========================================


class ReceiptSequenceForm(forms.ModelForm):
    class Meta:
        model = ReceiptSequence
        fields = ["current_seed"]
        widgets = {
            "current_seed": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                    "placeholder": _("Enter next receipt sequence number"),
                }
            )
        }
        help_texts = {
            "current_seed": _(
                "Warning: Modifying this will change the "
                "starting number for the next generated receipt."
                "Ensure it is higher than the currently issued receipts"
                "to avoid accounting errors."
            )
        }

    def clean_current_seed(self):
        seed = self.cleaned_data.get("current_seed")
        if seed is not None and seed < 0:
            raise forms.ValidationError(
                _("The receipt sequence seed must be 0 or greater.")
            )
        return seed


# ==========================================
# PAYMENT CONFIGURATION FORMS
# ==========================================


class BankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = [
            "service_user",
            "sponsor",
            "country_code",
            "bank_entity",
            "branch_code",
            "control_digit_1",
            "control_digit_2",
            "account_number",
            "observations",
            "cadence",
        ]

    def clean(self):
        cleaned_data = super().clean()
        service_user = cleaned_data.get("service_user")
        sponsor = cleaned_data.get("sponsor")
        cadence = cleaned_data.get("cadence")

        if service_user and sponsor:
            raise ValidationError(
                _(
                    "A bank account cannot be linked to"
                    " both a Service User and a Sponsor."
                )
            )

        if not service_user and not sponsor:
            raise ValidationError(
                _(
                    "A bank account must be linked to either"
                    " a Service User or a Sponsor."
                )
            )

        if sponsor and not cadence:
            self.add_error(
                "cadence", _("Cadence is required for Sponsor bank accounts.")
            )

        return cleaned_data


class ServiceUserBankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = [
            "country_code",
            "control_digit_1",
            "bank_entity",
            "branch_code",
            "control_digit_2",
            "account_number",
            "observations",
        ]


class SponsorBankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = [
            "country_code",
            "control_digit_1",
            "bank_entity",
            "branch_code",
            "control_digit_2",
            "account_number",
            "observations",
            "cadence",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cadence"].required = True


# ==========================================
# PRICING CONFIGURATION FORMS
# ==========================================


class ActivityPriceForm(forms.ModelForm):
    class Meta:
        model = ActivityPrice
        fields = ["price_per_session"]


# ==========================================
# RECEIPT INFRASTRUCTURE FORMS
# ==========================================


class ReceiptForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ["service_user", "date_range_start", "date_range_end"]
        widgets = {
            "service_user": forms.Select(
                attrs={"class": "form-select searchable-select"}
            ),
            "date_range_start": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "date_range_end": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
        }
