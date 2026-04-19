from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import select

from app.api.routes import router
from app.domain.models import Base, SparePart
from app.infrastructure.database import engine, async_session
from app.events.publisher import connect as mq_connect, disconnect as mq_disconnect


async def seed_demo_parts():
    async with async_session() as db:
        existing = await db.execute(select(SparePart).limit(1))
        if existing.scalar_one_or_none():
            return

        parts = [
            SparePart(part_no="BRG-6205", part_name="Ball Bearing 6205-2RS", supplier="SKF Australia", shelf="A1-03", total=12, unit_cost=18.50, reorder_limit=5),
            SparePart(part_no="BLT-A68", part_name="Timing Belt A68", supplier="Gates", shelf="A2-01", total=3, unit_cost=45.00, reorder_limit=4),
            SparePart(part_no="SL-M12", part_name="Mechanical Seal M12", supplier="John Crane", shelf="B1-02", total=2, unit_cost=320.00, reorder_limit=2),
            SparePart(part_no="FLT-HYD", part_name="Hydraulic Filter Element", supplier="Parker", shelf="C1-05", total=8, unit_cost=67.00, reorder_limit=3),
            SparePart(part_no="NZL-SS4", part_name="SS Nozzle 4mm", supplier="Spraying Systems", shelf="A3-01", total=15, unit_cost=28.00, reorder_limit=5),
            SparePart(part_no="MOT-0.75", part_name="Motor 0.75kW 3-Phase", supplier="WEG", shelf="D1-01", total=1, unit_cost=890.00, reorder_limit=1),
            SparePart(part_no="VLV-PN16", part_name="Ball Valve DN25 PN16", supplier="Burkert", shelf="B2-03", total=6, unit_cost=125.00, reorder_limit=2),
            SparePart(part_no="GSK-VITON", part_name="Viton Gasket Set", supplier="Flexitallic", shelf="A1-07", total=0, unit_cost=42.00, reorder_limit=3),
        ]
        db.add_all(parts)
        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_demo_parts()
    try:
        await mq_connect()
    except Exception:
        pass
    yield
    await mq_disconnect()
    await engine.dispose()


app = FastAPI(title="MDS Inventory Service", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "inventory"}
