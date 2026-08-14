# Aimtech WiFiPay Walled Garden Requirements

Before a customer authenticates on the captive portal, MikroTik HotSpot restricts all IP traffic. To allow portal rendering, package loading, M-Pesa STK push initiation, and payment polling, the following destinations MUST be allowed in the RouterOS Walled Garden.

## Walled Garden Destinations

### 1. Aimtech Backend API
- **Domain / IP**: `api.aimtech.local` (or backend public IP)
- **Port**: `80` / `443`
- **Purpose**: Captive portal initialization, package fetching, payment initiation, polling, vouchers, reconnect.

### 2. Safaricom M-Pesa Daraja Callback / Webhook Gateway
- **Domain**: `api.safaricom.co.ke`, `sandbox.safaricom.co.ke`
- **Purpose**: Backend STK push dispatch (handled server-side by backend, but backend API endpoint must accept inbound webhook traffic).

### 3. Essential DNS & Local Assets
- **DNS Server IPs**: Router local DNS (`192.168.88.1` / `10.5.50.1`).
- **Local Static Assets**: All CSS, JS (`portal-config.js`, `portal.js`, `md5.js`), and images are served locally from MikroTik storage (`/flash/hotspot`).

## RouterOS Walled Garden Configuration Commands (Reference Only — Do NOT execute on physical router yet)

```routeros
/ip hotspot walled-garden
add dst-host=api.aimtech.local action=accept comment="Aimtech Backend API"

/ip hotspot walled-garden ip
add dst-address=10.66.148.0/24 action=accept comment="Aimtech Backend Network Subnet"
```
