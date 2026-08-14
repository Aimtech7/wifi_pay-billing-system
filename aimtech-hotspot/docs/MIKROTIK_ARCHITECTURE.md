# MikroTik RouterOS Integration Architecture

## Architecture Diagram

```
+-----------------------------------------------------------------------------------+
|                            AIMTECH FastAPI Core Backend                           |
|                                                                                   |
|  +-----------------------+     +-----------------------+     +-----------------+  |
|  | Billing Service       |     | Expiration Engine     |     | Health Worker   |  |
|  +-----------+-----------+     +-----------+-----------+     +--------+--------+  |
|              |                             |                          |           |
|              +-----------------------------+--------------------------+           |
|                                            |                                      |
|                                            v                                      |
|                             +-----------------------------+                       |
|                             |    RouterService Factory    |                       |
|                             +--------------+--------------+                       |
|                                            |                                      |
|                                            v                                      |
|                             +-----------------------------+                       |
|                             |    MikroTikRouterService    |                       |
|                             +--------------+--------------+                       |
|                                            |                                      |
|                        +-------------------+-------------------+                  |
|                        |                                       |                  |
|                        v                                       v                  |
|          +--------------------------+            +--------------------------+     |
|          |   RouterOSRestClient     |            |   RouterOSNativeClient   |     |
|          |  (RouterOS v7 REST API)  |            |   (Binary API Socket)    |     |
|          +------------+-------------+            +------------+-------------+     |
+-----------------------|---------------------------------------|-------------------+
                        | (HTTPS REST / Port 443)               | (Socket / Port 8728)
                        v                                       v
         +---------------------------------------------------------------------+
         |                   Physical / Remote MikroTik Router                 |
         |                 (RB941-2nD hAP lite / RouterOS v7.15+)               |
         |                                                                     |
         |  /ip/hotspot/user   /ip/hotspot/user/profile   /ip/hotspot/active  |
         +---------------------------------------------------------------------+
```

## Layer Responsibilities

1. **RouterService Abstract Base Class**: Clean interface defining contract operations (`create_user`, `activate_user`, `deactivate_user`, `disconnect_user`, `get_active_users`, `get_router_health`, `test_connection`, `ensure_profile`).
2. **MockRouterService**: In-memory mock engine allowing full offline backend testing without physical router connectivity (`ROUTER_PROVIDER=mock`).
3. **MikroTikRouterService**: Production integration driver delegating to RouterOS REST/Native drivers based on router configuration protocol (`ROUTER_PROVIDER=mikrotik`).
4. **RouterOSRestClient**: Asynchronous HTTP client using `httpx.AsyncClient` targeting RouterOS v7 REST API endpoints.
5. **RouterOSNativeClient**: Asynchronous socket client using `asyncio` binary sentence streams for legacy RouterOS v6/v7 socket protocol.
6. **ProvisioningEngine**: Handles customer access provisioning, profile resolution, background retry queues for failure recovery, and router state reconciliation.
7. **RouterHealthService**: Manages periodic background health polling and authenticates incoming router push heartbeats.
