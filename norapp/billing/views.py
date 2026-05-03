from django.core.paginator import Paginator
from django.http import HttpResponse
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse
from weasyprint import HTML

from .forms import BankAccountForm
from .forms import ReceiptForm
from .forms import ReceiptSequenceForm
from .models import ActivityPrice
from .models import BankAccount
from .models import Receipt
from .models import ReceiptSequence
from .services import generate_receipt_for_user

# ==========================================
# BANK ACCOUNT VIEWS
# ==========================================


def bank_account_list(request):
    """Main view: Handles initial page load and HTMX pagination for Bank Accounts."""
    qs = (
        BankAccount.objects.select_related("service_user", "sponsor")
        .all()
        .order_by("id")
    )
    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj}

    if request.headers.get("HX-Request"):
        if request.headers.get("HX-Target") == "content-block":
            return render(
                request,
                "billing/partials/bank_account_list_content.html",
                context,
            )
        return render(request, "billing/partials/bank_account_table_body.html", context)

    return render(request, "billing/bank_account_list.html", context)


def bank_account_row(request, pk):
    """Returns a standard single row (used when collapsing an unfolded row)."""
    bank_account = get_object_or_404(BankAccount, pk=pk)
    return render(
        request,
        "billing/partials/bank_account_row.html",
        {"bank_account": bank_account},
    )


def bank_account_unfold(request, pk):
    """Returns the detail fragment showing bank account information."""
    bank_account = get_object_or_404(BankAccount, pk=pk)
    return render(
        request,
        "billing/partials/bank_account_detail.html",
        {"bank_account": bank_account},
    )


def bank_account_add(request):
    """Handles the HTMX fragment form for creating a bank account."""
    if request.method == "POST":
        form = BankAccountForm(request.POST)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                response = bank_account_list(request)
                response["HX-Push-Url"] = reverse("billing:bank-account-list")
                return response
            return redirect("billing:bank-account-list")
    else:
        form = BankAccountForm()

    return render(request, "billing/bank_account_add.html", {"form": form})


def bank_account_edit(request, pk):
    """Handles the HTMX fragment form for editing a bank account."""
    bank_account = get_object_or_404(BankAccount, pk=pk)
    if request.method == "POST":
        form = BankAccountForm(request.POST, instance=bank_account)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                response = bank_account_unfold(request, bank_account.pk)
                response["HX-Push-Url"] = reverse(
                    "billing:bank-account-unfold",
                    args=[bank_account.pk],
                )
                return response
            return redirect("billing:bank-account-unfold", pk=bank_account.pk)
    else:
        form = BankAccountForm(instance=bank_account)

    return render(
        request,
        "billing/bank_account_edit.html",
        {"bank_account": bank_account, "form": form},
    )


def bank_account_delete(request, pk):
    """Deletes the bank account and removes the row from the DOM."""
    if request.method == "DELETE":
        bank_account = get_object_or_404(BankAccount, pk=pk)
        bank_account.delete()
        if request.headers.get("HX-Request"):
            hx_target = (request.headers.get("HX-Target") or "").removeprefix("#")
            if hx_target == "content-block":
                response = bank_account_list(request)
                response["HX-Push-Url"] = reverse("billing:bank-account-list")
                return response
        return HttpResponse("")

    return HttpResponseNotAllowed(["DELETE"])


# ==========================================
# RECEIPT VIEWS
# ==========================================


def receipt_list(request):
    """Main view: Handles initial page load and HTMX pagination for Receipts."""
    qs = (
        Receipt.objects.select_related("service_user")
        .all()
        .order_by("-generation_date")
    )
    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj}

    if request.headers.get("HX-Request"):
        if request.headers.get("HX-Target") == "content-block":
            return render(
                request,
                "billing/partials/receipt_list_content.html",
                context,
            )
        return render(request, "billing/partials/billing_table_body.html", context)

    return render(request, "billing/receipt_list.html", context)


def receipt_row(request, pk):
    """Returns a standard single row (used when collapsing an unfolded row)."""
    receipt = get_object_or_404(Receipt, pk=pk)
    return render(request, "billing/partials/receipt_row.html", {"receipt": receipt})


def receipt_unfold(request, pk):
    """Returns the detail fragment showing receipt information."""
    receipt = get_object_or_404(Receipt, pk=pk)
    return render(request, "billing/partials/receipt_detail.html", {"receipt": receipt})


def receipt_add(request):
    """Handles the HTMX fragment form for creating a receipt."""
    if request.method == "POST":
        form = ReceiptForm(request.POST)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                response = receipt_list(request)
                response["HX-Push-Url"] = reverse("billing:receipt-list")
                return response
            return redirect("billing:receipt-list")
    else:
        form = ReceiptForm()

    return render(request, "billing/add_bill_modal.html", {"form": form})


def receipt_edit(request, pk):
    """Handles the HTMX fragment form for editing a receipt."""
    receipt = get_object_or_404(Receipt, pk=pk)

    if request.method == "POST":
        form = ReceiptForm(request.POST, instance=receipt)
        if form.is_valid():
            form.save()
            if request.headers.get("HX-Request"):
                response = receipt_unfold(request, receipt.pk)
                response["HX-Push-Url"] = reverse(
                    "billing:receipt-unfold", args=[receipt.pk]
                )
                return response
            return redirect("billing:receipt-unfold", pk=receipt.pk)
    else:
        form = ReceiptForm(instance=receipt)

    return render(
        request,
        "billing/receipt_edit.html",
        {"form": form, "receipt": receipt},
    )


def receipt_delete(request, pk):
    """Deletes the receipt and removes the row from the DOM."""
    if request.method == "DELETE":
        receipt = get_object_or_404(Receipt, pk=pk)
        receipt.delete()
        if request.headers.get("HX-Request"):
            hx_target = (request.headers.get("HX-Target") or "").removeprefix("#")
            if hx_target == "content-block":
                response = receipt_list(request)
                response["HX-Push-Url"] = reverse("billing:receipt-list")
                return response
        return HttpResponse("")

    return HttpResponseNotAllowed(["DELETE"])


def receipt_line_items_fragment(request, pk):
    """Returns an HTMX fragment containing line items and discounts for a receipt."""
    receipt = get_object_or_404(Receipt, pk=pk)

    line_items = receipt.line_items.select_related("activity").all()
    discounts = receipt.discounts.all()

    return render(
        request,
        "billing/partials/receipt_line_items_table.html",
        {"receipt": receipt, "line_items": line_items, "discounts": discounts},
    )


def bill_config_view(request):
    sequence, _ = ReceiptSequence.objects.get_or_create(pk=1)

    if request.method == "POST":
        form = ReceiptSequenceForm(request.POST, instance=sequence)
        if form.is_valid():
            form.save()
            response = HttpResponse("")
            response["HX-Trigger"] = "closeModal, refreshTable"
            return response
    else:
        form = ReceiptSequenceForm(instance=sequence)

    return render(request, "billing/partials/config_modal.html", {"form": form})


def billing_add_view(request):
    if request.method == "POST":
        form = ReceiptForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data["service_user"]
            start_date = form.cleaned_data["date_range_start"]
            end_date = form.cleaned_data["date_range_end"]

            try:
                generate_receipt_for_user(user, start_date, end_date)
            except ActivityPrice.DoesNotExist as e:
                form.add_error(None, str(e))
            except Exception as e:  # noqa: BLE001
                # ValueError, ValidationError expected from the service.
                form.add_error(None, f"An unexpected error occurred: {e!s}")
            else:
                response = HttpResponse(status=204)
                response["HX-Trigger"] = "closeModal, refreshTable"
                return response
    else:
        form = ReceiptForm()

    return render(request, "billing/partials/add_bill_modal.html", {"form": form})


def generate_pdf_view(request, pk):
    receipt = get_object_or_404(Receipt, pk=pk)

    context = {"receipt": receipt}
    html_string = render_to_string("billing/pdf/receipt_template.html", context)
    html = HTML(string=html_string, base_url=request.build_absolute_uri("/"))
    pdf_file = html.write_pdf()

    response = HttpResponse(pdf_file, content_type="application/pdf")
    filename = f"Receipt_{receipt.reference_number.replace('/', '_')}.pdf"
    response["Content-Disposition"] = f'inline; filename="{filename}"'

    return response
