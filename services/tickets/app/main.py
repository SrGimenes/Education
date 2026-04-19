from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.domain.models import Base
from app.infrastructure.database import engine
from app.events.publisher import connect as mq_connect, disconnect as mq_disconnect


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        await mq_connect()
    except Exception:
        pass
    yield
    await mq_disconnect()
    await engine.dispose()


app = FastAPI(title="MDS Ticket Service", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "tickets"}
