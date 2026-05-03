from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.urls import reverse

from norapp.billing.forms import ServiceUserBankAccountForm
from norapp.billing.forms import SponsorBankAccountForm
from norapp.billing.models import BankAccount

from .forms import AddressForm
from .forms import CompanyForm
from .forms import DisabilityDataForm
from .forms import IndividualForm
from .forms import ServiceUserForm
from .forms import SponsorBaseForm
from .models import Company
from .models import Individual
from .models import ServiceUser
from .models import Sponsor


def serviceuser_list(request):
    """Main view: Handles initial page load and HTMX pagination."""
    query = request.GET.get("q", "")

    qs = (
        ServiceUser.objects.select_related("disability_data", "address")
        .all()
        .order_by("-registration_date")
    )

    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(surname__icontains=query)
            | Q(dni__icontains=query)
            | Q(email__icontains=query)
        )

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj}

    if request.headers.get("HX-Request"):
        if request.headers.get("HX-Target") == "content-block":
            return render(
                request,
                "members/partials/serviceuser_list_content.html",
                context,
            )
        return render(request, "members/partials/serviceuser_table_body.html", context)

    return render(request, "members/serviceuser_list.html", context)


def serviceuser_row(request, pk):
    """Returns a standard single row (used when collapsing an unfolded row)."""
    user = get_object_or_404(ServiceUser, pk=pk)
    return render(request, "members/partials/serviceuser_row.html", {"user": user})


def serviceuser_unfold(request, pk):
    """Returns the detail fragment showing service user information."""
    user = get_object_or_404(ServiceUser, pk=pk)
    return render(request, "members/partials/serviceuser_detail.html", {"user": user})


def serviceuser_add(request):
    """Handles the HTMX fragment form for creating a service user."""
    if request.method == "POST":
        unsaved_user = ServiceUser()
        unsaved_bank = BankAccount(service_user=unsaved_user)

        form = ServiceUserForm(request.POST, instance=unsaved_user)
        address_form = AddressForm(request.POST, prefix="address")
        disability_form = DisabilityDataForm(request.POST, prefix="disability")
        bank_form = ServiceUserBankAccountForm(
            request.POST, prefix="bank", instance=unsaved_bank
        )

        validations = [
            form.is_valid(),
            address_form.is_valid(),
            disability_form.is_valid(),
        ]

        has_bank_data = any(
            value.strip()
            for key, value in request.POST.items()
            if key.startswith(f"{bank_form.prefix}-")
        )

        if has_bank_data:
            validations.append(bank_form.is_valid())

        if all(validations):
            with transaction.atomic():
                address = address_form.save()
                disability_data = disability_form.save()

                service_user = form.save(commit=False)
                service_user.address = address
                service_user.disability_data = disability_data
                service_user.save()
                form.save_m2m()

                # Only save the bank form if data was provided
                if has_bank_data:
                    bank_form.save()

            if request.headers.get("HX-Request"):
                response = serviceuser_list(request)
                response["HX-Push-Url"] = reverse("members:serviceuser-list")
                return response
            return redirect("members:serviceuser-list")
    else:
        form = ServiceUserForm()
        address_form = AddressForm(prefix="address")
        disability_form = DisabilityDataForm(prefix="disability")
        bank_form = ServiceUserBankAccountForm(prefix="bank")

    return render(
        request,
        "members/serviceuser_add.html",
        {
            "form": form,
            "address_form": address_form,
            "disability_form": disability_form,
            "bank_form": bank_form,
        },
    )


def serviceuser_edit(request, pk):
    """Handles the HTMX fragment form for editing a service user."""
    user = get_object_or_404(ServiceUser, pk=pk)

    try:
        bank_account = user.bank_account
    except BankAccount.DoesNotExist:
        bank_account = BankAccount(service_user=user)

    if request.method == "POST":
        form = ServiceUserForm(request.POST, instance=user)
        address_form = AddressForm(
            request.POST, prefix="address", instance=user.address
        )
        disability_form = DisabilityDataForm(
            request.POST, prefix="disability", instance=user.disability_data
        )
        bank_form = ServiceUserBankAccountForm(
            request.POST, prefix="bank", instance=bank_account
        )

        # Process it if they made changes OR
        # if the user already has an existing bank account in the DB.
        should_process_bank = bank_form.has_changed() or bank_account.pk is not None

        validations = [
            form.is_valid(),
            address_form.is_valid(),
            disability_form.is_valid(),
        ]

        if should_process_bank:
            validations.append(bank_form.is_valid())

        if all(validations):
            with transaction.atomic():
                address = address_form.save()
                disability_data = disability_form.save()

                service_user = form.save(commit=False)
                service_user.address = address
                service_user.disability_data = disability_data
                service_user.save()
                form.save_m2m()

                if should_process_bank:
                    bank_form.save()

            if request.headers.get("HX-Request"):
                response = serviceuser_unfold(request, user.pk)
                response["HX-Push-Url"] = reverse(
                    "members:serviceuser-unfold", args=[user.pk]
                )
                return response
            return redirect("members:serviceuser-unfold", pk=user.pk)
    else:
        form = ServiceUserForm(instance=user)
        address_form = AddressForm(prefix="address", instance=user.address)
        disability_form = DisabilityDataForm(
            prefix="disability", instance=user.disability_data
        )
        bank_form = ServiceUserBankAccountForm(prefix="bank", instance=bank_account)

    return render(
        request,
        "members/serviceuser_edit.html",
        {
            "user": user,
            "form": form,
            "address_form": address_form,
            "disability_form": disability_form,
            "bank_form": bank_form,
        },
    )


def serviceuser_delete(request, pk):
    """Deletes the user and removes the row from the DOM."""
    if request.method == "DELETE":
        user = get_object_or_404(ServiceUser, pk=pk)
        user.delete()
        if request.headers.get("HX-Request"):
            hx_target = (request.headers.get("HX-Target") or "").removeprefix("#")
            if hx_target == "content-block":
                response = serviceuser_list(request)
                response["HX-Push-Url"] = reverse("members:serviceuser-list")
                return response
        return HttpResponse("")

    return HttpResponseNotAllowed(["DELETE"])


# ==========================================
# SPONSOR VIEWS
# ==========================================


def sponsor_list(request):
    """Main view: Handles initial page load and HTMX pagination for Sponsors."""
    query = request.GET.get("q", "")

    qs = (
        Sponsor.objects.select_related("individual", "company")
        .all()
        .order_by("-sponsor_number")
    )

    if query:
        qs = qs.filter(
            Q(individual__name__icontains=query)
            | Q(individual__surname__icontains=query)
            | Q(company__legal_name__icontains=query)
        ).distinct()

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj}

    if request.headers.get("HX-Request"):
        if request.headers.get("HX-Target") == "content-block":
            return render(
                request,
                "members/partials/sponsor_list_content.html",
                context,
            )
        return render(request, "members/partials/sponsor_table_body.html", context)

    return render(request, "members/sponsor_list.html", context)


def sponsor_row(request, pk):
    """Returns a standard single row (used when collapsing an unfolded row)."""
    sponsor = get_object_or_404(Sponsor, pk=pk)
    return render(request, "members/partials/sponsor_row.html", {"sponsor": sponsor})


def sponsor_unfold(request, pk):
    """Returns the detail fragment showing sponsor information."""
    sponsor = get_object_or_404(Sponsor, pk=pk)
    return render(request, "members/partials/sponsor_detail.html", {"sponsor": sponsor})


def sponsor_add(request):
    """Handles creating a new Sponsor, their profile, Address, and Bank Account."""
    if request.method == "POST":
        sponsor_type = request.POST.get("sponsor_type")

        # bypass model validation errors
        unsaved_sponsor = Sponsor()
        unsaved_bank = BankAccount(sponsor=unsaved_sponsor)

        sponsor_form = SponsorBaseForm(request.POST, instance=unsaved_sponsor)
        address_form = AddressForm(request.POST, prefix="addr")
        bank_form = SponsorBankAccountForm(
            request.POST, prefix="bank", instance=unsaved_bank
        )

        if sponsor_type == "individual":
            individual_form = IndividualForm(request.POST, prefix="ind")
            company_form = CompanyForm(prefix="com")

            sponsor_form.instance.individual = Individual()

            if all(
                [
                    individual_form.is_valid(),
                    address_form.is_valid(),
                    sponsor_form.is_valid(),
                    bank_form.is_valid(),
                ]
            ):
                with transaction.atomic():
                    address = address_form.save()
                    individual = individual_form.save(commit=False)
                    individual.address = address
                    individual.save()

                    sponsor = sponsor_form.save(commit=False)
                    sponsor.individual = individual
                    sponsor.save()

                    bank_form.save()

                if request.headers.get("HX-Request"):
                    response = sponsor_list(request)
                    response["HX-Push-Url"] = reverse("members:sponsor-list")
                    return response
                return redirect("members:sponsor-list")

        else:  # company
            company_form = CompanyForm(request.POST, prefix="com")
            individual_form = IndividualForm(prefix="ind")

            sponsor_form.instance.company = Company()

            if all(
                [
                    company_form.is_valid(),
                    address_form.is_valid(),
                    sponsor_form.is_valid(),
                    bank_form.is_valid(),
                ]
            ):
                with transaction.atomic():
                    address = address_form.save()
                    company = company_form.save(commit=False)
                    company.address = address
                    company.save()

                    sponsor = sponsor_form.save(commit=False)
                    sponsor.company = company
                    sponsor.save()

                    bank_form.save()

                if request.headers.get("HX-Request"):
                    response = sponsor_list(request)
                    response["HX-Push-Url"] = reverse("members:sponsor-list")
                    return response
                return redirect("members:sponsor-list")
    else:
        sponsor_form = SponsorBaseForm()
        address_form = AddressForm(prefix="addr")
        individual_form = IndividualForm(prefix="ind")
        company_form = CompanyForm(prefix="com")
        bank_form = SponsorBankAccountForm(prefix="bank")

    return render(
        request,
        "members/sponsor_add.html",
        {
            "sponsor_form": sponsor_form,
            "address_form": address_form,
            "individual_form": individual_form,
            "company_form": company_form,
            "bank_form": bank_form,
            "sponsor_type": request.POST.get("sponsor_type", "individual"),
        },
    )


def sponsor_edit(request, pk):
    """Handles editing an existing Sponsor, their entity, Address, and Bank Account."""
    sponsor = get_object_or_404(Sponsor, pk=pk)
    is_individual = sponsor.individual is not None
    entity = sponsor.individual if is_individual else sponsor.company

    try:
        bank_account = sponsor.bank_account
    except BankAccount.DoesNotExist:
        bank_account = BankAccount(sponsor=sponsor)

    if request.method == "POST":
        sponsor_form = SponsorBaseForm(request.POST, instance=sponsor)
        address_form = AddressForm(request.POST, prefix="addr", instance=entity.address)
        bank_form = SponsorBankAccountForm(
            request.POST, prefix="bank", instance=bank_account
        )

        if is_individual:
            entity_form = IndividualForm(request.POST, prefix="entity", instance=entity)
        else:
            entity_form = CompanyForm(request.POST, prefix="entity", instance=entity)

        if all(
            [
                sponsor_form.is_valid(),
                address_form.is_valid(),
                entity_form.is_valid(),
                bank_form.is_valid(),
            ]
        ):
            with transaction.atomic():
                address = address_form.save()

                updated_entity = entity_form.save(commit=False)
                updated_entity.address = address
                updated_entity.save()

                sponsor_form.save()
                bank_form.save()

            if request.headers.get("HX-Request"):
                response = sponsor_unfold(request, sponsor.pk)
                response["HX-Push-Url"] = reverse(
                    "members:sponsor-unfold", args=[sponsor.pk]
                )
                return response
            return redirect("members:sponsor-unfold", pk=sponsor.pk)
    else:
        sponsor_form = SponsorBaseForm(instance=sponsor)
        address_form = AddressForm(prefix="addr", instance=entity.address)
        bank_form = SponsorBankAccountForm(prefix="bank", instance=bank_account)

        if is_individual:
            entity_form = IndividualForm(prefix="entity", instance=entity)
        else:
            entity_form = CompanyForm(prefix="entity", instance=entity)

    return render(
        request,
        "members/sponsor_edit.html",
        {
            "sponsor": sponsor,
            "sponsor_form": sponsor_form,
            "address_form": address_form,
            "entity_form": entity_form,
            "bank_form": bank_form,
            "is_individual": is_individual,
        },
    )


def sponsor_delete(request, pk):
    """Deletes the sponsor and removes the row from the DOM."""
    if request.method == "DELETE":
        sponsor = get_object_or_404(Sponsor, pk=pk)
        sponsor.delete()
        if request.headers.get("HX-Request"):
            hx_target = (request.headers.get("HX-Target") or "").removeprefix("#")
            if hx_target == "content-block":
                response = sponsor_list(request)
                response["HX-Push-Url"] = reverse("members:sponsor-list")
                return response
        return HttpResponse("")

    return HttpResponseNotAllowed(["DELETE"])
