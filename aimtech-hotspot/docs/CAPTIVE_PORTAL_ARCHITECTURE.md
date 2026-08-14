# Aimtech WiFiPay Captive Portal Architecture

## Overview
The Aimtech WiFiPay Captive Portal is an independent, high-performance customer access interface operating on MikroTik HotSpot routers. It replaces all dependencies on legacy third-party backends (`aimnex.wifipay.africa`) with a decoupled, REST-based architecture connecting to the Aimtech WiFiPay FastAPI Backend.

## Architectural Layers

```
                                  +-----------------------+
                                  |    CUSTOMER DEVICE    |
                                  +-----------+-----------+
                                              |
                                              v (HTTP / Captive Portal UI)
                                  +-----------+-----------+
                                  |   MIKROTIK HOTSPOT    |
                                  | (login.html / CHAP)   |
                                  +-----------+-----------+
                                              |
                                              v (REST API over Walled Garden)
                                  +-----------+-----------+
                                  |  AIMTECH FASTAPI API  |
                                  |   /api/v1/portal/*    |
                                  +-----+-----+-------+---+
                                        |     |       |
                 +----------------------+     |       +-----------------------+
                 |                            v                               |
                 v                   +--------+--------+                      v
        +--------+--------+          | SAFARICOM DARAJA|             +--------+--------+
        | POSTGRESQL DB   |          |  (STK Push API) |             | ROUTEROS ENGINE |
        +-----------------+          +-----------------+             +-----------------+
```

## Security Model & Decoupling

1. **Zero Client Secrets**: Client-side JavaScript (`portal-config.js`) contains only public configuration (`WIFIPAY_API_BASE_URL`, branding, support contact). No API secrets, credentials, or passkeys exist on the client.
2. **Server-Side Price Authority**: Package prices, durations, and speed limits are 100% backend-enforced. Browsers send only `package_id`.
3. **Multi-Factor Session Binding**: Access is bound across `Router Identifier + Device MAC + Customer Phone + Subscription`. MAC spoofing alone cannot impersonate another customer's active subscription.
