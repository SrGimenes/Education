from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "MANAGER": [
        "maintenance:read", "maintenance:write", "maintenance:complete",
        "inventory:read", "inventory:write",
        "tickets:read", "tickets:write", "tickets:close",
    ],
    "MAINTENANCE&FITTER": [
        "maintenance:read", "maintenance:write",
        "inventory:read", "inventory:write",
        "tickets:read", "tickets:write",
    ],
    "SUPERVISOR": [
        "maintenance:read",
        "tickets:read", "tickets:write",
    ],
    "VISITOR": [
        "maintenance:read",
        "tickets:read",
    ],
}


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(sub: str, role: str, token_type: str = "access") -> str:
    if token_type == "access":
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES)
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS)

    payload = {
        "sub": sub,
        "role": role,
        "permissions": ROLE_PERMISSIONS.get(role, []),
        "type": token_type,
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        return None
