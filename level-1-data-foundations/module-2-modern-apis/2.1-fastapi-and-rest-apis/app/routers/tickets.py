"""The /tickets endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlmodel import func, select

from app.deps import MAX_ID, CallerDep, SessionDep, TicketDep, get_caller, require_admin
from app.models import Ticket, utc_now
from app.schemas import Priority, Status, TicketCreate, TicketOut, TicketPage, TicketUpdate

# The dependency here protects every endpoint in this file, so none can be forgotten.
router = APIRouter(
    prefix="/tickets",
    tags=["tickets"],
    dependencies=[Depends(get_caller)],
    responses={401: {"description": "Missing or wrong API key"}},
)

UNREADABLE = {400: {"description": "The body cannot be read"}}
NOT_FOUND = {404: {"description": "Ticket not found"}}


@router.post("", status_code=201, response_model=TicketOut, responses=UNREADABLE)
def create_ticket(data: TicketCreate, caller: CallerDep, session: SessionDep, response: Response):
    ticket = Ticket(**data.model_dump(), created_by=caller.name)
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    response.headers["Location"] = f"/tickets/{ticket.id}"
    return ticket


@router.get("", response_model=TicketPage)
def list_tickets(
    session: SessionDep,
    status: Status | None = None,
    priority: Priority | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_ID)] = 0,
):
    filters = []
    if status:
        filters.append(Ticket.status == status)
    if priority:
        filters.append(Ticket.priority == priority)

    total = session.exec(select(func.count()).select_from(Ticket).where(*filters)).one()
    newest_first = select(Ticket).where(*filters).order_by(Ticket.id.desc())
    items = session.exec(newest_first.offset(offset).limit(limit)).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{ticket_id}", response_model=TicketOut, responses=NOT_FOUND)
def read_ticket(ticket: TicketDep):
    return ticket


@router.patch(
    "/{ticket_id}",
    response_model=TicketOut,
    responses={**UNREADABLE, **NOT_FOUND, 409: {"description": "The ticket is closed"}},
)
def update_ticket(data: TicketUpdate, ticket: TicketDep, session: SessionDep):
    changes = data.model_dump(exclude_unset=True)  # only the fields the client really sent

    stays_closed = changes.get("status", ticket.status) == "closed"
    if ticket.status == "closed" and stays_closed:
        raise HTTPException(status_code=409, detail="This ticket is closed. Reopen it first")

    for field, value in changes.items():
        setattr(ticket, field, value)
    ticket.updated_at = utc_now()
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    return ticket


@router.delete(
    "/{ticket_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={**NOT_FOUND, 403: {"description": "Only an admin can do this"}},
)
def delete_ticket(ticket: TicketDep, session: SessionDep) -> None:
    session.delete(ticket)
    session.commit()
