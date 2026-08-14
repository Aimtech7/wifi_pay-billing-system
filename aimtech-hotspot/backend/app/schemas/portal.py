import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class PortalInitRequest(BaseModel):
    router_identifier: Optional[str] = Field(None, description="Router identifier string (e.g. RTR-001)")
    mac_address: Optional[str] = Field(None, description="Client MAC address")
    ip_address: Optional[str] = Field(None, description="Client IP address")
    chap_id: Optional[str] = Field(None, description="MikroTik RouterOS CHAP ID")
    chap_challenge: Optional[str] = Field(None, description="MikroTik RouterOS CHAP Challenge")

class PackagePublicResponse(BaseModel):
    id: uuid.UUID
    name: str
    price: float
    currency: str = "KES"
    duration: int
    duration_unit: str
    speed_limit: Optional[str] = None
    data_limit: int = 0  # 0 = unlimited
    description: Optional[str] = None

class PortalInitResponse(BaseModel):
    router_identifier: str
    router_name: str
    mac_address: Optional[str] = None
    ip_address: Optional[str] = None
    packages: List[PackagePublicResponse]
    chap_id: Optional[str] = None
    chap_challenge: Optional[str] = None

class PortalPayRequest(BaseModel):
    phone_number: str = Field(..., description="Kenyan M-Pesa phone number")
    package_id: uuid.UUID = Field(..., description="Selected package UUID")
    mac_address: Optional[str] = Field(None, description="Client MAC address")
    router_identifier: Optional[str] = Field(None, description="Router identifier")

class PortalPayResponse(BaseModel):
    payment_id: uuid.UUID
    checkout_request_id: str
    status: str
    amount: float
    package_name: str
    customer_phone: str
    polling_url: str
    message: str

class PortalPaymentStatusResponse(BaseModel):
    payment_id: uuid.UUID
    checkout_request_id: str
    payment_status: str
    subscription_status: Optional[str] = None
    provisioning_status: Optional[str] = None
    mpesa_receipt: Optional[str] = None
    completed_at: Optional[datetime] = None
    message: str

class VoucherRedeemRequest(BaseModel):
    voucher_code: str = Field(..., description="Prepaid voucher PIN code")
    phone_number: str = Field(..., description="Customer phone number")
    mac_address: Optional[str] = Field(None, description="Client MAC address")
    router_identifier: Optional[str] = Field(None, description="Router identifier")

class VoucherRedeemResponse(BaseModel):
    success: bool
    voucher_code: str
    package_name: str
    duration: int
    duration_unit: str
    subscription_id: uuid.UUID
    provisioning_status: str
    message: str

class PortalReconnectRequest(BaseModel):
    phone_number: Optional[str] = Field(None, description="Customer phone number")
    mpesa_receipt: Optional[str] = Field(None, description="M-Pesa transaction reference")
    mac_address: Optional[str] = Field(None, description="Client MAC address")
    router_identifier: Optional[str] = Field(None, description="Router identifier")

class PortalReconnectResponse(BaseModel):
    reconnected: bool
    subscription_id: Optional[uuid.UUID] = None
    package_name: Optional[str] = None
    expires_at: Optional[datetime] = None
    provisioning_status: str
    message: str

class PortalStatusResponse(BaseModel):
    active: bool
    subscription_id: Optional[uuid.UUID] = None
    customer_phone: Optional[str] = None
    package_name: Optional[str] = None
    started_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    speed_limit: Optional[str] = None
    data_limit: int = 0
    data_used: int = 0
    provisioning_status: Optional[str] = None
    mac_address: Optional[str] = None
