from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    # BANK ACCOUNTS
    # Main list and pagination (HTMX injected)
    path("bank-accounts/", views.bank_account_list, name="bank-account-list"),
    # Modal form creation
    path("bank-accounts/add/", views.bank_account_add, name="bank-account-add"),
    path(
        "bank-accounts/<int:pk>/edit/",
        views.bank_account_edit,
        name="bank-account-edit",
    ),
    # HTMX partials for row states
    path(
        "bank-accounts/<int:pk>/row/", views.bank_account_row, name="bank-account-row"
    ),
    path(
        "bank-accounts/<int:pk>/unfold/",
        views.bank_account_unfold,
        name="bank-account-unfold",
    ),
    # Deletion endpoint
    path(
        "bank-accounts/<int:pk>/delete/",
        views.bank_account_delete,
        name="bank-account-delete",
    ),
    # RECEIPTS
    # Main list and pagination (HTMX injected)
    path("receipts/", views.receipt_list, name="receipt-list"),
    # Modal form creation
    path("receipts/add/", views.billing_add_view, name="receipt-add"),
    path(
        "receipts/<int:pk>/edit/",
        views.receipt_edit,
        name="receipt-edit",
    ),
    # HTMX partials for row states
    path("receipts/<int:pk>/row/", views.receipt_row, name="receipt-row"),
    path(
        "receipts/<int:pk>/unfold/",
        views.receipt_unfold,
        name="receipt-unfold",
    ),
    # Deletion endpoint
    path(
        "receipts/<int:pk>/delete/",
        views.receipt_delete,
        name="receipt-delete",
    ),
    # Fragment for line items (ReceiptRows and Discounts) related to the receipt
    path(
        "receipts/<int:pk>/line-items-fragment/",
        views.receipt_line_items_fragment,
        name="receipt-line-items-fragment",
    ),
    path("settings/", views.bill_config_view, name="settings"),
    path("receipts/<int:pk>/pdf/", views.generate_pdf_view, name="generate-pdf"),
]
