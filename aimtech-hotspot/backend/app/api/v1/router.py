from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.packages import router as packages_router
from app.api.v1.customers import router as customers_router
from app.api.v1.payments import router as payments_router
from app.api.v1.sessions import router as sessions_router
from app.api.v1.vouchers import router as vouchers_router
from app.api.v1.routers import router as routers_router
from app.api.v1.reports import router as reports_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(health_router, tags=["Health Checks"])
api_v1_router.include_router(auth_router, prefix="/auth", tags=["Admin Authentication"])
api_v1_router.include_router(packages_router, prefix="/packages", tags=["Hotspot Packages"])
api_v1_router.include_router(customers_router, prefix="/customers", tags=["Customers"])
api_v1_router.include_router(payments_router, prefix="/payments", tags=["Payments & STK Push"])
api_v1_router.include_router(sessions_router, prefix="/sessions", tags=["Hotspot Sessions"])
api_v1_router.include_router(vouchers_router, prefix="/vouchers", tags=["Vouchers"])
api_v1_router.include_router(routers_router, prefix="/routers", tags=["MikroTik Routers"])
api_v1_router.include_router(reports_router, prefix="/reports", tags=["Analytics & Reports"])
