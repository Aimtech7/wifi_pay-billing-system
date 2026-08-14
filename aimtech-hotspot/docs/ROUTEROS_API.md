# RouterOS API Specifications & Operations

## Endpoint Mapping

The `RouterOSRestClient` maps high-level provisioning and health operations directly to RouterOS v7 REST endpoints:

| Domain | Action | RouterOS REST Endpoint | HTTP Method |
| :--- | :--- | :--- | :--- |
| **Hotspot User** | Create / Update | `/rest/ip/hotspot/user` | `PUT` / `POST` |
| **Hotspot User** | Get User By Name | `/rest/ip/hotspot/user?name=<name>` | `GET` |
| **Hotspot User** | Delete User | `/rest/ip/hotspot/user/<.id>` | `DELETE` |
| **Hotspot Profile** | Ensure / Create | `/rest/ip/hotspot/user/profile` | `PUT` / `POST` |
| **Active Session** | List Active | `/rest/ip/hotspot/active` | `GET` |
| **Active Session** | Disconnect | `/rest/ip/hotspot/active/<.id>` | `DELETE` |
| **System Resource** | Health & Metrics | `/rest/system/resource` | `GET` |
| **System Identity** | Connection Test | `/rest/system/identity` | `GET` |

---

## Authentication & Headers

- **Authentication**: HTTP Basic Authentication (`Authorization: Basic <base64(username:password)>`).
- **Content-Type**: `application/json`.
- **TLS Version**: Required TLS 1.2 or higher over HTTPS (Port 443).
