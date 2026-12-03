"""Require a date for bookings and connect due-date notifications to orders."""
from alembic import op
import sqlalchemy as sa

revision = "d714a6b2c901"
down_revision = "d30f11302026"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("orders", sa.Column("booking_date", sa.Date(), nullable=True))
    op.alter_column("notifications", "harvest_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("notifications", sa.Column("order_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_notifications_order_id_orders",
        "notifications",
        "orders",
        ["order_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_notifications_order_id", "notifications", ["order_id"])


def downgrade():
    op.drop_index("ix_notifications_order_id", table_name="notifications")
    op.drop_constraint("fk_notifications_order_id_orders", "notifications", type_="foreignkey")
    op.drop_column("notifications", "order_id")
    op.alter_column("notifications", "harvest_id", existing_type=sa.Integer(), nullable=False)
    op.drop_column("orders", "booking_date")
