from uuid import UUID

from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    organization_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: UUID
    org: UUID | None = None
    type: str


class UserResponse(BaseModel):
    id: UUID
    email: str
    role: str
    is_active: bool
    organization_id: UUID

    model_config = {"from_attributes": True}
