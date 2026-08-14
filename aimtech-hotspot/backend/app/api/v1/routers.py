import uuid
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.router import Router
from app.db.models.admin_user import AdminUser
from app.api.v1.auth import get_current_admin
from app.schemas.router import (
    RouterResponse,
    RouterCreate,
    RouterUpdate,
    RouterHealthResponse,
    RouterHeartbeatRequest,
    RouterSessionResponse
)
from app.services.router_health import RouterHealthService
from app.services.provisioning import ProvisioningEngine
from app.services.router_service import get_router_service

router = APIRouter()

@router.get("/", response_model=List[RouterResponse])
async def list_routers(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to list all registered MikroTik routers."""
    stmt = select(Router).order_by(Router.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

@router.post("/", response_model=RouterResponse, status_code=status.HTTP_201_CREATED)
async def create_router(
    router_in: RouterCreate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to register a new MikroTik router with encrypted credentials."""
    # Check for duplicate router_identifier
    exist_res = await db.execute(select(Router).where(Router.router_identifier == router_in.router_identifier))
    if exist_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Router identifier '{router_in.router_identifier}' already exists")

    data = router_in.model_dump(exclude={"api_password"})
    plain_password = router_in.api_password

    router_obj = Router(**data)
    if plain_password:
        router_obj.api_password = plain_password

    db.add(router_obj)
    await db.commit()
    await db.refresh(router_obj)
    return router_obj

@router.get("/{router_id}", response_model=RouterResponse)
async def get_router(
    router_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to fetch details of a specific router."""
    res = await db.execute(select(Router).where(Router.id == router_id))
    router_obj = res.scalar_one_or_none()
    if not router_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Router not found")
    return router_obj

@router.patch("/{router_id}", response_model=RouterResponse)
async def update_router(
    router_id: uuid.UUID,
    router_in: RouterUpdate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to update router configuration or rotate API credentials."""
    res = await db.execute(select(Router).where(Router.id == router_id))
    router_obj = res.scalar_one_or_none()
    if not router_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Router not found")

    update_data = router_in.model_dump(exclude_unset=True, exclude={"api_password"})
    for field, val in update_data.items():
        setattr(router_obj, field, val)

    if router_in.api_password is not None:
        router_obj.api_password = router_in.api_password

    await db.commit()
    await db.refresh(router_obj)
    return router_obj

@router.post("/{router_id}/test", response_model=Dict[str, Any])
async def test_router_connection(
    router_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to test connection and credentials for a specific router."""
    res = await db.execute(select(Router).where(Router.id == router_id))
    router_obj = res.scalar_one_or_none()
    if not router_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Router not found")

    router_service = get_router_service()
    result = await router_service.test_connection(router_obj)
    return result

@router.post("/{router_id}/enable", response_model=RouterResponse)
async def enable_router(
    router_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to enable a router."""
    res = await db.execute(select(Router).where(Router.id == router_id))
    router_obj = res.scalar_one_or_none()
    if not router_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Router not found")
    router_obj.is_active = True
    await db.commit()
    await db.refresh(router_obj)
    return router_obj

@router.post("/{router_id}/disable", response_model=RouterResponse)
async def disable_router(
    router_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to disable a router."""
    res = await db.execute(select(Router).where(Router.id == router_id))
    router_obj = res.scalar_one_or_none()
    if not router_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Router not found")
    router_obj.is_active = False
    await db.commit()
    await db.refresh(router_obj)
    return router_obj

@router.get("/{router_id}/health", response_model=RouterHealthResponse)
async def get_router_health(
    router_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to retrieve real-time health metrics for a router."""
    health_service = RouterHealthService(db)
    health = await health_service.check_router_health(router_id)
    if "error" in health:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=health["error"])
    return health

@router.get("/{router_id}/sessions", response_model=List[RouterSessionResponse])
async def get_router_sessions(
    router_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to fetch active connected HotSpot sessions on a router."""
    res = await db.execute(select(Router).where(Router.id == router_id))
    router_obj = res.scalar_one_or_none()
    if not router_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Router not found")

    router_service = get_router_service()
    sessions = await router_service.get_active_users(router_obj)
    return sessions

@router.post("/{router_id}/disconnect", response_model=Dict[str, Any])
async def disconnect_router_session(
    router_id: uuid.UUID,
    mac_address: Optional[str] = Body(None, embed=True),
    username: Optional[str] = Body(None, embed=True),
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to disconnect an active HotSpot session on a router."""
    res = await db.execute(select(Router).where(Router.id == router_id))
    router_obj = res.scalar_one_or_none()
    if not router_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Router not found")

    if not mac_address and not username:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Must provide either mac_address or username to disconnect")

    router_service = get_router_service()
    success = await router_service.disconnect_user(router_obj, mac_address=mac_address, username=username)
    return {"success": success, "disconnected_user": username or mac_address}

@router.post("/{router_id}/sync", response_model=Dict[str, Any])
async def sync_router_state(
    router_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Admin endpoint to reconcile database active subscriptions with router HotSpot state."""
    engine = ProvisioningEngine(db)
    result = await engine.reconcile_router_state(router_id)
    return result

@router.post("/heartbeat", response_model=Dict[str, Any])
async def router_heartbeat(
    req: RouterHeartbeatRequest,
    db: AsyncSession = Depends(get_db)
):
    """Router Heartbeat endpoint invoked securely by MikroTik routers."""
    health_service = RouterHealthService(db)
    res = await health_service.process_heartbeat(
        router_identifier=req.router_identifier,
        api_secret=req.api_secret,
        ros_version=req.ros_version,
        cpu_load=req.cpu_load,
        memory_usage=req.memory_usage,
        uptime=req.uptime,
        active_hotspot_users=req.active_hotspot_users
    )
    if not res.get("success"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=res.get("message", "Heartbeat rejected"))
    return res
