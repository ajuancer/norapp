from django.utils import timezone
from django.views.generic import TemplateView

from norapp.attendance.models import Activity
from norapp.attendance.models import Session
from norapp.billing.models import Receipt
from norapp.members.models import ServiceUser
from norapp.members.models import Sponsor


class DashboardView(TemplateView):
    template_name = "dashboard/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.now().date()
        current_month = today.month
        current_year = today.year

        context["total_service_users"] = ServiceUser.objects.filter(
            deactivation_date__isnull=True
        ).count()
        context["total_sponsors"] = Sponsor.objects.count()

        context["completed_sessions"] = Session.objects.filter(
            state=Session.State.COMPLETED,
            datetime__year=current_year,
            datetime__month=current_month,
        ).count()
        context["total_activities"] = Activity.objects.count()

        context["this_month_receipts"] = Receipt.objects.filter(
            generation_date__year=current_year, generation_date__month=current_month
        ).count()

        context["recent_sessions"] = Session.objects.select_related(
            "activity", "service_user"
        ).order_by("-datetime")[:5]

        context["latest_receipts"] = Receipt.objects.select_related(
            "service_user"
        ).order_by("-generation_date")[:5]

        return context
