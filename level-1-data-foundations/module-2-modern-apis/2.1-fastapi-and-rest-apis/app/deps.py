"""Shared dependencies: the database session, the caller, the admin check and the ticket lookup."""

import secrets
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Path, Security
from fastapi.security import APIKeyHeader
from sqlmodel import Session

from app.config import settings
from app.database import get_session
from app.models import Ticket

MAX_ID = 2_147_483_647  # the largest id a normal integer column can hold

SessionDep = Annotated[Session, Depends(get_session)]

# auto_error=False: we send our own 401. This also adds the Authorize button to /docs.
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


@dataclass(frozen=True)
class Caller:
    name: str
    is_admin: bool


def get_caller(api_key: Annotated[str | None, Security(api_key_header)]) -> Caller:
    """Who is calling? 401 if we don't know."""
    known_keys = [
        (settings.agent_api_key, Caller(name="agent", is_admin=False)),
        (settings.admin_api_key, Caller(name="admin", is_admin=True)),
    ]
    for known_key, caller in known_keys:
        expected = known_key.get_secret_value().encode()
        if api_key and secrets.compare_digest(api_key.encode(), expected):
            return caller
    raise HTTPException(
        status_code=401,
        detail="Missing or wrong API key",
        headers={"WWW-Authenticate": "APIKey"},
    )


CallerDep = Annotated[Caller, Depends(get_caller)]


def require_admin(caller: CallerDep) -> None:
    """403 if we know the caller, but they are not an admin."""
    if not caller.is_admin:
        raise HTTPException(status_code=403, detail="Only an admin can do this")


def get_ticket(ticket_id: Annotated[int, Path(ge=1, le=MAX_ID)], session: SessionDep) -> Ticket:
    """Find the ticket in the URL. 404 if it does not exist."""
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


TicketDep = Annotated[Ticket, Depends(get_ticket)]
