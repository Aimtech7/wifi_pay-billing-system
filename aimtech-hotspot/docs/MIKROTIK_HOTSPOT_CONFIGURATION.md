# MIKROTIK hAP LITE HOTSPOT CONFIGURATION PLAN

## Configuration Overview
This plan specifies the target RouterOS HotSpot service parameters, IP address pools, profile limits, and walled garden rules for the Aimtech WiFiPay platform on MikroTik hAP lite hardware.

> [!NOTE]
> This is a declarative configuration document. No RouterOS commands are to be executed automatically.

---

## 1. Network & IP Address Definitions

- **Bridge Name**: `bridge1` (Members: `ether2`, `ether3`, `ether4`, `wlan1`)
- **Gateway IP Address**: `10.5.50.1/24`
- **DHCP IP Pool**: `10.5.50.10 - 10.5.50.254` (Name: `hs-pool-10.5.50.1`)
- **DNS Server**: `10.5.50.1`, `8.8.8.8`, `1.1.1.1`
- **HotSpot Domain Name**: `wifipay.aimtech.co`

---

## 2. HotSpot Server & Server Profile Settings

- **HotSpot Server Name**: `hs-aimtech-1`
- **Interface**: `bridge1`
- **Address Pool**: `hs-pool-10.5.50.1`
- **HTML Directory**: `flash/hotspot` (or `hotspot` depending on RouterOS v7 flash path)
- **Login Methods (`login-by`)**: `cookie,http-chap,http-pap,mac-cookie`
- **CHAP Authentication**: Enabled (`http-chap` using MD5 hash)
- **HTTP Cookie Lifetime**: `1d`
- **Idle Timeout**: `00:30:00` (30 minutes)
- **Keepalive Timeout**: `00:05:00` (5 minutes)

---

## 3. User Profile Definitions

| Profile Name | Rate Limit (Rx/Tx) | Shared Users | Session Timeout | Description |
| :--- | :--- | :--- | :--- | :--- |
| `AIM-DEFAULT` | `2M/2M` | 1 | `01:00:00` | Default fallback guest profile |
| `AIM-1H-10M10M` | `10M/10M` | 1 | `01:00:00` | 1 Hour Unlimited Access |
| `AIM-6H-10M10M` | `10M/10M` | 1 | `06:00:00` | 6 Hours Unlimited Access |
| `AIM-12H-15M15M` | `15M/15M` | 1 | `12:00:00` | 12 Hours Unlimited Access |
| `AIM-24H-15M15M` | `15M/15M` | 1 | `24:00:00` | 24 Hours Unlimited Access |

---

## 4. Walled Garden Rules (Unauthenticated Access)

```routeros
# Aimtech Backend API Access
/ip hotspot walled-garden add dst-host=10.5.50.1 dst-port=8000 action=allow comment="Aimtech Backend API"

# Safaricom M-Pesa Daraja Gateway Domains & IP Subnets
/ip hotspot walled-garden ip add dst-address=196.201.214.0/24 action=accept comment="M-Pesa Daraja Production 1"
/ip hotspot walled-garden ip add dst-address=196.201.213.0/24 action=accept comment="M-Pesa Daraja Production 2"
/ip hotspot walled-garden add dst-host=api.safaricom.co.ke action=allow comment="M-Pesa API Domain"
/ip hotspot walled-garden add dst-host=sandbox.safaricom.co.ke action=allow comment="M-Pesa Sandbox Domain"

# Port 80 HTTP Portal Redirection
/ip hotspot walled-garden add dst-host=wifipay.aimtech.co action=allow comment="Hotspot Portal DNS"
```
