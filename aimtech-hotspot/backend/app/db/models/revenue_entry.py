import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Numeric, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class RevenueEntry(Base):
    __tablename__ = "revenue_entries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("payments.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    package_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("packages.id"), nullable=False)
    router_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("routers.id", ondelete="SET NULL"), nullable=True)

    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="KES", nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="HOTSPOT_PACKAGE", nullable=False)  # HOTSPOT_PACKAGE, VOUCHER_REDEMPTION
    recognized_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    # Relationships
    payment: Mapped["Payment"] = relationship("Payment", back_populates="revenue_entry")
    customer: Mapped[Optional["Customer"]] = relationship("Customer")
    package: Mapped["Package"] = relationship("Package")
    router: Mapped[Optional["Router"]] = relationship("Router")

__table_args__ = (
    Index("idx_revenue_recognized_at", RevenueEntry.recognized_at),
    Index("idx_revenue_router_date", RevenueEntry.router_id, RevenueEntry.recognized_at),
    Index("idx_revenue_package_date", RevenueEntry.package_id, RevenueEntry.recognized_at),
)
