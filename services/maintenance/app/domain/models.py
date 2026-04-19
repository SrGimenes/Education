from __future__ import annotations

from datetime import datetime, timezone, date

from sqlalchemy import String, Integer, Date, DateTime, ForeignKey, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ProductionLine(Base):
    __tablename__ = "production_lines"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    location: Mapped[str | None] = mapped_column(String(200))
    machines: Mapped[list[Machine]] = relationship(back_populates="line", lazy="selectin")


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[int] = mapped_column(primary_key=True)
    line_id: Mapped[int] = mapped_column(ForeignKey("production_lines.id"))
    name: Mapped[str] = mapped_column(String(200), index=True)
    status: Mapped[str] = mapped_column(String(50), default="active")
    line: Mapped[ProductionLine] = relationship(back_populates="machines")
    tasks: Mapped[list[MaintenanceTask]] = relationship(back_populates="machine", lazy="selectin")


class MaintenanceTask(Base):
    __tablename__ = "maintenance_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"))
    part: Mapped[str] = mapped_column(String(200))
    activity: Mapped[str] = mapped_column(Text)
    frequency_days: Mapped[int] = mapped_column(Integer)
    last_done: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date] = mapped_column(Date, index=True)
    is_reported: Mapped[bool] = mapped_column(default=False)
    machine: Mapped[Machine] = relationship(back_populates="tasks")


class TaskCompletion(Base):
    __tablename__ = "task_completions"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("maintenance_tasks.id"))
    completed_by: Mapped[str] = mapped_column(String(100))
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    notes: Mapped[str | None] = mapped_column(Text)
    checklist_url: Mapped[str | None] = mapped_column(String(500))
