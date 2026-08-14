import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class STKPushRequest(BaseModel):
    package_id: uuid.UUID = Field(..., description="ID of the package selected by customer")
    phone_number: str = Field(..., description="Customer M-Pesa phone number e.g. 0712345678")
    mac_address: str = Field(..., description="Client MAC Address e.g. AA:BB:CC:DD:EE:FF")
    router_identifier: Optional[str] = Field("TEST-ROUTER-001", description="Identifier of the router")
    ip_address: Optional[str] = None

class STKPushResponse(BaseModel):
    payment_id: uuid.UUID
    checkout_request_id: str
    status: str
    message: str

class PaymentResponse(BaseModel):
    id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None
    package_id: uuid.UUID
    amount: float
    currency: str
    phone_number: str
    status: str
    provider: str
    checkout_request_id: Optional[str] = None
    transaction_reference: Optional[str] = None
    failure_reason: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
