from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class GrowthStep(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    start_day: int = Field(ge=0, le=1500, strict=True)
    label: str = Field(min_length=2, max_length=50)


def validate_schedule(value):
    if value is not None:
        days = [step.start_day for step in value]
        if not days or days[0] != 0 or days != sorted(set(days)):
            raise ValueError("Start the schedule at day 0 and use increasing unique days.")
    return value


class CropVarietyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=2,
        max_length=100,
    )

    growth_schedule: list[GrowthStep] | None = Field(default=None, min_length=1, max_length=20)

    _validate_schedule = field_validator("growth_schedule")(validate_schedule)

    market_price_per_kg: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
        allow_inf_nan=False,
    )

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):
        if isinstance(value, str):
            return " ".join(value.split())
        return value


class CropVarietyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    growth_schedule: list[GrowthStep] | None = Field(default=None, min_length=1, max_length=20)

    _validate_schedule = field_validator("growth_schedule")(validate_schedule)

    market_price_per_kg: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
        allow_inf_nan=False,
    )

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):
        if value is None:
            raise ValueError(
                "Name cannot be null. "
                "Omit it to keep the current name."
            )

        if isinstance(value, str):
            return " ".join(value.split())

        return value

    @model_validator(mode="after")
    def require_update(self):
        if not self.model_fields_set:
            raise ValueError(
                "Provide at least one field to update."
            )
        return self


class CropVarietyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    market_price_per_kg: Decimal | None
    price_updated_at: datetime | None
    growth_schedule: list[GrowthStep] | None = None
    