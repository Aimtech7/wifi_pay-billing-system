# MikroTik hAP lite (RouterOS v7) Physical Installation Guide

## Executive Overview

This document provides step-by-step instructions for installing, configuring, and securing a physical MikroTik hAP lite router running RouterOS v7 to connect seamlessly with the **AIMTECH Hotspot Billing System**.

> [!IMPORTANT]
> **PHYSICAL SAFETY & ENVIRONMENT BOUNDARY**
> The automated backend software integration and test suite are **100% verified using simulated drivers**. Do not run these configuration scripts on production networks without inspecting management IP address assignments.

---

## 1. Physical Hardware Setup

1. **Power**: Connect the 5V micro-USB power adapter to the hAP lite.
2. **WAN Connection (ether1)**: Connect your upstream ISP router / Fiber ONT cable to **ether1 (Internet)**.
3. **LAN / Access Point Ports (ether2 - ether4 & wlan1)**: Port 2-4 and the built-in 2.4GHz Wi-Fi are bridged together for Hotspot user access.
4. **Management Access**: Connect a PC to **ether2** and use MikroTik WinBox (or web browser at `http://192.168.88.1`).

---

## 2. Recommended Network Topology

```
+-------------------+
|  Upstream ISP /   |
|   Fiber ONT Router|
+---------+---------+
          | WAN (DHCP Client / Static)
          v
+---------+---------+
| MikroTik hAP lite | (RouterOS v7.15+)
|  (RTR-KITALE-001) |
+----+---------+----+
     |         |
     | Hotspot | WireGuard Tunnel (10.66.0.x)
     v         v
+----+---------+----+
| Hotspot Clients   | <============ Encrypted REST API Management ============> +-------------------------+
| (192.168.88.0/24) |                                                           | AIMTECH Cloud Backend   |
+-------------------+                                                           +-------------------------+
```

---

## 3. RouterOS Configuration Requirements

### A. System Identity & Time Sync (NTP)
- **Identity**: Assign a unique router code matching the backend registration (e.g. `RTR-KITALE-001`).
- **NTP Client**: Enable SNTP client to sync clock with standard pools (`pool.ntp.org`) for valid audit timestamps and session accounting.

### B. RouterOS v7 REST API & SSL Configuration
- RouterOS v7 introduces native HTTPS REST API support.
- Enable REST service:
  ```routeros
  /ip service set rest port=443 disabled=no tls-version=only-1.2
  ```
- Create dedicated service user (`aimtech_admin`) with restricted group rights (`api`, `read`, `write`, `reboot`).

### C. Hotspot Server Setup
- Create Hotspot Server on `bridge-hotspot` (ether2-ether4 + wlan1).
- Set Hotspot IP pool: `192.168.88.10-192.168.88.254`.
- Set DNS name: `hotspot.aimtech.co`.
- HTML Directory: `flash/hotspot` or `hotspot`.

### D. WireGuard Management Tunnel (Optional / Production Recommended)
- Create WireGuard interface `wg-aimtech` on port `51820`.
- Assign management IP address (e.g. `10.66.0.2/24`).
- Add AIMTECH Cloud Backend WireGuard peer to enable secure remote REST API orchestration through firewalls and CGNAT.

---

## 4. Quick Deployment Script

To execute rapid setup on a clean hAP lite router, download and run the RSC script provided at:
[`docs/scripts/mikrotik_hap_lite_setup.rsc`](file:///f:/wifipay/aimtech-hotspot/docs/scripts/mikrotik_hap_lite_setup.rsc)

Run in WinBox Terminal or SSH:
```routeros
/import file-name=mikrotik_hap_lite_setup.rsc
```
