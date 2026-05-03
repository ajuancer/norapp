from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Activity
from .models import Session


class ActivityForm(forms.ModelForm):
    class Meta:
        model = Activity
        fields = ["name", "description"]
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": _("Optional description...")}
            ),
        }


class SessionForm(forms.ModelForm):
    class Meta:
        model = Session
        fields = ["activity", "service_user", "datetime", "state", "notes"]
        widgets = {
            "service_user": forms.Select(attrs={"class": "searchable-select"}),
            "datetime": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "notes": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": _("Optional notes regarding the session..."),
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.instance.pk and not self.initial.get("datetime"):
            # Use localtime() to prevent UTC confusion, and format for HTML5 input
            self.initial["datetime"] = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        # customize queryset for the foreign keys here if needed.
