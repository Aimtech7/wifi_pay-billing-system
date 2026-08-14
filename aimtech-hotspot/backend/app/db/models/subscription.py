import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, BigInteger, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class SubscriptionStatus:
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    SUSPENDED = "SUSPENDED"
    COMPLETED = "COMPLETED"

class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    package_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("packages.id"), nullable=False)
    payment_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("payments.id", ondelete="SET NULL"), nullable=True)
    device_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    router_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("routers.id", ondelete="SET NULL"), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default=SubscriptionStatus.ACTIVE, index=True, nullable=False)
    provisioning_status: Mapped[str] = mapped_column(String(30), default="PROVISIONED", nullable=False)  # PROVISIONED, PROVISIONING_PENDING, PROVISIONING_FAILED

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    data_limit: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # 0 = unlimited
    data_used: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="subscriptions")
    package: Mapped["Package"] = relationship("Package", back_populates="subscriptions")
    payment: Mapped[Optional["Payment"]] = relationship("Payment", back_populates="subscription")
    device: Mapped[Optional["Device"]] = relationship("Device", back_populates="subscriptions")
    router: Mapped[Optional["Router"]] = relationship("Router", back_populates="subscriptions")
    sessions: Mapped[List["UserSession"]] = relationship("UserSession", back_populates="subscription")

__table_args__ = (
    Index("idx_subscriptions_expires", Subscription.expires_at),
    Index("idx_subscriptions_customer_status", Subscription.customer_id, Subscription.status),
)
