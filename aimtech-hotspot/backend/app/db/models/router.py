import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Integer, Boolean, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class Router(Base):
    __tablename__ = "routers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    router_identifier: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    host: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # IP or VPN Tunnel Host
    port: Mapped[int] = mapped_column(Integer, default=8728, nullable=False)  # API Port
    status: Mapped[str] = mapped_column(String(20), default="OFFLINE", nullable=False)  # ONLINE, OFFLINE
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    sessions: Mapped[List["UserSession"]] = relationship("UserSession", back_populates="router")
    subscriptions: Mapped[List["Subscription"]] = relationship("Subscription", back_populates="router")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="router")

__table_args__ = (
    Index("idx_routers_identifier", Router.router_identifier),
)
