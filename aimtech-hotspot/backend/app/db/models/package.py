import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Numeric, Integer, BigInteger, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class Package(Base):
    __tablename__ = "packages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="KES", nullable=False)
    duration: Mapped[int] = mapped_column(Integer, nullable=False)  # Duration value
    duration_unit: Mapped[str] = mapped_column(String(20), default="HOURS", nullable=False)  # MINUTES, HOURS, DAYS
    speed_limit: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # e.g. "10M/10M"
    data_limit: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # 0 = Unlimited, in MB/Bytes
    data_limit_unit: Mapped[str] = mapped_column(String(20), default="UNLIMITED", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    router_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("routers.id", ondelete="SET NULL"), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    router: Mapped[Optional["Router"]] = relationship("Router")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="package")
    subscriptions: Mapped[List["Subscription"]] = relationship("Subscription", back_populates="package")
    vouchers: Mapped[List["Voucher"]] = relationship("Voucher", back_populates="package")
