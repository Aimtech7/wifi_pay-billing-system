import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class VoucherStatus:
    GENERATED = "GENERATED"
    ACTIVE = "ACTIVE"
    USED = "USED"
    EXPIRED = "EXPIRED"
    DISABLED = "DISABLED"

class Voucher(Base):
    __tablename__ = "vouchers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    package_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("packages.id"), nullable=False)
    batch_id: Mapped[Optional[str]] = mapped_column(String(50), index=True, nullable=True)
    created_by_admin_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("admin_users.id", ondelete="SET NULL"), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default=VoucherStatus.ACTIVE, index=True, nullable=False)
    assigned_customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    used_by_mac: Mapped[Optional[str]] = mapped_column(String(17), nullable=True)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    # Relationships
    package: Mapped["Package"] = relationship("Package", back_populates="vouchers")
    assigned_customer: Mapped[Optional["Customer"]] = relationship("Customer", back_populates="vouchers")
    created_by_admin: Mapped[Optional["AdminUser"]] = relationship("AdminUser")

__table_args__ = (
    Index("idx_vouchers_code_status", Voucher.code, Voucher.status),
    Index("idx_vouchers_batch_id", Voucher.batch_id),
)
