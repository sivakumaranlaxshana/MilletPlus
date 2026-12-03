"""Farmer operations, quality, notifications and separate booking fee.
Revision ID: c30f110a2026
Revises: 86e343ed6db6
"""
from alembic import op
import sqlalchemy as sa
revision = "c30f110a2026"
down_revision = "86e343ed6db6"
branch_labels = None
depends_on = None


def columns():
    return {
        "farms": [sa.Column("land_type", sa.String(20)), sa.Column("soil_type", sa.String(50)),
            sa.Column("water_source", sa.String(150)), sa.Column("irrigation_method", sa.String(50)),
            sa.Column("equipment", sa.String(500))],
        "crop_varieties": [sa.Column("growth_schedule", sa.JSON())],
        "crop_cycles": [sa.Column("planted_area_acres", sa.Numeric(10, 2)),
            sa.Column("expected_harvest_date", sa.Date()), sa.Column("expected_quantity_kg", sa.Numeric(12, 2)),
            sa.Column("is_closed", sa.Boolean(), nullable=False, server_default=sa.text("0"))],
        "harvests": [sa.Column("product_form", sa.String(20)), sa.Column("quality_notes", sa.String(1000)),
            sa.Column("moisture_percent", sa.Numeric(5, 2)), sa.Column("moisture_tested_on", sa.Date()),
            sa.Column("packing_details", sa.String(500)), sa.Column("pack_size_kg", sa.Numeric(12, 2)),
            sa.Column("product_image_public_id", sa.String(255)), sa.Column("packing_image_public_id", sa.String(255)),
            sa.Column("product_image_url", sa.String(2048)), sa.Column("packing_image_url", sa.String(2048)),
            sa.Column("asking_price_per_kg", sa.Numeric(12, 2))],
        "orders": [sa.Column("payment_plan", sa.String(30), nullable=False, server_default="full"),
            sa.Column("booking_fee_amount", sa.Numeric(26, 2), nullable=False, server_default="0")],
        "order_payments": [sa.Column("purpose", sa.String(20), nullable=False, server_default="full_price")],
        "order_items": [sa.Column("packing_details", sa.String(500)), sa.Column("pack_size_kg", sa.Numeric(12, 2))],
    }

def upgrade():
    for table, fields in columns().items():
        for column in fields:
            op.add_column(table, column)
    op.create_table("notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recipient_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("harvest_id", sa.Integer(), sa.ForeignKey("harvests.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_key", sa.String(100), nullable=False),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column("read_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("recipient_id", "event_key", name="uq_notification_recipient_event"))
    op.create_index("ix_notifications_recipient_id", "notifications", ["recipient_id"])
    op.create_index("ix_notifications_harvest_id", "notifications", ["harvest_id"])


def downgrade():
    op.drop_table("notifications")
    for table, fields in reversed(list(columns().items())):
        for column in reversed(fields):
            op.drop_column(table, column.name)