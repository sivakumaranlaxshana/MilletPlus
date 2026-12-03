from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)


Amount = Annotated[
    Decimal,
    Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        allow_inf_nan=False,
    ),
]

Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=100,
    ),
]

Phone = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=7,
        max_length=30,
    ),
]

Address = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=5,
        max_length=500,
    ),
]


class OrderLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stock_id: Annotated[int, Field(gt=0, strict=True)]
    quantity_kg: Amount
    expected_unit_price: Amount


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_plan: Literal["full", "booking_plus_full"] = "full"
    request_key: UUID
    recipient_name: Name
    phone: Phone
    delivery_address: Address
    booking_date: date | None = None

    items: list[OrderLineCreate] = Field(
        min_length=1,
        max_length=50,
    )

    @model_validator(mode="after")
    def unique_stocks(self):
        if self.payment_plan == "booking_plus_full":
            if self.booking_date is not None:
                sri_lanka_tz = timezone(timedelta(hours=5, minutes=30))
                today = datetime.now(sri_lanka_tz).date()
                if self.booking_date < today:
                    raise ValueError("Booking date cannot be in the past.")
        elif self.booking_date is not None:
            raise ValueError("Online orders cannot include a booking date.")

        ids = [item.stock_id for item in self.items]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "Each stock may appear only once."
            )

        return self


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    stock_id: int
    variety_name: str
    packing_details: str | None = None
    pack_size_kg: Decimal | None = None
    quantity_kg: Decimal
    unit_price: Decimal
    line_total: Decimal


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    buyer_id: int

    status: Literal[
        "pending",
        "completed",
        "cancelled",
    ]

    recipient_name: str
    phone: str
    delivery_address: str
    booking_date: date | None = None
    total_amount: Decimal
    payment_state: str
    payment_plan: str = "full"
    booking_fee_amount: Decimal = Decimal("0")
    total_payable: Decimal

    created_at: datetime
    closed_at: datetime | None

    items: list[OrderItemResponse]


class OrderStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal[
        "completed",
        "cancelled",
    ]
