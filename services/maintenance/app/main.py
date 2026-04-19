from contextlib import asynccontextmanager
from datetime import date, timedelta

from fastapi import FastAPI
from sqlalchemy import select

from app.api.routes import router
from app.domain.models import Base, ProductionLine, Machine, MaintenanceTask
from app.infrastructure.database import engine, async_session
from app.events.publisher import connect as mq_connect, disconnect as mq_disconnect


async def seed_demo_data():
    """Seed some demo production lines, machines, and tasks."""
    async with async_session() as db:
        existing = await db.execute(select(ProductionLine).limit(1))
        if existing.scalar_one_or_none():
            return

        today = date.today()
        lines_data = {
            "LINE 1 - PACKAGING": [
                ("Wrapper Machine A", [
                    ("Belt Drive", "Inspect and tension belt", 30),
                    ("Heating Element", "Check temperature calibration", 14),
                    ("Conveyor Rollers", "Lubricate bearings", 60),
                ]),
                ("Labeler B", [
                    ("Print Head", "Clean and align print head", 7),
                    ("Label Roll Feeder", "Check tension and alignment", 30),
                ]),
            ],
            "LINE 2 - FILLING": [
                ("Filler Station 1", [
                    ("Nozzle Assembly", "Disassemble and clean nozzles", 14),
                    ("Pump Seals", "Inspect seals for wear", 90),
                    ("Flow Meter", "Calibrate flow meter", 30),
                ]),
                ("Capper Unit", [
                    ("Torque Head", "Calibrate torque settings", 30),
                    ("Cap Sorter Bowl", "Clean and inspect bowl", 60),
                ]),
            ],
            "LINE 3 - MIXING": [
                ("Mixer Tank A", [
                    ("Agitator Blades", "Inspect blade wear", 60),
                    ("Shaft Seal", "Replace mechanical seal", 180),
                ]),
                ("Transfer Pump P1", [
                    ("Impeller", "Check impeller clearance", 90),
                    ("Motor Bearings", "Grease motor bearings", 30),
                ]),
            ],
        }

        for line_name, machines in lines_data.items():
            line = ProductionLine(name=line_name)
            db.add(line)
            await db.flush()

            for machine_name, tasks in machines:
                machine = Machine(name=machine_name, line_id=line.id)
                db.add(machine)
                await db.flush()

                for part, activity, freq in tasks:
                    # Stagger due dates: some expired, some upcoming
                    offset = freq - 45  # some will be negative (expired)
                    task = MaintenanceTask(
                        machine_id=machine.id,
                        part=part,
                        activity=activity,
                        frequency_days=freq,
                        last_done=today - timedelta(days=freq + 10),
                        due_date=today + timedelta(days=offset),
                    )
                    db.add(task)

        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_demo_data()
    try:
        await mq_connect()
    except Exception:
        pass  # RabbitMQ may not be ready yet; events will reconnect
    yield
    await mq_disconnect()
    await engine.dispose()


app = FastAPI(title="MDS Maintenance Service", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "maintenance"}
