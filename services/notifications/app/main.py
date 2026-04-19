import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.events.consumer import start_consumer


@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.create_task(start_consumer())
    yield


app = FastAPI(title="MDS Notification Service", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "notifications"}
