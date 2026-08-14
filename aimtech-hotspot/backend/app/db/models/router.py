import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Integer, Boolean, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.utils.crypto import encrypt_secret, decrypt_secret

class Router(Base):
    __tablename__ = "routers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    router_identifier: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    host: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # IP or Hostname
    port: Mapped[int] = mapped_column(Integer, default=8728, nullable=False)  # Native API or REST port

    # Management & API Connection
    management_ip: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    management_port: Mapped[int] = mapped_column(Integer, default=8728, nullable=False)
    api_protocol: Mapped[str] = mapped_column(String(20), default="REST", nullable=False)  # REST or NATIVE
    api_username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    encrypted_api_password: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    wireguard_ip: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    api_secret: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # For router heartbeat authentication

    # State & Metrics
    status: Mapped[str] = mapped_column(String(20), default="OFFLINE", nullable=False)  # ONLINE, OFFLINE
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ros_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    cpu_load: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    memory_usage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    uptime: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    total_hotspot_users: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    sessions: Mapped[List["UserSession"]] = relationship("UserSession", back_populates="router")
    subscriptions: Mapped[List["Subscription"]] = relationship("Subscription", back_populates="router")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="router")

    @property
    def api_password(self) -> Optional[str]:
        if self.encrypted_api_password:
            return decrypt_secret(self.encrypted_api_password)
        return None

    @api_password.setter
    def api_password(self, plain_text: Optional[str]) -> None:
        if plain_text:
            self.encrypted_api_password = encrypt_secret(plain_text)
        else:
            self.encrypted_api_password = None

__table_args__ = (
    Index("idx_routers_identifier", Router.router_identifier),
)
