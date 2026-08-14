import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict
from app.db.models.admin_user import AdminRole

class AdminUserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: Optional[str] = None
    role: AdminRole = AdminRole.ADMIN
    is_active: bool = True

class AdminUserCreate(AdminUserBase):
    password: str

class AdminUserResponse(AdminUserBase):
    id: uuid.UUID
    last_login: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AdminUserResponse
