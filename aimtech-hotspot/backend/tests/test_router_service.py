import pytest
from app.services.router_service import MockRouterService

@pytest.mark.asyncio
async def test_mock_router_service_lifecycle():
    mock_router = MockRouterService()
    
    # 1. Activate User MAC
    activated = await mock_router.activate_user(
        router_id="TEST-ROUTER-001",
        mac_address="AA:BB:CC:DD:EE:FF",
        profile="24HOUR_UNLIMITED"
    )
    assert activated is True

    # 2. Get Active Sessions
    sessions = await mock_router.get_active_users("TEST-ROUTER-001")
    assert len(sessions) == 1
    assert sessions[0]["mac_address"] == "AA:BB:CC:DD:EE:FF"

    # 3. Disconnect User
    disconnected = await mock_router.disconnect_user("TEST-ROUTER-001", "AA:BB:CC:DD:EE:FF")
    assert disconnected is True

    # 4. Verify Active Sessions Empty
    sessions_after = await mock_router.get_active_users("TEST-ROUTER-001")
    assert len(sessions_after) == 0
