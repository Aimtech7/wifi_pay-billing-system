import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class RouterBase(BaseModel):
    name: str
    router_identifier: str
    location: Optional[str] = None
    host: Optional[str] = None
    port: int = 8728
    status: str = "OFFLINE"
    is_active: bool = True

class RouterCreate(RouterBase):
    pass

class RouterResponse(RouterBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
