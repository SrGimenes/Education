from pydantic import BaseModel


class LoginRequest(BaseModel):
    role: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    role: str
    permissions: list[str]


class RefreshRequest(BaseModel):
    refresh_token: str


class UserInfo(BaseModel):
    role: str
    permissions: list[str]
