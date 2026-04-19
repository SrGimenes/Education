from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import select

from app.api.routes import router
from app.domain.models import Base, User
from app.infrastructure.database import engine, async_session
from app.infrastructure.security import hash_password


async def seed_users():
    """Create default role-based users if they don't exist."""
    defaults = {
        "MANAGER": "manager123",
        "MAINTENANCE&FITTER": "maint123",
        "SUPERVISOR": "super123",
    }
    async with async_session() as db:
        for role, password in defaults.items():
            result = await db.execute(select(User).where(User.role == role))
            if not result.scalar_one_or_none():
                db.add(User(role=role, password_hash=hash_password(password)))
        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_users()
    yield
    await engine.dispose()


app = FastAPI(title="MDS Auth Service", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "auth"}
