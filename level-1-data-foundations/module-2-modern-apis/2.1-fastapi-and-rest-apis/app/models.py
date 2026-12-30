"""What we store: the tickets table."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Ticket(SQLModel, table=True):
    __table_args__ = {"sqlite_autoincrement": True}  # never give a deleted ticket's id to a new one

    id: int | None = Field(default=None, primary_key=True)  # chosen by the database
    title: str
    description: str
    customer_email: str
    priority: str = Field(index=True)
    status: str = Field(default="open", index=True)
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
