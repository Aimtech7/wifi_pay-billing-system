# WiFiPay System Audit & Technical Analysis

## 1. Executive Summary

This document presents a comprehensive technical audit of the **WiFiPay MikroTik Captive Portal System** found in `wifipay -2025-ui - dark-TV` and associated repository assets. The goal of this audit is to analyze the existing architecture, map all internal and external dependencies, document payment and authentication workflows, identify security vulnerabilities, and propose a complete blueprint for an independently owned, self-hosted hotspot billing platform.

### Key Findings
* **Captive Portal Architecture**: The frontend is a static single-page web app using Tailwind CSS, jQuery, and custom vanilla JavaScript (`original.js` / `javascript.js`). It embeds MikroTik RouterOS HTML templating variables (e.g., `$(link-login-only)`, `$(mac)`, `$(ip)`).
* **Remote Backend Dependency**: The portal relies heavily on an external PHP backend hosted at `https://aimnex.wifipay.africa` (and `https://wifipaytill.pride.co.ke` fallback) for:
  1. Fetching package plans (`FetchRouter`).
  2. Initiating M-Pesa STK Push (`wifipay2`).
  3. Polling payment confirmation (`stkPushQuery`).
  4. Validating vouchers (`activation_voucher`).
  5. Handling user reconnections (`reconnect`).
  6. Fetching dynamic advertisements (`FetchAdvertisement`).
* **MikroTik RouterOS Integration**: Router-side authentication is executed client-side after backend confirmation by auto-submitting the MikroTik HotSpot login form (`action="$(link-login-only)"`) with user MAC address or voucher code.
* **Remote Management Tunnel**: The repository includes a WireGuard VPN client configuration (`wg0-client-wifipay.conf`) connecting to `64.227.31.176:57314`, granting the remote server network direct access to the local router.
* **Security Concerns**: Several high-risk vulnerabilities exist, including hard-coded WireGuard private keys, client-side trust of pricing and MAC addresses, unauthenticated HTTP requests, and lack of CSRF/rate-limiting protections.

---

## 2. Repository Structure

The workspace consists of 1 sub-directory and 5 root files:

```
f:/wifipay/
├── wg0-client-wifipay.conf           # WireGuard client VPN configuration (Contains active keys)
├── routeros-7.18-smips.npk           # RouterOS v7.18 main package binary (SMIPS arch)
├── wireless-7.18-smips.npk           # RouterOS v7.18 wireless package binary (SMIPS arch)
├── winbox64.exe                      # MikroTik GUI management executable
├── wifipay -2025-ui - dark-TV.zip    # Compressed backup of the captive portal UI
└── wifipay -2025-ui - dark-TV/       # Primary captive portal web application
    ├── login.html                    # Main captive portal landing page (Packages, Voucher, Reconnect, TV)
    ├── status.html                   # Session dashboard (Time left, Data balance, Bytes in/out, Logout)
    ├── alogin.html                   # Post-auth auto-login redirection page
    ├── logout.html                   # Logout confirmation & relogin page
    ├── rlogin.html                   # Hotspot HTTP 302 redirect handler
    ├── redirect.html                 # Hotspot auto-redirect page
    ├── error.html                    # Hotspot error notification page
    ├── expired.html                  # Account expiration notification page
    ├── radvert.html                  # Advertisement popup wrapper
    ├── prices.json                   # Local portal configuration & remote API URL mapping
    ├── quotes.json                   # Technology Q&A quotes dataset
    ├── javascript.js                 # Obfuscated production payment script
    ├── original.js                   # Full readable un-obfuscated JavaScript implementation class
    ├── md5.js                        # CHAP MD5 hashing implementation for MikroTik auth
    ├── swal.js                       # SweetAlert2 notification library
    ├── style.css                     # Legacy custom styles
    ├── bootstrap.min.css             # Bootstrap library styles
    ├── tailwind.config.js            # Tailwind CSS compiler configuration
    ├── package.json & lock           # Node dev dependencies (TailwindCSS v3.3.3)
    ├── Loading_2.gif & favicon.ico   # UI graphical assets
    ├── src/                          # Tailwind CSS source (`input.css`, `output.css`)
    └── dist/                         # Compiled CSS and static asset dist
```

---

## 3. Current Architecture

```
+-----------------------------------------------------------------------------------+
|                                  USER DEVICE                                      |
|  Connects to Wi-Fi -> Gets IP/MAC from MikroTik DHCP -> Redirected to login.html  |
+----------------------------------------+------------------------------------------+
                                         |
                                  HTTP / HTML POST
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                             MIKROTIK HOTSPOT ROUTER                               |
| - Serves captive portal files from flash storage (`login.html`, `prices.json`)    |
| - Replaces RouterOS variables: $(mac), $(ip), $(link-login-only), $(chap-id)      |
+----------------------------------------+------------------------------------------+
                                         |
                                    REST / AJAX
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                        REMOTE WIFIPAY BACKEND PLATFORM                            |
|                        (aimnex.wifipay.africa / pride.co.ke)                      |
| - `FetchRouter`: Delivers package pricing & quotas                                |
| - `wifipay2`: Triggers Safaricom Daraja M-Pesa STK Push                           |
| - `stkPushQuery`: Polls payment status from M-Pesa                                |
| - `activation_voucher`: Validates prepaid voucher PINs                            |
| - `reconnect`: Validates M-Pesa receipt codes for MAC binding                     |
+----------------------------------------+------------------------------------------+
                                         |
                                 VPN TUNNEL (WireGuard)
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                             REMOTE ROUTER MANAGEMENT                              |
| - Endpoint: `64.227.31.176:57314` -> Tunnel IP: `10.66.148.49/32`                 |
| - Backend communicates directly with MikroTik via API / SSH / RADIUS              |
+-----------------------------------------------------------------------------------+
```

---

## 4. Captive Portal Analysis

### Key HTML Templates & Variables

| File Name | Purpose | MikroTik Variables Used |
| :--- | :--- | :--- |
| [`login.html`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/login.html) | Primary user interface with 5 tabs: Packages, TV/Friends, Voucher, Reconnect, Express Login. | `$(link-login-only)`, `$(mac)`, `$(ip)`, `$(chap-id)`, `$(chap-challenge)`, `$(username)`, `$(link-orig)` |
| [`status.html`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/status.html) | Active session page displaying uptime, data, and time remaining. | `$(username)`, `$(session-time-left)`, `$(remain-bytes-total-nice)`, `$(bytes-in-nice)`, `$(bytes-out-nice)`, `$(uptime)` |
| [`alogin.html`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/alogin.html) | Auto-login status page showing refresh timers and status. | `$(refresh-timeout-secs)`, `$(link-orig)`, `$(link-logout)`, `$(username)`, `$(session-time-left)`, `$(remain-bytes-total-nice)` |
| [`logout.html`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/logout.html) | Logged-out confirmation page with link to log back in. | `$(link-login)`, `$(username)`, `$(error)` |
| [`rlogin.html`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/rlogin.html) | WISP Access Gateway HTTP 302 redirect handler. | `$(link-redirect)`, `$(hostname)` |
| [`redirect.html`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/redirect.html) | Instant meta-refresh redirect handler. | `$(link-redirect)` |

---

## 5. API Dependency Map

Every external HTTP call in the portal has been cataloged below:

| # | Endpoint URL | Method | Query / Body Params | Trigger / File | Purpose | Required for Auth? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `https://wifipaytill.pride.co.ke/index.php?_route=FetchRouter&router_id={id}` | GET | `router_id` | `original.js:55` | Fetches package list & pricing dynamically for the router. | YES (Fallbacks to default if failed) |
| 2 | `prices.json` (Local) | GET | None | `original.js:60` | Loads local config, API URLs, title, and router ID. | YES |
| 3 | `quotes.json` (Local) | GET | None | `original.js:84` | Displays randomized tech Q&A jokes on UI. | NO (Optional visual) |
| 4 | `{lnmoapi1}` (`https://aimnex.wifipay.africa/index.php?_route=wifipay2`) | POST | `mac`, `phone`, `amount`, `plan`, `router`, `ip`, `Bank`, `action` | `original.js:271` | Initiates M-Pesa STK Push request to customer phone. Returns `CheckoutRequestID`. | YES (for M-Pesa payment) |
| 5 | `{lnmoapi}` (`https://aimnex.wifipay.africa/index.php?_route=wifipay2`) | POST | `ref` (`CheckoutRequestID`), `action='stkPushQuery'` | `original.js:327` | Polls M-Pesa transaction status every 7 seconds (max 10 attempts). | YES |
| 6 | `{lnmoapi3}` (`https://aimnex.wifipay.africa/index.php?_route=wifipay`) | POST | `mac`, `code`, `router`, `ip`, `action='activation_voucher'` | `original.js:452` | Validates prepaid voucher PIN code. Returns `{authentic: 1}`. | YES (for Voucher tab) |
| 7 | `{lnmoapi3}` (`https://aimnex.wifipay.africa/index.php?_route=wifipay`) | POST | `mac`, `mpesaReceiptNumber`, `router`, `ip`, `action='reconnect'` | `original.js:501` | Validates past M-Pesa receipt code to bind user MAC and restore access. Returns `{paid: 1}`. | YES (for Reconnect tab) |
| 8 | `{lnmoapi4}` (`https://google.com`) | POST | None | `original.js:876` | Internet connectivity test before triggering final form submit. | NO |
| 9 | `{baseUrl}/index.php?_route=FetchAdvertisement/FetchAdvertisement&router_id={id}` | GET | `router_id` | `login.html:844` | Checks if active ad campaign exists for this router. | NO (Optional ad feature) |
| 10 | `{baseUrl}/index.php?_route=FetchAdvertisement/FetchImage&router_id={id}` | GET | `router_id` | `login.html:852` | Fetches banner image for active advertisement. | NO |

---

## 6. M-Pesa Payment Flow Analysis

### Detailed Step-by-Step Flow

1. **Package Selection**: Customer clicks a package card on `login.html`. The price and `name_plan` are extracted.
2. **Phone Input**: A modal dialog prompts for the M-Pesa phone number (`07XXXXXXXX` or `01XXXXXXXX`).
3. **STK Push Dispatch**: Client sends POST to `lnmoapi1` (`_route=wifipay2`) with `mac`, `ip`, `phone`, `amount`, `plan`, `router`.
4. **CheckoutRequestID Generation**: Remote backend initiates Safaricom Daraja API call and returns a raw string `CheckoutRequestID` to the browser.
5. **Polling (`stkPushQuery`)**: JavaScript starts a 7-second interval (up to 10 attempts / 70 seconds total), posting `{ref: checkoutRequestID, action: 'stkPushQuery'}` to `lnmoapi`.
6. **Payment Status Parsing**:
   * `ResultCode == 0`: Success! Remote backend creates user profile on router / database. Browser triggers `performLogin()`.
   * `ResultCode == 1032`: User cancelled STK prompt. Shows error on UI.
   * `ResultCode == 1037`: STK prompt timeout. Shows timeout error.
   * `ResponseCode == 4002`: Transaction still processing. Continue polling.
7. **Router Login Execution**: After 3 seconds, `performLogin()` auto-submits form `sendinlogin` targeting `$(link-login-only)` with `username` set to user MAC or receipt code.

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant Portal as Captive Portal (Browser)
    participant Router as MikroTik RouterOS
    participant Backend as Remote WiFiPay Backend
    participant MPesa as Safaricom M-Pesa Daraja

    Customer->>Portal: Select Package & Input Phone Number
    Portal->>Backend: POST /index.php?_route=wifipay2 (phone, amount, plan, mac, router)
    Backend->>MPesa: Initiate STK Push (API Request)
    MPesa-->>Customer: Display STK PIN Prompt on Mobile Phone
    Backend-->>Portal: Return CheckoutRequestID
    
    loop Every 7 Seconds (Max 10 Attempts)
        Portal->>Backend: POST /index.php?_route=wifipay2 (ref=CheckoutRequestID, action=stkPushQuery)
        Backend-->>Portal: Return ResultCode / ResponseCode
    end

    Customer->>MPesa: Enter M-Pesa PIN & Confirm
    MPesa-->>Backend: Asynchronous M-Pesa Callback (ResultCode 0)
    Backend->>Router: Create/Enable Hotspot User / MAC Bypass
    Portal->>Router: Auto-submit form to $(link-login-only)
    Router-->>Customer: Grant Full Internet Access
```

---

## 7. MikroTik HotSpot Integration Analysis

* **Variables Substituted by RouterOS**: `$(link-login-only)`, `$(mac)`, `$(ip)`, `$(chap-id)`, `$(chap-challenge)`, `$(username)`, `$(session-time-left)`, `$(remain-bytes-total-nice)`, `$(bytes-in-nice)`, `$(bytes-out-nice)`, `$(uptime)`.
* **Login Form Action**: `$(link-login-only)` (evaluates to `http://<router-ip>/login` or `http://wifipay.spot/login`).
* **Authentication Method**: Standard HTTP POST submission with CHAP MD5 password hashing fallback (`md5.js`).
* **Router-Side Operations**: Confirmed from source code analysis: The captive portal frontend does **NOT** issue direct RouterOS API or SSH commands. Router user creation, profile assignment, bandwidth queues, or IP binding updates are performed out-of-band by the **Remote Backend Platform**.

---

## 8. WireGuard Integration Audit

### Inspection of `wg0-client-wifipay.conf`

> [!WARNING]
> **SECRET FOUND**
> Location: `f:\wifipay\wg0-client-wifipay.conf`
> Type: WireGuard PrivateKey & PresharedKey
> Action: Must be revoked and regenerated before production deployment.

* **Tunnel Endpoint**: `64.227.31.176:57314` (Public DigitalOcean IP)
* **Client IP Address**: `10.66.148.49/32`
* **AllowedIPs**: `0.0.0.0/0, ::/0` (Routes all traffic through tunnel when active)
* **Role in System**: Establishes a secure L3 management tunnel between local MikroTik routers (located behind NAT/CGNAT) and the central remote backend server, enabling remote SSH/REST API control of router interfaces.

---

## 9. Configuration & Secrets Audit

```
┌─────────────────────────────────────────────────────────────────────────────┐
|                          CONFIGURATION & SECRETS AUDIT                       |
├──────────────────────────────────┬───────────────────────┬──────────────────┤
| Item                             | Location              | Classification   |
├──────────────────────────────────┼───────────────────────┼──────────────────┤
| API Base URLs (`aimnex.wifipay`) | `prices.json`         | Safe Config      |
| Router ID (`"router": "1"`)      | `prices.json`         | Database-Driven  |
| Wi-Fi Name (`"title"`)           | `prices.json`         | Database-Driven  |
| Developer Info (`pride tech`)    | `prices.json`         | Safe Config      |
| WireGuard PrivateKey             | `wg0-conf`            | CRITICAL SECRET  |
| WireGuard PresharedKey           | `wg0-conf`            | CRITICAL SECRET  |
| WireGuard Endpoint IP            | `wg0-conf`            | Sensitive Config |
| Package Pricing Structure        | Remote `FetchRouter`  | Database-Driven  |
└──────────────────────────────────┴───────────────────────┴──────────────────┘
```

---

## 10. Business Logic Summary

* **Packages**: Configured remotely per `router_id`. Contains `name_plan`, `display_plan`, `price`, `speedDisplay`.
* **Vouchers**: Single-use code verification via `activation_voucher` action.
* **Reconnection**: MAC address binding lookup against past M-Pesa transaction reference codes via `reconnect` action.
* **TV/Friend Purchases**: Purchase internet for remote MAC address (`tv-mac-input`) paid by a separate phone number.

---

## 11. Security Audit

> [!CAUTION]
> The following security vulnerabilities were discovered during static source analysis:

### 1. Client-Side Price & Package Trust
* **Severity**: HIGH
* **Evidence**: [`original.js:258-268`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js#L258-L268) sends client-supplied `amount` and `plan` directly in the STK push POST request.
* **Risk**: A user can alter JavaScript parameters in browser dev tools to send `amount: 1` for a 1,000 KSH package.
* **Fix**: The backend must strictly validate amounts against the database package price for `name_plan`.

### 2. Exposed WireGuard Secrets
* **Severity**: CRITICAL
* **Evidence**: [`wg0-client-wifipay.conf`](file:///f:/wifipay/wg0-client-wifipay.conf) contains unencrypted private & preshared keys.
* **Risk**: Unauthorized access to administrative VPN network.
* **Fix**: Revoke existing keypair; store secrets in environment variables or hardware key vaults.

### 3. Unauthenticated Administrative API Endpoints
* **Severity**: HIGH
* **Evidence**: Endpoints like `FetchRouter&router_id=1` require no auth header or API key.
* **Risk**: Competitors or malicious users can enumerate router IDs, client details, and revenue package structures.
* **Fix**: Implement HMAC request signing or JWT authentication headers for public API calls.

### 4. MAC Address Spoofing & Replay Risk
* **Severity**: MEDIUM
* **Evidence**: Reconnection relies solely on plain-text MAC address and M-Pesa receipt string.
* **Risk**: Users can clone MAC addresses of active devices to hijack sessions.
* **Fix**: Implement WPA2 Enterprise / 802.1X or cookie-session validation alongside MAC binding.

---

## 12. Current Limitations

1. Complete dependence on third-party infrastructure (`aimnex.wifipay.africa`).
2. Obfuscated production code (`javascript.js`) preventing auditability.
3. Lack of local fallback authentication if remote backend experiences downtime.
4. No native multi-tenant admin portal for network operators to monitor live revenue.

---

## 13. Required Backend Capabilities

To build an independent backend replacement, the new service must provide:
1. **Router Management Service**: Manage router credentials, locations, and status heartbeats.
2. **Package Management Engine**: CRUD operations for data/time/speed plans tied to router profiles.
3. **M-Pesa Gateway Integration**: Handle Daraja C2B/STK Push, query statuses, and process async webhooks.
4. **Voucher Generation & Validation Engine**: Batch-generate voucher PINs with expiration logic.
5. **MikroTik RouterOS Orchestrator**: Direct RouterOS REST API / RouterOS API client to manage active users and queues dynamically.

---

## 14. Proposed Backend API Contract

```
POST /api/v1/portal/init              - Load router config & available packages
POST /api/v1/payments/stk-push        - Initiate M-Pesa payment
POST /api/v1/payments/query           - Query STK payment status
POST /api/v1/payments/webhook         - Receive M-Pesa Daraja callback
POST /api/v1/vouchers/activate        - Validate and redeem voucher PIN
POST /api/v1/auth/reconnect           - Re-authenticate via transaction reference
POST /api/v1/router/heartbeat         - Router ping and active session reporter
```

---

## 15. Proposed Database Schema (PostgreSQL)

```sql
-- Core Database Architecture for Hotspot System

CREATE TABLE routers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    router_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    ip_address INET,
    api_port INT DEFAULT 8728,
    api_user VARCHAR(50),
    api_password_hash VARCHAR(255),
    wireguard_ip INET,
    status VARCHAR(20) DEFAULT 'offline',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE packages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    router_id UUID REFERENCES routers(id),
    name_plan VARCHAR(50) NOT NULL,
    display_plan VARCHAR(100) NOT NULL,
    price NUMERIC(10,2) NOT NULL,
    duration_seconds INT NOT NULL,
    bytes_limit BIGINT DEFAULT 0,
    rate_limit_up VARCHAR(20),
    rate_limit_down VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    merchant_request_id VARCHAR(100),
    checkout_request_id VARCHAR(100) UNIQUE,
    phone_number VARCHAR(15) NOT NULL,
    amount NUMERIC(10,2) NOT NULL,
    mpesa_receipt_number VARCHAR(50) UNIQUE,
    status VARCHAR(20) DEFAULT 'PENDING',
    mac_address MACADDR NOT NULL,
    ip_address INET,
    package_id UUID REFERENCES packages(id),
    router_id UUID REFERENCES routers(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE vouchers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(20) UNIQUE NOT NULL,
    package_id UUID REFERENCES packages(id),
    is_used BOOLEAN DEFAULT FALSE,
    used_by_mac MACADDR,
    used_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE active_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mac_address MACADDR NOT NULL,
    ip_address INET,
    username VARCHAR(50) NOT NULL,
    router_id UUID REFERENCES routers(id),
    package_id UUID REFERENCES packages(id),
    start_time TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    bytes_in BIGINT DEFAULT 0,
    bytes_out BIGINT DEFAULT 0,
    status VARCHAR(20) DEFAULT 'ACTIVE'
);
```

---

## 16. Proposed Admin Portal Blueprint

* **Tech Stack**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons.
* **Key Modules**:
  1. **Dashboard**: Real-time revenue analytics, active user counter, bandwidth graph.
  2. **Router Manager**: Status tracking, WireGuard IP mapping, connection check.
  3. **Packages & Pricing**: Visual editor for speeds, prices, and time limits.
  4. **Payments & Ledger**: Real-time M-Pesa transaction log with manual override refund/activation.
  5. **Voucher Printing**: Generator for PDF printable voucher scratch cards.
  6. **Live Sessions**: View connected devices, kick user option, reset bandwidth.

---

## 17. Proposed Customer Portal Blueprint

* **Tech Stack**: Modern HTML5, Vanilla JavaScript (or lightweight Preact), Tailwind CSS v3.
* **Improvements over legacy UI**:
  1. 100% self-contained asset bundle (no reliance on cdnjs).
  2. Strict client-side validation for Kenyan phone numbers (`07...`, `01...`, `254...`).
  3. Real-time countdown timer during M-Pesa STK push.
  4. Offline friendly status caching in LocalStorage.

---

## 18. Target Migration Architecture

```
+-----------------------------------------------------------------------------------+
|                            NEW TARGET SYSTEM ARCHITECTURE                         |
+-----------------------------------------------------------------------------------+

[MikroTik RouterOS] <---> [WireGuard VPN Tunnel] <---> [Our FastAPI Backend Server]
        |                                                        |
        | (Captive Portal HTML)                                  | (REST / Webhooks)
        v                                                        v
[Customer Browser] ------------ REST API ------------> [PostgreSQL + Redis]
                                                                 |
                                                                 | (Daraja API)
                                                                 v
                                                        [Safaricom M-Pesa]
```

---

## 19. Development Phases & Roadmap

* **PHASE 1 — System Audit & Repository Analysis** *(Completed)*
* **PHASE 2 — Backend Foundation (FastAPI + PostgreSQL Setup)**
* **PHASE 3 — Database & Billing Engine Implementation**
* **PHASE 4 — MikroTik RouterOS API Orchestration**
* **PHASE 5 — Safaricom M-Pesa Daraja Integration**
* **PHASE 6 — Customized Captive Portal UI Refactor**
* **PHASE 7 — Admin Portal Development (React + TypeScript)**
* **PHASE 8 — End-to-End Testing, Security Hardening & Deployment**

---

## 20. Risks and Mitigation Recommendations

| Identified Risk | Impact | Recommended Mitigation |
| :--- | :--- | :--- |
| M-Pesa Callback Delays / Network Dropouts | Customer pays but captive portal polling times out. | Implement auto-reconnection lookup on portal start using MAC address. |
| MikroTik Router API Failure | RouterOS REST API drops connection during high traffic. | Implement RADIUS server (FreeRADIUS) as the primary AAA protocol for scale. |
| MAC Address Spoofing | Unauthenticated users clone MAC addresses to hijack internet. | Enable ARP protection or Option 82 DHCP snooping on switch ports. |

---

## 21. Final Architecture Diagram

```
                     +-----------------------------------+
                     |       Safaricom M-Pesa Network    |
                     +-----------------+-----------------+
                                       ^
                                       | Daraja STK Push / Callbacks
                                       v
                     +-----------------+-----------------+
                     |    Independent FastAPI Backend    |
                     |   (Python 3.11 + PostgreSQL)      |
                     +--------+-----------------+--------+
                              |                 |
            REST API (HTTPS)  |                 | WireGuard Tunnel / MikroTik API
                              v                 v
                     +--------+--------+   +----+--------------------+
                     | Custom Portal   |   | MikroTik Hotspot Router |
                     | (Static HTML/JS)|   | (RouterOS v7.x Hardware)|
                     +-----------------+   +-------------------------+
```
