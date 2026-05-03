from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.urls import reverse

from norapp.billing.forms import ActivityPriceForm
from norapp.billing.models import ActivityPrice

from .forms import ActivityForm
from .forms import SessionForm
from .models import Activity
from .models import Session

# ==========================================
# ACTIVITY VIEWS
# ==========================================


def activity_list(request):
    """Main view: Handles initial page load and HTMX pagination for Activities."""
    qs = Activity.objects.all().order_by("name")
    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj}

    if request.headers.get("HX-Request"):
        if request.headers.get("HX-Target") == "content-block":
            return render(
                request,
                "attendance/partials/activity_list_content.html",
                context,
            )
        return render(request, "attendance/partials/activity_table_body.html", context)

    return render(request, "attendance/activity_list.html", context)


def activity_row(request, pk):
    """Returns a standard single row (used when collapsing an unfolded row)."""
    activity = get_object_or_404(Activity, pk=pk)
    return render(
        request, "attendance/partials/activity_row.html", {"activity": activity}
    )


def activity_unfold(request, pk):
    """Returns the detail fragment showing activity information."""
    activity = get_object_or_404(Activity, pk=pk)
    return render(
        request, "attendance/partials/activity_detail.html", {"activity": activity}
    )


def activity_add(request):
    """Handles the HTMX fragment form for creating an activity and its pricing."""
    if request.method == "POST":
        form = ActivityForm(request.POST)
        price_form = ActivityPriceForm(request.POST)

        if form.is_valid() and price_form.is_valid():
            with transaction.atomic():
                activity = form.save()
                activity_price = price_form.save(commit=False)
                activity_price.activity = activity
                activity_price.save()

            if request.headers.get("HX-Request"):
                response = activity_list(request)
                response["HX-Push-Url"] = reverse("attendance:activity-list")
                return response
            return redirect("attendance:activity-list")
    else:
        form = ActivityForm()
        price_form = ActivityPriceForm()

    context = {
        "form": form,
        "price_form": price_form,
    }

    return render(request, "attendance/activity_add.html", context)


def activity_edit(request, pk):
    """Handles the HTMX fragment form for editing an activity and its pricing."""
    activity = get_object_or_404(Activity, pk=pk)

    try:
        activity_price = activity.billing_price
    except ActivityPrice.DoesNotExist:
        activity_price = None

    if request.method == "POST":
        form = ActivityForm(request.POST, instance=activity)
        price_form = ActivityPriceForm(request.POST, instance=activity_price)

        if form.is_valid() and price_form.is_valid():
            with transaction.atomic():
                form.save()

                price = price_form.save(commit=False)
                price.activity = activity
                price.save()

            if request.headers.get("HX-Request"):
                response = activity_unfold(request, activity.pk)
                response["HX-Push-Url"] = reverse(
                    "attendance:activity-unfold",
                    args=[activity.pk],
                )
                return response
            return redirect("attendance:activity-unfold", pk=activity.pk)
    else:
        form = ActivityForm(instance=activity)
        price_form = ActivityPriceForm(instance=activity_price)

    return render(
        request,
        "attendance/activity_edit.html",
        {"activity": activity, "form": form, "price_form": price_form},
    )


def activity_delete(request, pk):
    """Deletes the activity and removes the row from the DOM."""
    if request.method == "DELETE":
        activity = get_object_or_404(Activity, pk=pk)
        activity.delete()
        if request.headers.get("HX-Request"):
            hx_target = (request.headers.get("HX-Target") or "").removeprefix("#")
            if hx_target == "content-block":
                response = activity_list(request)
                response["HX-Push-Url"] = reverse("attendance:activity-list")
                return response
        return HttpResponse("")

    return HttpResponseNotAllowed(["DELETE"])


def activity_sessions_fragment(request, pk):
    """Returns an HTMX fragment containing paginated sessions for an activity."""
    activity = get_object_or_404(Activity, pk=pk)

    sessions = activity.sessions.select_related("service_user").order_by("-datetime")

    paginator = Paginator(sessions, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "attendance/partials/activity_sessions_table.html",
        {"activity": activity, "page_obj": page_obj},
    )


# ==========================================
# SESSION VIEWS
# ==========================================


def session_list(request):
    """Main view: Handles initial page load and HTMX pagination for Sessions."""
    query = request.GET.get("q", "")
    qs = (
        Session.objects.select_related("activity", "service_user")
        .all()
        .order_by("-datetime")
    )
    if query:
        qs = qs.filter(
            Q(service_user__name__icontains=query)
            | Q(service_user__surname__icontains=query)
            | Q(service_user__dni__icontains=query)
            | Q(service_user__email__icontains=query)
        )
    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj}

    if request.headers.get("HX-Request"):
        if request.headers.get("HX-Target") == "content-block":
            return render(
                request,
                "attendance/partials/session_list_content.html",
                context,
            )
        return render(request, "attendance/partials/session_table_body.html", context)

    return render(request, "attendance/session_list.html", context)


def session_row(request, pk):
    """Returns a standard single row (used when collapsing an unfolded row)."""
    session = get_object_or_404(Session, pk=pk)
    return render(request, "attendance/partials/session_row.html", {"session": session})


def session_unfold(request, pk):
    """Returns the detail fragment showing session information."""
    session = get_object_or_404(Session, pk=pk)
    return render(
        request, "attendance/partials/session_detail.html", {"session": session}
    )


def session_add_without_activity(request):
    """Handles the HTMX fragment form for creating a session."""
    if request.method == "POST":
        form = SessionForm(request.POST)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                response = session_list(request)
                response["HX-Push-Url"] = reverse("attendance:session-list")
                return response
            return redirect("attendance:session-list")
    else:
        form = SessionForm()

    return render(request, "attendance/session_add.html", {"form": form})


def session_add(request):
    """Handles the HTMX fragment form for creating a session."""
    # Check if we are adding a session from a specific activity detail page
    activity_id = request.GET.get("activity")
    activity = get_object_or_404(Activity, pk=activity_id) if activity_id else None

    if request.method == "POST":
        form = SessionForm(request.POST)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                if activity:
                    # If we came from an activity, return to that activity's detail view
                    response = activity_unfold(request, activity.pk)
                    response["HX-Push-Url"] = reverse(
                        "attendance:activity-unfold", args=[activity.pk]
                    )
                    return response
                # Otherwise, return to the standard session list
                response = session_list(request)
                response["HX-Push-Url"] = reverse("attendance:session-list")
                return response

            return (
                redirect("attendance:activity-unfold", pk=activity.pk)
                if activity
                else redirect("attendance:session-list")
            )
    else:
        # Pre-fill the activity if it was passed in the URL
        initial_data = {"activity": activity} if activity else None
        form = SessionForm(initial=initial_data)

    # Build dynamic URLs for the template context to avoid messy template logic
    if activity:
        form_action = f"{reverse('attendance:session-add')}?activity={activity.pk}"
        cancel_url = reverse("attendance:activity-unfold", args=[activity.pk])
    else:
        form_action = reverse("attendance:session-add")
        cancel_url = reverse("attendance:session-list")

    return render(
        request,
        "attendance/session_add.html",
        {
            "form": form,
            "activity": activity,
            "form_action": form_action,
            "cancel_url": cancel_url,
        },
    )


def session_edit(request, pk):
    """Handles the HTMX fragment form for editing a session."""
    session = get_object_or_404(Session, pk=pk)

    # Check if we are editing from a specific activity detail page
    activity_id = request.GET.get("activity")
    activity = get_object_or_404(Activity, pk=activity_id) if activity_id else None

    if request.method == "POST":
        form = SessionForm(request.POST, instance=session)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                if activity:
                    # Return to the activity detail view
                    response = activity_unfold(request, activity.pk)
                    response["HX-Push-Url"] = reverse(
                        "attendance:activity-unfold", args=[activity.pk]
                    )
                    return response
                # Return to the standalone session view
                response = session_unfold(request, session.pk)
                response["HX-Push-Url"] = reverse(
                    "attendance:session-unfold", args=[session.pk]
                )
                return response

            return (
                redirect("attendance:activity-unfold", pk=activity.pk)
                if activity
                else redirect("attendance:session-unfold", pk=session.pk)
            )
    else:
        form = SessionForm(instance=session)

    # Build dynamic URLs for the template context
    if activity:
        form_action = (
            f"{reverse('attendance:session-edit', args=[session.pk])}"
            f"?activity={activity.pk}"
        )
        cancel_url = reverse("attendance:activity-unfold", args=[activity.pk])
    else:
        form_action = reverse("attendance:session-edit", args=[session.pk])
        cancel_url = reverse("attendance:session-unfold", args=[session.pk])

    return render(
        request,
        "attendance/session_edit.html",
        {
            "form": form,
            "session": session,
            "activity": activity,
            "form_action": form_action,
            "cancel_url": cancel_url,
        },
    )


def session_edit_without_activity(request, pk):
    """Handles the HTMX fragment form for editing a session."""
    session = get_object_or_404(Session, pk=pk)
    if request.method == "POST":
        form = SessionForm(request.POST, instance=session)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                response = session_unfold(request, session.pk)
                response["HX-Push-Url"] = reverse(
                    "attendance:session-unfold",
                    args=[session.pk],
                )
                return response
            return redirect("attendance:session-unfold", pk=session.pk)
    else:
        form = SessionForm(instance=session)

    return render(
        request,
        "attendance/session_edit.html",
        {"session": session, "form": form},
    )


def session_delete(request, pk):
    """Deletes the session and removes the row from the DOM."""
    if request.method == "DELETE":
        session = get_object_or_404(Session, pk=pk)
        session.delete()
        if request.headers.get("HX-Request"):
            hx_target = (request.headers.get("HX-Target") or "").removeprefix("#")
            if hx_target == "content-block":
                response = session_list(request)
                response["HX-Push-Url"] = reverse("attendance:session-list")
                return response
        return HttpResponse("")

    return HttpResponseNotAllowed(["DELETE"])
