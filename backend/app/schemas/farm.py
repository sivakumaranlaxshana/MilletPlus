from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.land_area import AreaAmount, AreaUnit, normalize_area_input


FarmName = Annotated[
    str,
    Field(min_length=2, max_length=100),
]

District = Annotated[
    str,
    Field(min_length=2, max_length=50),
]

Location = Annotated[
    str,
    Field(min_length=2, max_length=255),
]

AreaAcres = AreaAmount

Latitude = Annotated[
    Decimal,
    Field(
        ge=-90,
        le=90,
        max_digits=9,
        decimal_places=6,
        allow_inf_nan=False,
    ),
]

Longitude = Annotated[
    Decimal,
    Field(
        ge=-180,
        le=180,
        max_digits=9,
        decimal_places=6,
        allow_inf_nan=False,
    ),
]


class FarmCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: FarmName
    district: District
    location: Location
    area_acres: AreaAcres | None = None
    area_value: AreaAmount | None = None
    area_unit: AreaUnit | None = None

    land_type: Literal["upland", "paddy", "other"] | None = None
    soil_type: str | None = Field(default=None, min_length=2, max_length=50)
    water_source: str | None = Field(default=None, min_length=2, max_length=150)
    irrigation_method: str | None = Field(default=None, min_length=2, max_length=50)
    equipment: str | None = Field(default=None, min_length=2, max_length=500)

    latitude: Latitude | None = None
    longitude: Longitude | None = None

    @field_validator(
        "name",
        "district",
        "location",
        mode="before",
    )
    @classmethod
    def clean_text(cls, value):
        if isinstance(value, str):
            return " ".join(value.split())

        return value

    @model_validator(mode="after")
    def validate_coordinates(self):
        normalize_area_input(self, required=True)
        if (
            (self.latitude is None)
            != (self.longitude is None)
        ):
            raise ValueError(
                "Provide both latitude and longitude, "
                "or leave both empty."
            )

        return self


class FarmUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: FarmName | None = None
    district: District | None = None
    location: Location | None = None
    area_acres: AreaAcres | None = None
    area_value: AreaAmount | None = None
    area_unit: AreaUnit | None = None

    land_type: Literal["upland", "paddy", "other"] | None = None
    soil_type: str | None = Field(default=None, min_length=2, max_length=50)
    water_source: str | None = Field(default=None, min_length=2, max_length=150)
    irrigation_method: str | None = Field(default=None, min_length=2, max_length=50)
    equipment: str | None = Field(default=None, min_length=2, max_length=500)

    latitude: Latitude | None = None
    longitude: Longitude | None = None

    @field_validator(
        "name",
        "district",
        "location",
        "area_acres",
        mode="before",
    )
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError(
                "This field cannot be null."
            )

        if isinstance(value, str):
            return " ".join(value.split())

        return value

    @model_validator(mode="after")
    def validate_update(self):
        submitted = self.model_fields_set

        if not submitted:
            raise ValueError(
                "Provide at least one field to update."
            )

        normalize_area_input(self, update=True)

        coordinates = {"latitude", "longitude"}

        if submitted & coordinates:
            if not coordinates.issubset(submitted):
                raise ValueError(
                    "Send latitude and longitude together."
                )

            if (
                (self.latitude is None)
                != (self.longitude is None)
            ):
                raise ValueError(
                    "Provide both coordinates, "
                    "or set both to null."
                )

        return self


class FarmResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    farmer_id: int

    name: str
    district: str
    location: str
    area_acres: Decimal
    area_value: Decimal | None = None
    area_unit: AreaUnit | None = None

    land_type: Literal["upland", "paddy", "other"] | None = None
    soil_type: str | None = Field(default=None, min_length=2, max_length=50)
    water_source: str | None = Field(default=None, min_length=2, max_length=150)
    irrigation_method: str | None = Field(default=None, min_length=2, max_length=50)
    equipment: str | None = Field(default=None, min_length=2, max_length=500)

    latitude: Decimal | None
    longitude: Decimal | None

    created_at: datetime
    updated_at: datetime