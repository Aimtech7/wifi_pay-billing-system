import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.routeros.rest_client import RouterOSRestClient
from app.services.routeros.native_client import RouterOSNativeClient
from app.services.routeros.base import RouterOSException
from tests.simulated_routeros import SimulatedRouterOS

@pytest.mark.asyncio
async def test_routeros_rest_client_operations():
    sim = SimulatedRouterOS("Test-REST-Router")
    client = RouterOSRestClient(host="192.168.88.1", port=443, username="admin", password="password")

    # Mock httpx.AsyncClient.request to route to SimulatedRouterOS
    async def mock_request(method, url, json=None, params=None):
        url_str = str(url)
        if "system/identity" in url_str:
            return httpx.Response(200, json=[sim.get_identity()])
        elif "system/resource" in url_str:
            return httpx.Response(200, json=[sim.get_resource()])
        elif "ip/hotspot/user/profile" in url_str:
            if method == "GET":
                return httpx.Response(200, json=list(sim.profiles.values()))
            elif method in ("PUT", "PATCH"):
                name = (json or {}).get("name", "profile1")
                prof = sim.add_profile(name, (json or {}).get("rate-limit"))
                return httpx.Response(200, json=prof)
        elif "ip/hotspot/user" in url_str:
            if method == "GET":
                return httpx.Response(200, json=list(sim.users.values()))
            elif method in ("PUT", "PATCH"):
                name = (json or {}).get("name")
                user = sim.add_user(name, (json or {}).get("password", ""), (json or {}).get("profile", "default"))
                return httpx.Response(200, json=user)
            elif method == "DELETE":
                return httpx.Response(204)
        elif "ip/hotspot/active" in url_str:
            if method == "GET":
                return httpx.Response(200, json=list(sim.active_sessions.values()))
            elif method == "DELETE":
                return httpx.Response(204)
        return httpx.Response(404)

    client._client = MagicMock()
    client._client.request = AsyncMock(side_effect=mock_request)

    # 1. Connect / Identity
    identity = await client.get_system_identity()
    assert identity["name"] == "Test-REST-Router"

    # 2. Resource
    resource = await client.get_system_resource()
    assert resource["version"] == "7.15.2"

    # 3. Create User Profile
    profile = await client.ensure_hotspot_profile("24H-10M", rate_limit="10M/10M")
    assert profile["name"] == "24H-10M"

    # 4. Create User
    user = await client.create_hotspot_user("254712345678", "pass123", "24H-10M")
    assert user["name"] == "254712345678"

    # 5. Remove User
    removed = await client.remove_hotspot_user("*1")
    assert removed is True


@pytest.mark.asyncio
async def test_routeros_rest_client_error_handling():
    client = RouterOSRestClient(host="192.168.88.1", port=443, username="admin", password="wrong_password")

    # 1. Test 401 Auth Failed Exception
    client._client = MagicMock()
    client._client.request = AsyncMock(return_value=httpx.Response(401))
    with pytest.raises(RouterOSException) as exc1:
        await client.get_system_identity()
    assert exc1.value.code == "AUTH_FAILED"

    # 2. Test 500 Server Error Exception
    client._client.request = AsyncMock(return_value=httpx.Response(500, text="Internal Server Error"))
    with pytest.raises(RouterOSException) as exc2:
        await client.get_system_resource()
    assert exc2.value.code == "API_ERROR"

    # 3. Test Timeout Exception
    client._client.request = AsyncMock(side_effect=httpx.TimeoutException("Read timeout"))
    with pytest.raises(RouterOSException) as exc3:
        await client.get_hotspot_users()
    assert exc3.value.code == "TIMEOUT"



@pytest.mark.asyncio
async def test_routeros_native_client_mock():
    sim = SimulatedRouterOS("Test-Native-Router")
    client = RouterOSNativeClient(host="192.168.88.1", port=8728, username="admin", password="password")

    # Mock _send_sentence to simulate binary protocol response
    async def mock_send_sentence(sentence):
        cmd = sentence[0]
        if cmd == "/login":
            return [["!done"]]
        elif cmd == "/system/identity/print":
            return [["!re", "=name=Test-Native-Router"], ["!done"]]
        elif cmd == "/system/resource/print":
            return [["!re", "=version=7.15.2", "=cpu-load=5", "=uptime=5d"], ["!done"]]
        elif cmd == "/ip/hotspot/user/profile/print":
            return [["!re", "=.id=*1", "=name=default"], ["!done"]]
        elif cmd in ("/ip/hotspot/user/profile/add", "/ip/hotspot/user/profile/set"):
            return [["!done"]]
        elif cmd == "/ip/hotspot/user/print":
            return [["!done"]]
        elif cmd in ("/ip/hotspot/user/add", "/ip/hotspot/user/set"):
            return [["!done"]]
        elif cmd == "/ip/hotspot/active/print":
            return [["!re", "=.id=*1", "=user=254712345678", "=mac-address=AA:BB:CC:11:22:33"], ["!done"]]
        elif cmd == "/ip/hotspot/active/remove":
            return [["!done"]]
        return [["!done"]]

    client._send_sentence = AsyncMock(side_effect=mock_send_sentence)
    client._writer = MagicMock()
    client._reader = MagicMock()

    # Test Native operations
    ident = await client.get_system_identity()
    assert ident["name"] == "Test-Native-Router"

    res = await client.get_system_resource()
    assert res["version"] == "7.15.2"

    u = await client.create_hotspot_user("254712345678", "pass123", "default")
    assert u["name"] == "254712345678"

    active = await client.get_active_sessions()
    assert len(active) == 1
    assert active[0]["user"] == "254712345678"
