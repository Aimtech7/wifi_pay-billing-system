import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class VoucherRedeemRequest(BaseModel):
    code: str = Field(..., description="Voucher PIN code e.g. VOUCH1234")
    mac_address: str = Field(..., description="Client MAC Address e.g. AA:BB:CC:DD:EE:FF")
    router_identifier: Optional[str] = "TEST-ROUTER-001"

class VoucherResponse(BaseModel):
    id: uuid.UUID
    code: str
    package_id: uuid.UUID
    status: str
    used_by_mac: Optional[str] = None
    used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
