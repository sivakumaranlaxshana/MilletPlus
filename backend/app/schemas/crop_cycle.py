from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.land_area import AreaAmount, AreaUnit, normalize_area_input


PositiveId = Annotated[
    int,
    Field(gt=0, strict=True),
]

CropText = Annotated[
    str,
    Field(min_length=2, max_length=50),
]


class CropCycleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    farm_id: PositiveId
    variety_id: PositiveId

    planting_date: date
    growth_stage: CropText | None = None # Legacy clients only; ignored by the server.
    soil_type: CropText
    irrigation_method: CropText

    planted_area_acres: AreaAmount | None = None
    planted_area_value: AreaAmount | None = None
    planted_area_unit: AreaUnit | None = None
    expected_harvest_date: date | None = None
    expected_quantity_kg: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)] | None = None
    is_closed: bool = Field(default=False, strict=True)

    @model_validator(mode="after")
    def normalize_area(self):
        return normalize_area_input(self, "planted_area")

    @field_validator(
        "growth_stage",
        "soil_type",
        "irrigation_method",
        mode="before",
    )
    @classmethod
    def clean_text(cls, value):
        if isinstance(value, str):
            return " ".join(value.split())

        return value


class CropCycleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    variety_id: PositiveId | None = None
    planting_date: date | None = None
    growth_stage: CropText | None = None # Legacy clients only; ignored by the server.
    soil_type: CropText | None = None
    irrigation_method: CropText | None = None

    planted_area_acres: AreaAmount | None = None
    planted_area_value: AreaAmount | None = None
    planted_area_unit: AreaUnit | None = None
    expected_harvest_date: date | None = None
    expected_quantity_kg: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)] | None = None
    is_closed: bool = Field(default=False, strict=True)

    @field_validator(
        "variety_id",
        "planting_date",
        "growth_stage",
        "soil_type",
        "irrigation_method",
        mode="before",
    )
    @classmethod
    def validate_submitted_value(cls, value):
        if value is None:
            raise ValueError(
                "This field cannot be null."
            )

        if isinstance(value, str):
            return " ".join(value.split())

        return value

    @model_validator(mode="after")
    def require_update_fields(self):
        if not self.model_fields_set:
            raise ValueError(
                "Provide at least one field to update."
            )

        return normalize_area_input(self, "planted_area", update=True)


class CropCycleResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    farm_id: int
    variety_id: int

    planting_date: date
    growth_stage: str
    soil_type: str
    irrigation_method: str

    planted_area_acres: Decimal | None = None
    planted_area_value: Decimal | None = None
    planted_area_unit: AreaUnit | None = None
    expected_harvest_date: date | None = None
    expected_quantity_kg: Decimal | None = None
    is_closed: bool = False
    age_days: int
    stage_is_estimated: bool = True

    image_url: str | None = None

    created_at: datetime
    updated_at: datetime