"""Create durable in-app admin notices when a booking date arrives."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.order import Order
from app.models.user import User

logger = logging.getLogger(__name__)
SRI_LANKA = timezone(timedelta(hours=5, minutes=30))


def create_due_booking_notifications(engine) -> int:
    """Persist one notification per active admin and due pending booking."""
    today = datetime.now(SRI_LANKA).date()
    created = 0

    with Session(engine) as db:
        admins = db.scalars(
            select(User.id).where(User.role == "admin", User.is_active.is_(True))
        ).all()
        if not admins:
            return 0

        due_orders = db.scalars(
            select(Order)
            .where(
                Order.payment_plan == "booking_plus_full",
                Order.booking_date.is_not(None),
                Order.booking_date <= today,
                Order.status == "pending",
            )
            .order_by(Order.booking_date, Order.id)
        ).all()

        for order in due_orders:
            event_key = f"booking_due:{order.id}"
            for admin_id in admins:
                exists = db.scalar(
                    select(Notification.id).where(
                        Notification.recipient_id == admin_id,
                        Notification.event_key == event_key,
                    )
                )
                if exists is not None:
                    continue
                db.add(
                    Notification(
                        recipient_id=admin_id,
                        harvest_id=None,
                        order_id=order.id,
                        event_key=event_key,
                        message=(
                            f"Booking #{order.id} for {order.recipient_name} "
                            f"is due today ({order.booking_date.isoformat()})."
                        ),
                    )
                )
                created += 1

        try:
            db.commit()
        except IntegrityError:
            # A second worker may have inserted the unique event concurrently.
            db.rollback()
            logger.info("A duplicate booking notification was skipped.")
            return 0

    return created


async def booking_notification_loop(engine) -> None:
    """Check once per minute; missed checks are recovered after restart."""
    while True:
        try:
            create_due_booking_notifications(engine)
        except Exception:
            logger.exception("Booking date notification check failed.")
        await asyncio.sleep(60)
