import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class PackageBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    currency: str = "KES"
    duration: int
    duration_unit: str = "HOURS"
    speed_limit: Optional[str] = None
    data_limit: int = 0
    data_limit_unit: str = "UNLIMITED"
    is_active: bool = True
    sort_order: int = 0

class PackageCreate(PackageBase):
    pass

class PackageResponse(PackageBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
