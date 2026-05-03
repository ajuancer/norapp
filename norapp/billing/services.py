from decimal import Decimal

from django.db import transaction
from django.db.models import Count

from norapp.attendance.models import Session

from .models import ActivityPrice
from .models import Discount
from .models import Receipt
from .models import ReceiptRow

ACTIVITY_BROTHER_WITHOUT_PRICE = "Missing ActivityPrice for a brother's activity."


def _get_user_sessions(service_user, start_date, end_date):
    """Helper to fetch and annotate session counts."""
    return (
        Session.objects.filter(
            service_user=service_user,
            datetime__date__gte=start_date,
            datetime__date__lte=end_date,
            state__in=[Session.State.COMPLETED, Session.State.UNJUSTIFIED_ABSENCE],
        )
        .values("activity_id")
        .annotate(count=Count("id"))
    )


def _get_price_map(activity_ids, existing_map=None):
    """Fetches prices for activity IDs and updates the provided map."""
    price_map = existing_map or {}
    missing_ids = set(activity_ids) - set(price_map.keys())

    if missing_ids:
        prices = ActivityPrice.objects.filter(activity_id__in=missing_ids)
        price_map.update({p.activity_id: p.price_per_session for p in prices})

    return price_map


def _calculate_brothers_total(brothers, start_date, end_date, price_map):
    """Calculates the total cost for siblings' sessions."""
    brother_sessions = (
        Session.objects.filter(
            service_user__in=brothers,
            datetime__date__gte=start_date,
            datetime__date__lte=end_date,
            state="COMPLETED",
        )
        .values("activity_id")
        .annotate(count=Count("id"))
    )

    if not brother_sessions:
        return Decimal("0.00")

    brother_activity_ids = [s["activity_id"] for s in brother_sessions]
    _get_price_map(brother_activity_ids, existing_map=price_map)

    if set(brother_activity_ids) - set(price_map.keys()):
        raise ActivityPrice.DoesNotExist(ACTIVITY_BROTHER_WITHOUT_PRICE)

    return sum(
        (price_map[s["activity_id"]] * s["count"] for s in brother_sessions),
        Decimal("0.00"),
    )


@transaction.atomic
def generate_receipt_for_user(service_user, start_date, end_date):
    receipt = Receipt.objects.create(
        service_user=service_user, date_range_start=start_date, date_range_end=end_date
    )

    user_sessions = _get_user_sessions(service_user, start_date, end_date)
    if not user_sessions:
        receipt.calculate_total()
        return receipt

    activity_ids = [s["activity_id"] for s in user_sessions]
    price_map = _get_price_map(activity_ids)

    missing_prices = set(activity_ids) - set(price_map.keys())
    if missing_prices:
        # EM102 & TRY003 Fix: Assign to variable, avoid long inline f-strings
        msg = f"Missing ActivityPrice for activity IDs: {missing_prices}"
        raise ActivityPrice.DoesNotExist(msg)

    rows_to_create = []
    raw_total = Decimal("0.00")

    for session_data in user_sessions:
        price = price_map[session_data["activity_id"]]
        row_total = price * session_data["count"]
        raw_total += row_total
        rows_to_create.append(
            ReceiptRow(
                receipt=receipt,
                activity_id=session_data["activity_id"],
                number_of_sessions=session_data["count"],
                price_per_session=price,
                total=row_total,
            )
        )

    ReceiptRow.objects.bulk_create(rows_to_create)

    # Discount Logic
    discount_applied = False
    if raw_total > Decimal("120.00"):
        Discount.objects.create(
            receipt=receipt,
            name="Descuento por precio elevado",
            value=raw_total * Decimal("0.10"),
        )
        discount_applied = True

    if not discount_applied:
        brothers = service_user.brothers.all()
        brothers_total = _calculate_brothers_total(
            brothers, start_date, end_date, price_map
        )

        if (raw_total + brothers_total) > Decimal("120.00"):
            Discount.objects.create(
                receipt=receipt,
                name="Descuento por precio elevado entre hermanos",
                value=raw_total * Decimal("0.10"),
            )

    receipt.calculate_total()
    return receipt
