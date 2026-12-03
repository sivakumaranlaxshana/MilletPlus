"""Preserve area inputs and store farmer area stars.

Revision ID: d30f11302026
Revises: c30f110a2026
"""
from alembic import op
import sqlalchemy as sa

revision = "d30f11302026"
down_revision = "c30f110a2026"
branch_labels = None
depends_on = None


def upgrade():
    for table, prefix, nullable in [("farms", "area", False), ("crop_cycles", "planted_area", True)]:
        with op.batch_alter_table(table) as batch:
            batch.alter_column(f"{prefix}_acres", existing_type=sa.Numeric(10, 2),
                type_=sa.Numeric(16, 8), existing_nullable=nullable)
            batch.add_column(sa.Column(f"{prefix}_value", sa.Numeric(16, 8), nullable=True))
            batch.add_column(sa.Column(f"{prefix}_unit", sa.String(20), nullable=True))
        records = sa.table(table,
            sa.column(f"{prefix}_acres", sa.Numeric(16, 8)),
            sa.column(f"{prefix}_value", sa.Numeric(16, 8)),
            sa.column(f"{prefix}_unit", sa.String(20)))
        op.execute(records.update().where(records.c[f"{prefix}_acres"].is_not(None)).values({
            f"{prefix}_value": records.c[f"{prefix}_acres"], f"{prefix}_unit": "acre",
        }))
    op.add_column("users", sa.Column("farmer_area_stars", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("farmer_area_stars_updated_at", sa.DateTime(), nullable=True))
    users = sa.table("users", sa.column("id", sa.Integer()), sa.column("role", sa.String()),
        sa.column("farmer_area_stars", sa.Integer()), sa.column("farmer_area_stars_updated_at", sa.DateTime()))
    farms = sa.table("farms", sa.column("farmer_id", sa.Integer()), sa.column("area_acres", sa.Numeric(16, 8)))
    total = sa.select(sa.func.coalesce(sa.func.sum(farms.c.area_acres), 0)).where(
        farms.c.farmer_id == users.c.id).scalar_subquery()
    stars = sa.case((total <= 0, 0), (total <= 4, 1), (total <= 8, 2),
        (total <= 12, 3), (total <= 16, 4), else_=5)
    op.execute(users.update().where(users.c.role == "farmer").values(
        farmer_area_stars=stars, farmer_area_stars_updated_at=sa.func.now()))


def downgrade():
    op.drop_column("users", "farmer_area_stars_updated_at")
    op.drop_column("users", "farmer_area_stars")
    # Original unit inputs are removed; normalized acre values remain, rounded to two decimals.
    for table, prefix, nullable in [("crop_cycles", "planted_area", True), ("farms", "area", False)]:
        with op.batch_alter_table(table) as batch:
            batch.drop_column(f"{prefix}_unit")
            batch.drop_column(f"{prefix}_value")
            batch.alter_column(f"{prefix}_acres", existing_type=sa.Numeric(16, 8),
                type_=sa.Numeric(10, 2), existing_nullable=nullable)