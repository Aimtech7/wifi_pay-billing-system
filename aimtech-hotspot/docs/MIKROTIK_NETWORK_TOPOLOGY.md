# MIKROTIK hAP LITE NETWORK TOPOLOGY & SYSTEM ARCHITECTURE

## Physical & Logical Network Diagram

```text
               +-----------------------+
               |   INTERNET / ISP WAN  |
               +-----------------------+
                           |
                     (DHCP / Static)
                           v
               +-----------------------+
               |  ether1 (WAN Interface)|
               +-----------------------+
               |   MIKROTIK hAP lite   |
               | (RouterOS v7 - SMIPS) |
               |                       |
               | [bridge1] IP:10.5.50.1|
               |  +-- ether2..4 (LAN)  |
               |  +-- wlan1 (WiFi AP)  |
               |                       |
               | HotSpot: 10.5.50.0/24 |
               +-----------------------+
                 /                   \
   (HTTP/HTTPS) /                     \ (API / REST: 8728/443)
               v                       v
     +-------------------+    +----------------------+
     |  UNAUTHENTICATED  |    | AIMTECH FASTAPI      |
     |  HOTSPOT CLIENT   |--->| BACKEND (10.5.50.1)  |
     | (Captive Portal)  |    +----------------------+
     +-------------------+               |
               | (Payment Request)       | (M-Pesa STK API)
               v                         v
     +-----------------------------------------------+
     |            SAFARICOM M-PESA DARAJA            |
     +-----------------------------------------------+
```

---

## Interface & Subnet Specifications

| Interface | Role | IP Subnet / Address | DHCP Role | Description |
| :--- | :--- | :--- | :--- | :--- |
| `ether1` | WAN | Uplink ISP (DHCP / Static) | Client | Internet gateway interface |
| `ether2..4` | LAN | `10.5.50.0/24` | Server | Wired local network bridge member |
| `wlan1` | WiFi AP | `10.5.50.0/24` | Server | Wireless access point (SSID: `Aimtech_WiFi_Guest`) |
| `bridge1` | Bridge | `10.5.50.1/24` | Server | Combined LAN & WLAN bridge gateway |

---

## Service & Traffic Routing Rules

1. **Unauthenticated Client Default State**:
   - Client connects to `wlan1`, assigned IP via RouterOS DHCP Pool (`10.5.50.10 - 10.5.50.254`).
   - All HTTP/HTTPS port 80/443 traffic redirected to RouterOS Captive Portal served from `/flash/hotspot/login.html`.
2. **Walled Garden White-listing**:
   - Access allowed ONLY to Aimtech Backend (`10.5.50.1:8000`) and Safaricom M-Pesa Daraja IP ranges (`196.201.214.0/24`, `196.201.213.0/24`, `api.safaricom.co.ke`).
3. **Payment & Provisioning Access**:
   - Client browser initiates payment to Aimtech Backend via `/api/v1/portal/pay`.
   - Aimtech Backend communicates with Safaricom Daraja.
   - Upon payment confirmation, Aimtech Backend executes RouterOS API/REST commands to activate client MAC or user credentials on `10.5.50.1`.
4. **Authenticated State**:
   - RouterOS provisions IP/MAC into HotSpot active bindings with assigned user profile rate-limit (e.g. `15M/15M`). Full internet access granted.
