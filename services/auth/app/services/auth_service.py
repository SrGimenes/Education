from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import User
from app.infrastructure.security import verify_password, create_token, ROLE_PERMISSIONS, decode_token


async def authenticate(db: AsyncSession, role: str, password: str) -> dict | None:
    result = await db.execute(select(User).where(User.role == role))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        return None

    return {
        "access_token": create_token(role, role, "access"),
        "refresh_token": create_token(role, role, "refresh"),
        "role": role,
        "permissions": ROLE_PERMISSIONS.get(role, []),
    }


def refresh_access_token(refresh_token: str) -> dict | None:
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        return None

    role = payload["role"]
    return {
        "access_token": create_token(role, role, "access"),
        "refresh_token": create_token(role, role, "refresh"),
        "role": role,
        "permissions": ROLE_PERMISSIONS.get(role, []),
    }
