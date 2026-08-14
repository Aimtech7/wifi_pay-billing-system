import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

class VoucherRedeemRequest(BaseModel):
    code: str = Field(..., description="Voucher PIN code e.g. AIM-7K9P-2M4X")
    mac_address: str = Field(..., description="Client MAC Address e.g. AA:BB:CC:DD:EE:FF")
    router_identifier: Optional[str] = "TEST-ROUTER-001"

class VoucherBatchCreateRequest(BaseModel):
    package_id: uuid.UUID
    quantity: int = Field(..., ge=1, le=1000, description="Number of vouchers to generate (1-1000)")
    expires_at: Optional[datetime] = None

class VoucherBatchResponse(BaseModel):
    batch_id: str
    quantity: int
    package_id: str
    package_name: str
    created_at: str
    vouchers: List[str]

class VoucherResponse(BaseModel):
    id: uuid.UUID
    code: str
    package_id: uuid.UUID
    batch_id: Optional[str] = None
    status: str
    used_by_mac: Optional[str] = None
    used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
