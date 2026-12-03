from sqlalchemy import select
from app.models.notification import Notification
from app.models.user import User


def notify_admins(db, harvest, farmer, event):
    ids = db.scalars(select(User.id).where(User.role == "admin", User.is_active.is_(True)))
    for recipient_id in ids:
        db.add(Notification(recipient_id=recipient_id, harvest_id=harvest.id,
            event_key=f"{event}:{harvest.id}",
            message=f"{farmer.name}: harvest #{harvest.id}, {harvest.total_quantity_kg} kg submitted for review."))


def notify_farmer(db, harvest):
    db.add(Notification(recipient_id=harvest.crop_cycle.farm.farmer_id,
        harvest_id=harvest.id, event_key=f"harvest_{harvest.status}:{harvest.id}",
        message=f"Harvest #{harvest.id}: {harvest.status}. {harvest.review_note or ''}"[:500]))