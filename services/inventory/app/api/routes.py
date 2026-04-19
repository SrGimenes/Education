from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt
import os

from app.domain.models import SparePart, StockMovement
from app.domain.schemas import PartOut, InventoryResponse, StockUpdateRequest, NewPartRequest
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


router = APIRouter(prefix="/api/parts", tags=["inventory"])


def _part_to_out(p: SparePart) -> PartOut:
    value = p.total * float(p.unit_cost)
    if p.total <= 0:
        icon = "🔴"
    elif p.total <= p.reorder_limit:
        icon = "🟡"
    else:
        icon = "🟢"
    return PartOut(
        part_no=p.part_no, part_name=p.part_name,
        supplier=p.supplier or "", shelf=p.shelf or "",
        total=p.total, unit_cost=float(p.unit_cost),
        inv_value=f"A${value:,.2f}", reorder_limit=p.reorder_limit,
        status_icon=icon, attachments=p.attachment_url or "",
    )


@router.get("", response_model=InventoryResponse)
async def list_parts(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("inventory:read")),
):
    result = await db.execute(select(SparePart).order_by(SparePart.part_no))
    parts = result.scalars().all()
    items = [_part_to_out(p) for p in parts]
    grand = sum(p.total * float(p.unit_cost) for p in parts)
    return InventoryResponse(items=items, grand_total=f"A${grand:,.2f}")


@router.get("/{part_no}")
async def get_part(
    part_no: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("inventory:read")),
):
    result = await db.execute(select(SparePart).where(SparePart.part_no == part_no))
    part = result.scalar_one_or_none()
    if not part:
        raise HTTPException(status_code=404, detail="Part not found")
    return _part_to_out(part)


@router.patch("/{part_no}/stock")
async def update_stock(
    part_no: str,
    body: StockUpdateRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("inventory:write")),
):
    result = await db.execute(select(SparePart).where(SparePart.part_no == part_no))
    part = result.scalar_one_or_none()
    if not part:
        raise HTTPException(status_code=404, detail="Part not found")

    if body.action == "receive":
        part.total += body.qty
    elif body.action == "use":
        if part.total < body.qty:
            raise HTTPException(status_code=400, detail="Insufficient stock")
        part.total -= body.qty
    else:
        raise HTTPException(status_code=400, detail="Invalid action")

    movement = StockMovement(
        part_id=part.id, action=body.action, qty=body.qty,
        balance_after=part.total, performed_by=user["role"],
    )
    db.add(movement)
    await db.commit()

    await publish("inventory.stock.updated", {
        "part_no": part.part_no, "action": body.action,
        "qty": body.qty, "balance": part.total,
    })

    if part.total <= part.reorder_limit:
        await publish("inventory.stock.low", {
            "part_no": part.part_no, "part_name": part.part_name,
            "balance": part.total, "reorder_limit": part.reorder_limit,
        })

    return {"status": "ok", "new_balance": part.total}


@router.post("")
async def add_part(
    body: NewPartRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("inventory:write")),
):
    # Check role is MANAGER
    if user.get("role") != "MANAGER":
        raise HTTPException(status_code=403, detail="Only managers can add parts")

    existing = await db.execute(select(SparePart).where(SparePart.part_no == body.part_no))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Part number already exists")

    part = SparePart(
        part_no=body.part_no, part_name=body.part_name,
        supplier=body.supplier, shelf=body.shelf,
        total=body.qty_received, unit_cost=body.unit_cost,
        reorder_limit=body.qty_reorder,
    )
    db.add(part)
    await db.commit()
    return {"status": "created", "part_no": part.part_no}


@router.get("/{part_no}/movements")
async def part_movements(
    part_no: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("inventory:read")),
):
    result = await db.execute(
        select(StockMovement)
        .join(SparePart)
        .where(SparePart.part_no == part_no)
        .order_by(StockMovement.timestamp.desc())
        .limit(50)
    )
    return [
        {
            "action": m.action, "qty": m.qty, "balance_after": m.balance_after,
            "performed_by": m.performed_by,
            "timestamp": m.timestamp.isoformat(),
        }
        for m in result.scalars()
    ]
