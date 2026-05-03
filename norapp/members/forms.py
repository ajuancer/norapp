from django import forms

from .models import Address
from .models import Company
from .models import DisabilityData
from .models import Individual
from .models import ServiceUser
from .models import Sponsor


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = [
            "street_address",
            "city",
            "postal_code",
            "province",
            "additional_info",
        ]


class DisabilityDataForm(forms.ModelForm):
    class Meta:
        model = DisabilityData
        fields = [
            "percentage",
            "degree",
            "center",
            "diagnostic",
        ]


class ServiceUserForm(forms.ModelForm):
    class Meta:
        model = ServiceUser
        fields = [
            "dni",
            "name",
            "surname",
            "phone",
            "email",
            "email_notifications",
            "comment",
            "birth_date",
            "registration_date",
            "deactivation_date",
            "sponsors",
            "brothers",
        ]
        widgets = {
            "birth_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
            "registration_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
            "deactivation_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
            "sponsors": forms.SelectMultiple(attrs={"class": "searchable-select"}),
            "brothers": forms.SelectMultiple(attrs={"class": "searchable-select"}),
        }


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = [
            "cif",
            "legal_name",
            "email",
            "email_notifications",
            "comment",
            "registration_date",
            "deactivation_date",
        ]
        widgets = {
            "registration_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
            "deactivation_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
        }


class IndividualForm(forms.ModelForm):
    class Meta:
        model = Individual
        fields = [
            "dni",
            "name",
            "surname",
            "phone",
            "email",
            "email_notifications",
            "comment",
            "registration_date",
            "deactivation_date",
        ]
        widgets = {
            "registration_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
            "deactivation_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
        }


class SponsorBaseForm(forms.ModelForm):
    class Meta:
        model = Sponsor
        fields = [
            "observations",
        ]
