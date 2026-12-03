from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Boolean,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.database import Base

if TYPE_CHECKING:
    from app.models.crop_variety import CropVariety
    from app.models.farm import Farm


class CropCycle(Base):
    __tablename__ = "crop_cycles"

    __table_args__ = (
        CheckConstraint(
            "(image_url IS NULL AND image_public_id IS NULL) "
            "OR "
            "(image_url IS NOT NULL AND image_public_id IS NOT NULL)",
            name="ck_crop_cycles_image_pair",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    farm_id: Mapped[int] = mapped_column(
        ForeignKey(
            "farms.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    variety_id: Mapped[int] = mapped_column(
        ForeignKey(
            "crop_varieties.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    planting_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    stored_growth_stage: Mapped[str] = mapped_column(
        "growth_stage",
        String(50),
        default="Date calculated",
        nullable=False,
    )

    planted_area_acres: Mapped[Decimal | None] = mapped_column(Numeric(16, 8), nullable=True)
    planted_area_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 8), nullable=True)
    planted_area_unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    expected_harvest_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expected_quantity_kg: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")

    @property
    def age_days(self):
        today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
        return (today - self.planting_date).days

    @property
    def growth_stage(self):
        if self.is_closed:
            return "Harvest completed"
        if self.age_days < 0:
            return "Not yet planted"
        schedule = self.variety.growth_schedule if self.variety else None
        if not schedule:
            return "Stage schedule not configured"
        label = schedule[0]["label"]
        for step in schedule:
            if self.age_days >= step["start_day"]:
                label = step["label"]
        return label

    soil_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    irrigation_method: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    image_url: Mapped[str | None] = mapped_column(
        String(2048),
        nullable=True,
    )

    image_public_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    farm: Mapped["Farm"] = relationship(
        "Farm",
    )

    variety: Mapped["CropVariety"] = relationship(
        "CropVariety",
    )