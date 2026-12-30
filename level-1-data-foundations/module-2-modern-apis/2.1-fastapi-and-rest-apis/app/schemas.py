"""What clients may send, and what they get back."""

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

Priority = Literal["low", "medium", "high", "urgent"]
Status = Literal["open", "in_progress", "resolved", "closed"]
Title = Annotated[str, Field(min_length=3, max_length=200)]
Description = Annotated[str, Field(min_length=1, max_length=5000)]


class RequestModel(BaseModel):
    """Rules for every request body: trim spaces, and refuse fields we don't know."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TicketCreate(RequestModel):
    title: Title
    description: Description
    customer_email: EmailStr
    priority: Priority = "medium"


def describe_update(schema: dict) -> None:
    """Make /docs match the real rules: send at least one field, and no field has a default."""
    schema["minProperties"] = 1
    for field in schema["properties"].values():
        field.pop("default", None)


class TicketUpdate(RequestModel):
    """Every field can be left out. The defaults are never saved: see exclude_unset in the router."""

    model_config = ConfigDict(json_schema_extra=describe_update)

    title: Title = ""
    description: Description = ""
    priority: Priority = "medium"
    status: Status = "open"

    @model_validator(mode="after")
    def need_one_field(self):
        if not self.model_fields_set:
            raise ValueError("Send at least one field to change")
        return self


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # can be built from a database row

    id: int
    title: str
    description: str
    customer_email: str
    priority: Priority
    status: Status
    created_by: str
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def mark_as_utc(cls, value: datetime) -> datetime:
        # We always save UTC, but SQLite forgets the time zone.
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class TicketPage(BaseModel):
    items: list[TicketOut]
    total: int
    limit: int
    offset: int
