# API Contract Specification (Derived from WiFiPay Portal)

This document specifies the exact API contract required by the existing captive portal interface based on static source analysis of [`original.js`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js) and [`prices.json`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/prices.json).

---

## 1. Public Portal Endpoints

### 1.1 Fetch Router Packages (`FetchRouter`)
* **Source Location**: [`original.js:55`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js#L55) & [`original.js:922`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js#L922)
* **HTTP Method**: `GET`
* **URL**: `/index.php?_route=FetchRouter&router_id={router_id}` (optional `&tv=1`)
* **Request Query Parameters**:
  * `router_id` (string, required): Identifier of the MikroTik router.
  * `tv` (integer, optional): Set to `1` when fetching TV/Friend device packages.
* **Response Format**: `200 OK` JSON Array

```json
[
  {
    "id": 1,
    "name_plan": "1HOUR_UNLIMITED",
    "display_plan": "1 Hour Unlimited",
    "price": "10",
    "speedDisplay": "10 Mbps Ultra Speed",
    "duration": "1h",
    "bytes_limit": 0
  },
  {
    "id": 2,
    "name_plan": "24HOUR_UNLIMITED",
    "display_plan": "24 Hours Unlimited",
    "price": "50",
    "speedDisplay": "15 Mbps Ultra Speed",
    "duration": "24h",
    "bytes_limit": 0
  }
]
```

---

### 1.2 Initiate M-Pesa Payment (`wifipay2`)
* **Source Location**: [`original.js:271`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js#L271)
* **HTTP Method**: `POST`
* **URL**: `/index.php?_route=wifipay2` (configured via `lnmoapi1` in `prices.json`)
* **Content-Type**: `application/x-www-form-urlencoded`
* **Request Body Parameters**:
  * `mac` (string, required): Device MAC address (e.g. `AA:BB:CC:DD:EE:FF`).
  * `phone` (string, required): Customer phone number (`07XXXXXXXX`).
  * `amount` (string/number, required): Selected package price.
  * `plan` (string, required): Package identifier (`name_plan`).
  * `router` (string, required): Router ID.
  * `ip` (string, optional): Client local IP address.
  * `accoint1` (string, optional): Duplicate of MAC address.
  * `Bank` (string, optional): Payment channel selector.
  * `action` (string, optional): Additional parameters.
* **Response Format**: `200 OK` Plain Text
* **Response Content**: Raw M-Pesa `CheckoutRequestID` string (e.g. `ws_CO_14082026074512345678`).

---

### 1.3 Poll Payment Status (`stkPushQuery`)
* **Source Location**: [`original.js:327`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js#L327)
* **HTTP Method**: `POST`
* **URL**: `/index.php?_route=wifipay2` (configured via `lnmoapi` in `prices.json`)
* **Content-Type**: `application/x-www-form-urlencoded`
* **Request Body Parameters**:
  * `ref` (string, required): `CheckoutRequestID` returned from payment initiation.
  * `action` (string, required): Must equal `"stkPushQuery"`.
* **Response Format**: `200 OK` JSON Object

**Success Response (Payment Completed):**
```json
{
  "ResultCode": "0",
  "ResultDesc": "The service request has been processed successfully."
}
```

**Pending Response (Still Processing):**
```json
{
  "ResponseCode": "4002",
  "ResponseDescription": "Transaction is being processed"
}
```

**Failed Response (Cancelled by User):**
```json
{
  "ResultCode": "1032",
  "ResultDesc": "Request Cancelled by user."
}
```

---

### 1.4 Activate Prepaid Voucher (`activation_voucher`)
* **Source Location**: [`original.js:452`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js#L452)
* **HTTP Method**: `POST`
* **URL**: `/index.php?_route=wifipay` (configured via `lnmoapi3` in `prices.json`)
* **Content-Type**: `application/x-www-form-urlencoded`
* **Request Body Parameters**:
  * `mac` (string, required): Device MAC address.
  * `code` (string, required): Prepaid voucher PIN code.
  * `router` (string, required): Router ID.
  * `ip` (string, optional): Client IP address.
  * `action` (string, required): Must equal `"activation_voucher"`.
* **Response Format**: `200 OK` JSON Object

**Success Response:**
```json
{
  "authentic": 1,
  "message": "Voucher verified successfully."
}
```

**Failure Response:**
```json
{
  "authentic": 0,
  "message": "Voucher not verified. Please check and try again."
}
```

---

### 1.5 Reconnect Session (`reconnect`)
* **Source Location**: [`original.js:501`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/original.js#L501)
* **HTTP Method**: `POST`
* **URL**: `/index.php?_route=wifipay` (configured via `lnmoapi3` in `prices.json`)
* **Content-Type**: `application/x-www-form-urlencoded`
* **Request Body Parameters**:
  * `mac` (string, required): Device MAC address.
  * `mpesaReceiptNumber` (string, required): M-Pesa transaction reference code (e.g. `QJI5HNTXYZ`).
  * `router` (string, required): Router ID.
  * `ip` (string, optional): Client IP address.
  * `action` (string, required): Must equal `"reconnect"`.
* **Response Format**: `200 OK` JSON Object

**Success Response:**
```json
{
  "paid": 1,
  "message": "Payment verified successfully."
}
```

**Failure Response:**
```json
{
  "paid": 0,
  "error": "Payment not verified. Please try again or contact admin."
}
```

---

### 1.6 Fetch Advertisements (`FetchAdvertisement`)
* **Source Location**: [`login.html:844`](file:///f:/wifipay/wifipay%20-2025-ui%20-%20dark-TV/login.html#L844)
* **HTTP Method**: `GET`
* **URL**: `/index.php?_route=FetchAdvertisement/FetchAdvertisement&router_id={router_id}`
* **Response Format**: `200 OK` JSON Object

```json
{
  "is_active": true,
  "title": "Special Local Promotion"
}
```

---

## 2. Aimtech FastAPI Captive Portal API Contract (`/api/v1/portal/*`)

The new FastAPI backend replaces all legacy PHP routes (`_route=wifipay2`, `_route=wifipay`, etc.) with REST endpoints.

| Route | Method | Description |
| :--- | :--- | :--- |
| `/api/v1/portal/init` | `POST` | Portal initialization, router validation, dynamic package catalog |
| `/api/v1/portal/packages` | `GET` | Fetch active package catalog |
| `/api/v1/portal/pay` | `POST` | M-Pesa STK push initiation with server-side price validation |
| `/api/v1/portal/payments/{id}` | `GET` | Payment status & provisioning state polling |
| `/api/v1/portal/vouchers/redeem` | `POST` | Atomic prepaid voucher PIN redemption |
| `/api/v1/portal/reconnect` | `POST` | Active subscription reconnection |
| `/api/v1/portal/status` | `GET` | Connection status for `status.html` |

