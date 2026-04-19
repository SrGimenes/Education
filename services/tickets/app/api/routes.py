from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt
import os

from app.domain.models import Ticket, TicketPhoto, TicketEvent
from app.domain.schemas import TicketOut, TicketUpdateRequest
from app.infrastructure.database import get_db
from app.events.publisher import publish

JWT_SECRET = os.environ.get("JWT_SECRET", "")


def get_current_user(request: Request) -> dict:
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    if not token:
        raise HTTPException(status_code=401, detail="Missing token")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")
    return payload


def require_permission(permission: str):
    def checker(user: dict = Depends(get_current_user)):
        if permission not in user.get("permissions", []):
            raise HTTPException(status_code=403, detail=f"Missing permission: {permission}")
        return user
    return checker


router = APIRouter(prefix="/api/tickets", tags=["tickets"])


def _ticket_to_out(t: Ticket) -> TicketOut:
    return TicketOut(
        id=t.id, line=t.line, machine=t.machine,
        description=t.description, priority=t.priority,
        status=t.status, creator=t.creator_role,
        timestamp=t.created_at.strftime("%Y-%m-%d %H:%M"),
        photos=[p.file_url for p in t.photos],
    )


@router.get("", response_model=list[TicketOut])
async def list_tickets(
    status: str = "OPEN",
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("tickets:read")),
):
    q = select(Ticket).order_by(Ticket.created_at.desc())
    if status != "ALL":
        q = q.where(Ticket.status == status)
    result = await db.execute(q)
    return [_ticket_to_out(t) for t in result.scalars()]


@router.post("")
async def open_ticket(
    line: str = Form(...),
    machine: str = Form(...),
    description: str = Form(...),
    priority: str = Form("NORMAL"),
    creator: str = Form("MAINTENANCE"),
    file1: UploadFile | None = File(None),
    file2: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("tickets:write")),
):
    ticket = Ticket(
        line=line, machine=machine, description=description,
        priority=priority, creator_role=creator,
    )
    db.add(ticket)
    await db.flush()

    # Add timeline event
    db.add(TicketEvent(
        ticket_id=ticket.id, event_type="OPENED",
        actor=user["role"], data_json={"priority": priority},
    ))

    # TODO: upload files to MinIO and store URLs
    # For now, skip file storage

    await db.commit()

    await publish("tickets.ticket.opened", {
        "ticket_id": ticket.id, "line": line,
        "machine": machine, "priority": priority,
    })

    return {"status": "created", "ticket_id": ticket.id}


@router.patch("/{ticket_id}")
async def update_ticket(
    ticket_id: int,
    body: TicketUpdateRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("tickets:close")),
):
    ticket = await db.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = body.status
    if body.status == "CLOSED":
        ticket.closed_at = datetime.now(timezone.utc)
        ticket.closed_by = user["role"]

    db.add(TicketEvent(
        ticket_id=ticket.id, event_type=body.status,
        actor=user["role"],
    ))
    await db.commit()

    await publish("tickets.ticket.closed", {
        "ticket_id": ticket.id, "closed_by": user["role"],
    })

    return {"status": "updated"}


@router.get("/{ticket_id}/timeline")
async def ticket_timeline(
    ticket_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("tickets:read")),
):
    result = await db.execute(
        select(TicketEvent)
        .where(TicketEvent.ticket_id == ticket_id)
        .order_by(TicketEvent.timestamp)
    )
    return [
        {
            "event_type": e.event_type, "actor": e.actor,
            "timestamp": e.timestamp.isoformat(), "data": e.data_json,
        }
        for e in result.scalars()
    ]
