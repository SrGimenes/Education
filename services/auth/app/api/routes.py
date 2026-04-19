from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.schemas import LoginRequest, TokenResponse, RefreshRequest, UserInfo
from app.infrastructure.database import get_db
from app.infrastructure.security import decode_token, ROLE_PERMISSIONS
from app.services.auth_service import authenticate, refresh_access_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    # Visitor role needs no password
    if body.role == "VISITOR":
        from app.infrastructure.security import create_token
        role = "VISITOR"
        return TokenResponse(
            access_token=create_token(role, role, "access"),
            refresh_token=create_token(role, role, "refresh"),
            role=role,
            permissions=ROLE_PERMISSIONS.get(role, []),
        )

    result = await authenticate(db, body.role, body.password)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenResponse(**result)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest):
    result = refresh_access_token(body.refresh_token)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    return TokenResponse(**result)


@router.get("/me", response_model=UserInfo)
async def me(request: Request):
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Not authenticated")
    return UserInfo(
        role=payload["role"],
        permissions=payload.get("permissions", []),
    )


@router.get("/roles")
async def roles():
    return list(ROLE_PERMISSIONS.keys())
