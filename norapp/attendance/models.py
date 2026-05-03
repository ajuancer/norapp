from django.db import models
from django.utils.translation import gettext_lazy as _


class Activity(models.Model):
    name = models.CharField(_("Name"), max_length=255)
    description = models.TextField(_("Description"), blank=True)

    class Meta:
        verbose_name = _("Activity")
        verbose_name_plural = _("Activities")

    def __str__(self):
        return self.name


class Session(models.Model):
    class State(models.TextChoices):
        PROGRAMMED = "PROGRAMMED", _("Programmed")
        COMPLETED = "COMPLETED", _("Completed")
        UNJUSTIFIED_ABSENCE = "UNJUSTIFIED_ABSENCE", _("Unjustified Absence")
        HOSPITALIZED_ABSENCE = "HOSPITALIZED_ABSENCE", _("Hospitalized Absence")
        STAFF_ABSENCE = "STAFF_ABSENCE", _("Staff Absence")
        HOLIDAY = "HOLIDAY", _("Holiday")

    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="sessions",
        verbose_name=_("Activity"),
    )

    service_user = models.ForeignKey(
        "members.ServiceUser",
        on_delete=models.CASCADE,
        related_name="sessions",
        verbose_name=_("Service User"),
    )

    datetime = models.DateTimeField(_("Date and Time"))
    notes = models.TextField(_("Notes"), blank=True)

    state = models.CharField(
        _("State"), max_length=50, choices=State.choices, default=State.PROGRAMMED
    )

    class Meta:
        verbose_name = _("Session")
        verbose_name_plural = _("Sessions")
        ordering = ["-datetime"]

    def __str__(self):
        return (
            f"{self.activity.name} | {self.service_user} "
            f"| {self.datetime.strftime('%Y-%m-%d %H:%M')}"
        )
