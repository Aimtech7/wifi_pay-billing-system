# Aimtech Captive Portal API Specification

Public unauthenticated API endpoints supporting the captive portal lifecycle (`/api/v1/portal`).

## Endpoints Summary

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/portal/init` | Portal initialization & dynamic package list |
| `GET` | `/api/v1/portal/packages` | Active package catalog |
| `POST` | `/api/v1/portal/pay` | M-Pesa STK push initiation |
| `GET` | `/api/v1/portal/payments/{id}` | Payment & provisioning status polling |
| `POST` | `/api/v1/portal/vouchers/redeem` | Prepaid voucher PIN redemption |
| `POST` | `/api/v1/portal/reconnect` | Active subscription reconnection |
| `GET` | `/api/v1/portal/status` | Connection status for `status.html` |

---

### 1. `POST /api/v1/portal/init`
**Request**:
```json
{
  "router_identifier": "RTR-KITALE-001",
  "mac_address": "AA:BB:CC:11:22:33",
  "ip_address": "10.5.50.2",
  "chap_id": "\x01",
  "chap_challenge": "\x02..."
}
```
**Response (200 OK)**:
```json
{
  "router_identifier": "RTR-KITALE-001",
  "router_name": "Kitale Main hAP lite",
  "packages": [
    {
      "id": "11111111-1111-1111-1111-111111111111",
      "name": "24 Hours Unlimited",
      "price": 50.0,
      "currency": "KES",
      "duration": 24,
      "duration_unit": "HOURS",
      "speed_limit": "10M/10M"
    }
  ]
}
```

---

### 2. `POST /api/v1/portal/pay`
**Request**:
```json
{
  "phone_number": "0712345678",
  "package_id": "11111111-1111-1111-1111-111111111111",
  "mac_address": "AA:BB:CC:11:22:33",
  "router_identifier": "RTR-KITALE-001"
}
```
**Response (201 Created)**:
```json
{
  "payment_id": "22222222-2222-2222-2222-222222222222",
  "checkout_request_id": "ws_CO_14082026_001",
  "status": "PENDING",
  "amount": 50.0,
  "package_name": "24 Hours Unlimited",
  "customer_phone": "254712345678",
  "polling_url": "/api/v1/portal/payments/22222222-2222-2222-2222-222222222222",
  "message": "M-Pesa STK Push initiated successfully."
}
```
