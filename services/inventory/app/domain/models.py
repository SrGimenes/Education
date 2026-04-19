from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import String, Integer, Numeric, DateTime, ForeignKey, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SparePart(Base):
    __tablename__ = "spare_parts"

    id: Mapped[int] = mapped_column(primary_key=True)
    part_no: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    part_name: Mapped[str] = mapped_column(String(200))
    supplier: Mapped[str | None] = mapped_column(String(200))
    shelf: Mapped[str | None] = mapped_column(String(50))
    total: Mapped[int] = mapped_column(Integer, default=0)
    unit_cost: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    reorder_limit: Mapped[int] = mapped_column(Integer, default=0)
    attachment_url: Mapped[str | None] = mapped_column(String(500))
    movements: Mapped[list[StockMovement]] = relationship(back_populates="part", lazy="selectin")


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(primary_key=True)
    part_id: Mapped[int] = mapped_column(ForeignKey("spare_parts.id"))
    action: Mapped[str] = mapped_column(String(20))  # receive / use
    qty: Mapped[int] = mapped_column(Integer)
    balance_after: Mapped[int] = mapped_column(Integer)
    performed_by: Mapped[str] = mapped_column(String(100))
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    part: Mapped[SparePart] = relationship(back_populates="movements")
