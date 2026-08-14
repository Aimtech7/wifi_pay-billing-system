import pytest
import pytest_asyncio
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.db.models.admin_user import AdminUser, AdminRole
from app.db.models.package import Package
from app.db.models.router import Router
from app.core.security import get_password_hash

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestingSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with TestingSessionLocal() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as c:
        yield c
    app.dependency_overrides.clear()

@pytest_asyncio.fixture(scope="function")
async def seed_test_db(db_session: AsyncSession):
    """Seed test package, admin, and router in isolated test database."""
    # Seed Admin
    admin = AdminUser(
        email="testadmin@aimtech.co",
        username="testadmin",
        password_hash=get_password_hash("TestPassword123!"),
        role=AdminRole.SUPER_ADMIN,
        is_active=True
    )
    db_session.add(admin)

    # Seed Package
    package = Package(
        name="24HOUR_UNLIMITED",
        description="24 Hour Unlimited Test Plan",
        price=50.00,
        currency="KES",
        duration=24,
        duration_unit="HOURS",
        speed_limit="15M/15M",
        data_limit=0,
        is_active=True
    )
    db_session.add(package)

    # Seed Router
    router = Router(
        name="Test Mock Router",
        router_identifier="TEST-ROUTER-001",
        location="Lab Environment",
        host="10.0.0.1",
        port=8728,
        status="ONLINE",
        is_active=True
    )
    db_session.add(router)

    await db_session.commit()
    await db_session.refresh(package)
    return {"admin": admin, "package": package, "router": router}
