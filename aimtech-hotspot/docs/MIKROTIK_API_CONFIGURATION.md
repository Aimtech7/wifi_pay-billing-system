# MIKROTIK ROUTEROS API & REST CONNECTIONS GUIDE

## Overview & Protocol Distinction
This guide clarifies the exact protocols, ports, security requirements, and authentication mechanisms for communicating with MikroTik RouterOS v7.

---

## Protocol & Port Specification

| Protocol | Service Name | Default Port | Transport | Encryption | Purpose in Aimtech System |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RouterOS Native API** | `api` | **8728** | TCP | Plaintext (Internal/VPN) | Primary socket API for user provisioning & rate limiting |
| **RouterOS API-SSL** | `api-ssl` | **8729** | TCP | TLS / SSL | Secure socket API for remote management |
| **RouterOS REST API** | `rest` / `www-ssl` | **443** (or **80**) | TCP | HTTPS / TLS | HTTP REST API introduced in RouterOS v7 |
| **WinBox** | `winbox` | **8291** | TCP | Proprietary | Administrative graphical management |
| **SSH** | `ssh` | **22** | TCP | SSH-2 | Secure command-line administration & SFTP uploads |
| **WireGuard** | `wireguard` | **51820** | UDP | Noise Protocol / Curve25519 | Site-to-site VPN connection between backend & router |

> [!WARNING]
> Do NOT confuse **RouterOS Native API** (port 8728) with **RouterOS REST API** (port 443/80).
> - Native API (port 8728) uses binary length-prefixed socket frames (`/ip/hotspot/user/add`).
> - REST API (port 443) uses standard HTTP REST endpoints with JSON payloads (`POST https://10.5.50.1/rest/ip/hotspot/user`).

---

## Dedicated Service Account & Permission Least-Privilege

To prevent root credential compromise, create a dedicated, restricted service group and user on RouterOS:

```routeros
# 1. Create restricted user group for Aimtech Backend
/user group add name=aimtech-api policy=api,read,write,test,password,!full,!sensitive

# 2. Create service user account
/user add name=aimtech_admin group=aimtech-api password="StrongServicePassword2026!" comment="Aimtech Backend Provisioning User"

# 3. Restrict API service access to management subnet / LAN IP only
/ip service set api address=10.5.50.0/24,10.0.0.0/8 disabled=no port=8728
/ip service set www-ssl address=10.5.50.0/24,10.0.0.0/8 disabled=no port=443
```
