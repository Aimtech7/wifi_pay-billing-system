import asyncio
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import AsyncSessionLocal, engine
from app.db.base import Base
from app.db.models.admin_user import AdminUser, AdminRole
from app.db.models.package import Package
from app.db.models.router import Router
from app.db.models.customer import Customer
from app.core.security import get_password_hash
from app.core.logging import logger

async def seed_data():
    """Seed initial development data into the database."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # 1. Seed Admin User
        stmt = select(AdminUser).where(AdminUser.email == "admin@localhost")
        res = await db.execute(stmt)
        if not res.scalar_one_or_none():
            admin = AdminUser(
                email="admin@localhost",
                username="admin",
                full_name="System Administrator",
                password_hash=get_password_hash("Admin@123456!"),
                role=AdminRole.SUPER_ADMIN,
                is_active=True
            )
            db.add(admin)
            logger.info("[SEED] Created default admin: admin@localhost / Admin@123456!")

        # 2. Seed Mock Router
        stmt_rtr = select(Router).where(Router.router_identifier == "TEST-ROUTER-001")
        res_rtr = await db.execute(stmt_rtr)
        if not res_rtr.scalar_one_or_none():
            router = Router(
                name="Primary Mock Router",
                router_identifier="TEST-ROUTER-001",
                location="Main HQ Office",
                host="10.66.148.49",
                port=8728,
                status="ONLINE",
                is_active=True
            )
            db.add(router)
            logger.info("[SEED] Created mock router: TEST-ROUTER-001")

        # 3. Seed Hotspot Packages
        packages = [
            {"name": "1HOUR_UNLIMITED", "description": "1 Hour Unlimited Access", "price": 10.00, "duration": 1, "duration_unit": "HOURS", "sort_order": 1},
            {"name": "6HOUR_UNLIMITED", "description": "6 Hours Unlimited Access", "price": 25.00, "duration": 6, "duration_unit": "HOURS", "sort_order": 2},
            {"name": "12HOUR_UNLIMITED", "description": "12 Hours Unlimited Access", "price": 40.00, "duration": 12, "duration_unit": "HOURS", "sort_order": 3},
            {"name": "24HOUR_UNLIMITED", "description": "24 Hours Unlimited Access", "price": 50.00, "duration": 24, "duration_unit": "HOURS", "sort_order": 4},
        ]

        for pkg_data in packages:
            stmt_p = select(Package).where(Package.name == pkg_data["name"])
            res_p = await db.execute(stmt_p)
            if not res_p.scalar_one_or_none():
                pkg = Package(**pkg_data)
                db.add(pkg)
                logger.info(f"[SEED] Created package: {pkg_data['name']} ({pkg_data['price']} KES)")

        # 4. Seed Test Customer
        stmt_c = select(Customer).where(Customer.phone_number == "0712345678")
        res_c = await db.execute(stmt_c)
        if not res_c.scalar_one_or_none():
            customer = Customer(phone_number="0712345678", name="John Test")
            db.add(customer)
            logger.info("[SEED] Created test customer: 0712345678")

        await db.commit()
        logger.info("[SEED] Database seeding complete.")

if __name__ == "__main__":
    asyncio.run(seed_data())
