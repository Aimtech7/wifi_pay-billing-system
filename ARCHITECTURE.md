# Target System Architecture Specification

## 1. Architectural Overview

The proposed platform is a modular, high-performance, independent MikroTik Hotspot Billing and Management System designed to fully replace third-party dependencies (`aimnex.wifipay.africa`).

```mermaid
graph TD
    Client[Customer Device] -->|1. Connects Wi-Fi| Hotspot[MikroTik HotSpot Router]
    Hotspot -->|2. Serves Portal| Portal[Captive Portal HTML/JS]
    Portal -->|3. Selects Package & Initiates Payment| API[FastAPI Billing Backend]
    API -->|4. Triggers STK Push| MPesa[Safaricom M-Pesa Daraja API]
    MPesa -->|5. Sends PIN Prompt| Phone[Customer Mobile Phone]
    MPesa -->|6. Payment Webhook| API
    API -->|7. Persists Transaction & Session| DB[(PostgreSQL Database)]
    API -->|8. Activates Session via REST/RADIUS| Hotspot
    Portal -->|9. Submits Login Form| Hotspot
    Hotspot -->|10. Internet Access Granted| Internet((Internet))
    
    AdminPanel[React Admin Dashboard] -->|Manage Routers, Plans, Users, Reports| API
```

---

## 2. Component Specifications

### 2.1 Backend Engine
* **Framework**: Python 3.11+ with FastAPI (Asynchronous execution for high-throughput HTTP requests).
* **ORM & Database**: SQLAlchemy 2.0 (AsyncIO) with Alembic for database schema migrations.
* **Database**: PostgreSQL 15+ (Relational engine with native JSONB and IP/MAC data types).
* **Caching & Task Queue**: Redis + Celery/ARQ for rate-limiting, STK push polling, and background session checks.
* **API Architecture**: OpenAPI / Swagger documented RESTful endpoints with OAuth2 / JWT administrative security.

### 2.2 MikroTik Integration Engine
* **Primary Control Channel**: RouterOS v7 REST API / Native API (`port 8728/8729` over WireGuard tunnel).
* **Secondary Control Channel (Scalability)**: Integrated FreeRADIUS server for AAA (Authentication, Authorization, Accounting) via RADIUS protocols.
* **Session Lifecycle**:
  * **Creation**: Backend provisions temporary or persistent credentials upon payment callback.
  * **Enforcement**: RouterOS Queue trees or HotSpot User Profiles handle download/upload speed caps.
  * **Expiration**: Automated background scheduler checks session expiry and issues RouterOS active user disconnect commands (`/ip/hotspot/active/remove`).

### 2.3 Safaricom M-Pesa Payment Engine
* **Daraja API Integration**:
  * **STK Push (LIPA NA M-PESA ONLINE)**: `POST /mpesa/stkpush/v1/processrequest`
  * **STK Query**: `POST /mpesa/stkpushquery/v1/query`
  * **C2B Webhooks**: Asynchronous callback handlers with idempotent transaction processing (`mpesa_receipt_number` deduplication).

### 2.4 Admin Portal
* **Tech Stack**: React 18, TypeScript, Vite, Tailwind CSS, TanStack Query (React Query).
* **Features**: Live revenue dashboard, real-time connected users monitor, router health tracker, package/pricing configurator, voucher generator & PDF export, transaction logs, admin RBAC.

### 2.5 Customer Captive Portal
* **Tech Stack**: Self-contained Vanilla JS (ES6+) + Tailwind CSS. Zero external CDN runtime dependencies.
* **Features**: Multi-tab interface (Packages, Voucher, Reconnect, TV/Friend), responsive modal dialogs, KENYA mobile number validation, CHAP authentication support, session countdown widget.

---

## 3. Database Schema (Entity-Relationship Blueprint)

```mermaid
erDiagram
    ROUTERS ||--o{ PACKAGES : "hosts"
    ROUTERS ||--o{ PAYMENTS : "processes"
    ROUTERS ||--o{ SESSIONS : "authorizes"
    PACKAGES ||--o{ PAYMENTS : "purchased_in"
    PACKAGES ||--o{ VOUCHERS : "creates"
    PAYMENTS ||--o| SESSIONS : "activates"

    ROUTERS {
        uuid id PK
        string router_id UK
        string name
        inet ip_address
        inet wireguard_ip
        string status
        datetime created_at
    }

    PACKAGES {
        uuid id PK
        uuid router_id FK
        string name_plan
        string display_plan
        numeric price
        integer duration_seconds
        bigint bytes_limit
        string rate_limit_up
        string rate_limit_down
        boolean is_active
    }

    PAYMENTS {
        uuid id PK
        string checkout_request_id UK
        string phone_number
        numeric amount
        string mpesa_receipt_number UK
        string status
        macaddr mac_address
        uuid package_id FK
        uuid router_id FK
        datetime created_at
    }

    VOUCHERS {
        uuid id PK
        string code UK
        uuid package_id FK
        boolean is_used
        macaddr used_by_mac
        datetime used_at
    }

    SESSIONS {
        uuid id PK
        macaddr mac_address
        inet ip_address
        string username
        uuid router_id FK
        datetime start_time
        datetime expires_at
        string status
    }
```

---

## 4. Security Architecture & Threat Mitigation

1. **Server-Side Price Enforcement**: Prices and plans are derived strictly from database primary keys (`package_id`), ignoring any price passed in client request bodies.
2. **Webhook Verification & Idempotency**: All M-Pesa callbacks are validated against Daraja security headers; duplicate receipt numbers are safely rejected.
3. **WireGuard Key Management**: Router VPN configurations use dedicated, ephemeral keypairs rotated regularly; access restricted via strict firewall rules.
4. **HTTPS & CORS Policy**: Strict Transport Security (HSTS) enforced across all API routes with restrictive CORS origins.
