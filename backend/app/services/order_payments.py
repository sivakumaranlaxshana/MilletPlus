from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.order_payment import OrderPayment


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def payment_rows(
    db: Session,
    order_id: int,
) -> list[OrderPayment]:
    # Caller must lock the Order before locking its payments.
    statement = (
        select(OrderPayment)
        .where(OrderPayment.order_id == order_id)
        .order_by(OrderPayment.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return list(db.scalars(statement).all())


def require_paid_payment(
    db: Session,
    order: Order,
) -> None:
    rows = payment_rows(db, order.id)

    if any(row.requires_review for row in rows):
        raise HTTPException(
            409,
            "A payment requires administrator review. "
            "Resolve it before completing this order.",
        )

    # Another submitted checkout could still produce
    # a second payment. Resolve it before fulfillment.
    if any(
        row.status == "pending"
        and row.checkout_reference is not None
        for row in rows
    ):
        raise HTTPException(
            409,
            "A gateway checkout is still pending. "
            "Reconcile it before completing this order.",
        )

    required = ["full_price"]
    if order.payment_plan == "booking_plus_full":
        required.insert(0, "booking_fee")
    paid = [row for row in rows if row.status == "paid"]
    if len(paid) != len(required):
        raise HTTPException(409, "Verified booking fee and full grain payment are required before completion.")
    for purpose in required:
        matching = [row for row in paid if row.purpose == purpose]
        if len(matching) != 1 or not verified_payment(order, matching[0]):
            raise HTTPException(409, "Each required payment must be verified and match the saved order amount.")


def expected_payment_amount(order, purpose):
    if purpose == "booking_fee" and order.payment_plan == "booking_plus_full":
        return order.booking_fee_amount
    if purpose == "full_price":
        return order.total_amount
    raise HTTPException(409, "Invalid payment purpose for this order.")


def verified_payment(order, payment):
    return (payment.status == "paid" and payment.provider == "payhere"
        and payment.currency == "LKR" and payment.amount == expected_payment_amount(order, payment.purpose)
        and bool(payment.provider_payment_id) and payment.paid_at is not None
        and payment.gateway_status_code == "2" and not payment.requires_review)


def next_payment_purpose(order, rows):
    if any(row.requires_review or row.status == "refunded" for row in rows):
        raise HTTPException(409, "A payment requires administrator review.")
    required = ["booking_fee", "full_price"] if order.payment_plan == "booking_plus_full" else ["full_price"]
    for purpose in required:
        paid = [row for row in rows if row.purpose == purpose and row.status == "paid"]
        if len(paid) > 1 or (paid and not verified_payment(order, paid[0])):
            raise HTTPException(409, "Payment verification requires administrator review.")
        if not paid:
            return purpose
    raise HTTPException(409, "This order is fully paid.")


def prepare_order_cancellation(
    db: Session,
    order: Order,
) -> None:
    rows = payment_rows(db, order.id)

    if any(row.requires_review for row in rows):
        raise HTTPException(
            409,
            "A payment requires administrator review. "
            "Resolve it before cancelling this order.",
        )

    if any(row.status == "paid" for row in rows):
        raise HTTPException(
            409,
            "This order has a paid payment. "
            "A verified refund is required before cancellation.",
        )

    if any(
        row.status == "pending"
        and row.checkout_reference is not None
        for row in rows
    ):
        raise HTTPException(
            409,
            "A gateway checkout is still pending. "
            "Reconcile it before cancelling this order.",
        )

    # Cancel only unsubmitted local pending payments.
    # Caller commits alongside cancellation and stock release.
    now = utc_now()

    for row in rows:
        if row.status == "pending":
            row.status = "cancelled"
            row.closed_at = now