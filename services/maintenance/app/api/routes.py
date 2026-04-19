from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models import ProductionLine, Machine, MaintenanceTask, TaskCompletion
from app.domain.schemas import (
    LineOut, MachineOut, TaskOut, CriticalTaskOut, CompleteTaskRequest, HistoryOut,
)
from app.infrastructure.database import get_db
from app.infrastructure.word_generator import generate_checklist
from app.events.publisher import publish

# Shared auth dependency — inlined to avoid cross-package import issues in Docker
from fastapi import Request
from jose import JWTError, jwt
import os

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


router = APIRouter(tags=["maintenance"])


# --- Lines ---

@router.get("/api/lines", response_model=list[LineOut])
async def list_lines(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:read")),
):
    result = await db.execute(select(ProductionLine).order_by(ProductionLine.name))
    return [LineOut(id=l.id, name=l.name) for l in result.scalars()]


@router.get("/api/lines/{line_name}/machines", response_model=list[MachineOut])
async def list_machines(
    line_name: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:read")),
):
    result = await db.execute(
        select(Machine)
        .join(ProductionLine)
        .where(ProductionLine.name == line_name)
        .options(selectinload(Machine.tasks))
        .order_by(Machine.name)
    )
    machines = result.scalars().all()
    today = date.today()
    return [
        MachineOut(id=m.id, name=m.name, expired=any(t.due_date <= today for t in m.tasks))
        for m in machines
    ]


@router.get("/api/machines/{line_name}/{machine_name}", response_model=list[TaskOut])
async def machine_tasks(
    line_name: str,
    machine_name: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:read")),
):
    result = await db.execute(
        select(MaintenanceTask)
        .join(Machine).join(ProductionLine)
        .where(ProductionLine.name == line_name, Machine.name == machine_name)
        .order_by(MaintenanceTask.due_date)
    )
    today = date.today()
    return [
        TaskOut(
            id=t.id, part=t.part, activity=t.activity,
            frequency=t.frequency_days, due_date=t.due_date.isoformat(),
            is_expired=t.due_date <= today, is_reported=t.is_reported,
        )
        for t in result.scalars()
    ]


# --- All machines map (for dropdowns) ---

@router.get("/api/machines/map")
async def all_machines_map(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:read")),
):
    result = await db.execute(
        select(ProductionLine).options(selectinload(ProductionLine.machines))
    )
    return {
        line.name: sorted([m.name for m in line.machines])
        for line in result.scalars()
    }


# --- Critical / Expired Tasks ---

@router.get("/api/tasks/expired", response_model=list[CriticalTaskOut])
async def expired_tasks(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:read")),
):
    today = date.today()
    result = await db.execute(
        select(MaintenanceTask)
        .join(Machine).join(ProductionLine)
        .where(MaintenanceTask.due_date <= today)
        .order_by(MaintenanceTask.due_date)
    )
    tasks = result.scalars().all()

    # Need line/machine names — reload with joins
    out = []
    for t in tasks:
        machine = await db.get(Machine, t.machine_id, options=[selectinload(Machine.line)])
        out.append(CriticalTaskOut(
            id=t.id, line=machine.line.name, machine=machine.name,
            part=t.part, activity=t.activity, frequency=t.frequency_days,
            due_date=t.due_date.isoformat(), is_reported=t.is_reported,
        ))
    return out


# --- Report Done (Operator) ---

@router.post("/api/tasks/{task_id}/report-done")
async def report_done(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:write")),
):
    task = await db.get(MaintenanceTask, task_id, options=[selectinload(MaintenanceTask.machine)])
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.is_reported = True
    await db.commit()

    machine = await db.get(Machine, task.machine_id, options=[selectinload(Machine.line)])
    await publish("maintenance.task.reported", {
        "task_id": task.id,
        "machine": machine.name,
        "line": machine.line.name,
        "part": task.part,
        "reported_by": user["role"],
    })
    return {"status": "reported"}


# --- Complete Task (Manager) ---

@router.post("/api/tasks/{task_id}/complete")
async def complete_task(
    task_id: int,
    body: CompleteTaskRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:complete")),
):
    task = await db.get(MaintenanceTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    today = date.today()
    task.last_done = today
    task.due_date = today + timedelta(days=task.frequency_days)
    task.is_reported = False

    completion = TaskCompletion(
        task_id=task.id,
        completed_by=user["role"],
    )

    checklist_bytes = None
    if body.generate_word:
        machine = await db.get(Machine, task.machine_id)
        checklist_bytes = generate_checklist(
            machine.name, task.part, task.activity, task.due_date.isoformat()
        )

    db.add(completion)
    await db.commit()

    machine = await db.get(Machine, task.machine_id, options=[selectinload(Machine.line)])
    await publish("maintenance.task.completed", {
        "task_id": task.id,
        "machine": machine.name,
        "line": machine.line.name,
        "part": task.part,
        "completed_by": user["role"],
    })

    if checklist_bytes:
        return Response(
            content=checklist_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename=Checklist_{machine.name}.docx"},
        )
    return {"status": "completed", "new_due_date": task.due_date.isoformat()}


# --- History ---

@router.get("/api/history", response_model=list[HistoryOut])
async def history(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("maintenance:read")),
):
    result = await db.execute(
        select(TaskCompletion, MaintenanceTask, Machine, ProductionLine)
        .join(MaintenanceTask, TaskCompletion.task_id == MaintenanceTask.id)
        .join(Machine, MaintenanceTask.machine_id == Machine.id)
        .join(ProductionLine, Machine.line_id == ProductionLine.id)
        .order_by(TaskCompletion.completed_at.desc())
    )
    return [
        HistoryOut(
            date=comp.completed_at.strftime("%Y-%m-%d %H:%M"),
            line=line.name, machine=mach.name,
            part=task.part, activity=task.activity,
        )
        for comp, task, mach, line in result.all()
    ]
