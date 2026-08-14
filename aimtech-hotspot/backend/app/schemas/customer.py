import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class CustomerBase(BaseModel):
    phone_number: str
    name: Optional[str] = None
    email: Optional[str] = None
    status: str = "ACTIVE"

class CustomerCreate(CustomerBase):
    pass

class CustomerResponse(CustomerBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
