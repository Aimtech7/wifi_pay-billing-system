import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Numeric, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    package_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("packages.id"), nullable=False)
    device_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    router_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("routers.id", ondelete="SET NULL"), nullable=True)
    
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="KES", nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", index=True, nullable=False)  # PENDING, SUCCESS, FAILED, CANCELLED, TIMEOUT
    provider: Mapped[str] = mapped_column(String(50), default="MPESA", nullable=False)  # MPESA, MOCK, VOUCHER
    provider_reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    checkout_request_id: Mapped[Optional[str]] = mapped_column(String(100), unique=True, index=True, nullable=True)
    transaction_reference: Mapped[Optional[str]] = mapped_column(String(100), unique=True, index=True, nullable=True)  # M-Pesa Receipt Number
    failure_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    customer: Mapped[Optional["Customer"]] = relationship("Customer", back_populates="payments")
    package: Mapped["Package"] = relationship("Package", back_populates="payments")
    device: Mapped[Optional["Device"]] = relationship("Device", back_populates="payments")
    router: Mapped[Optional["Router"]] = relationship("Router", back_populates="payments")
    subscription: Mapped[Optional["Subscription"]] = relationship("Subscription", back_populates="payment", uselist=False)

__table_args__ = (
    Index("idx_payments_checkout_req", Payment.checkout_request_id),
    Index("idx_payments_trans_ref", Payment.transaction_reference),
    Index("idx_payments_status_phone", Payment.status, Payment.phone_number),
)
