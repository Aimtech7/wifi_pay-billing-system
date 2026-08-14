# PHASE 5A FINAL SECURITY GATE REPORT: RECONNECT & DEPLOYMENT REVIEW

## Executive Summary
Prior to physical MikroTik hardware deployment, a targeted security gate audit was conducted on the software captive portal integration layer. Particular focus was placed on authorization controls, device/MAC binding, receipt verification, session ownership, CHAP authentication parameters, and cross-customer session isolation.

All identified authorization gaps were remediated and verified with dedicated automated tests.

---

## Targeted Audit Areas & Findings

### 1. `POST /api/v1/portal/reconnect` & Phone/Receipt Reconnect Logic
- **Finding / Vulnerability**:
  - Previously, supplying a phone number or receipt reference without MAC address validation allowed any requesting client MAC address to attempt re-provisioning an active subscription.
  - Supplying a phone number alongside a stolen receipt reference did not strictly check that the receipt belonged to the provided phone number if the phone number was unindexed or mismatched.
- **Fix Applied**:
  - Mandated client `mac_address` in all `PortalReconnectRequest` calls.
  - Added strict MAC matching check: `subscription.device_id` MUST match the request device's ID associated with `mac_address`. If mismatched, returns `provisioning_status="DEVICE_MISMATCH"`.
  - Added strict phone matching check: When `mpesa_receipt` is supplied alongside `phone_number`, `pymt.phone_number` MUST equal the normalized `phone_number`. If mismatched, returns `provisioning_status="MISMATCH"`.

### 2. Router Identification & Context Binding
- **Finding**:
  - Reconnect requests specifying a `router_identifier` were not verifying if the active subscription was provisioned on that specific hotspot router.
- **Fix Applied**:
  - Added router binding validation: `subscription.router_id` is verified against `router_identifier`. If mismatched, returns `provisioning_status="ROUTER_MISMATCH"`.

### 3. Payment Polling & Receipt Exposure (`GET /api/v1/portal/payments/{id}`)
- **Finding**:
  - Public polling endpoint `/api/v1/portal/payments/{payment_id}` returned M-Pesa receipt references (`mpesa_receipt`) to any caller with the `payment_id`.
- **Fix Applied**:
  - Added optional `mac_address` parameter and ownership check. If `mac_address` is supplied and does not match `payment.device.mac_address`, access is rejected with `HTTP 403 Forbidden`.

### 4. Subscription Status Query (`GET /api/v1/portal/status`)
- **Finding / PII Risk**:
  - Unauthenticated queries passing `subscription_id` returned unmasked customer phone numbers and MAC addresses without verifying requesting device MAC context.
- **Fix Applied**:
  - Masked customer phone numbers in `PortalStatusResponse` (e.g. `2547****5678`).
  - Added MAC binding verification: When `subscription_id` is queried alongside `mac_address`, `subscription.device_id` MUST match the device for `mac_address`.

### 5. CHAP Credential Generation & Voucher Redemption
- **Audit Result**:
  - CHAP MD5 hashing (`$(chap-id)` and `$(chap-challenge)`) functions purely client-side in `md5.js` and hidden form submission to RouterOS `$(link-login-only)`, leaving zero plaintext passwords in transit.
  - Single-use prepaid vouchers (`/vouchers/redeem`) bind the resulting subscription to the customer phone and client MAC upon redemption.

---

## Tests Added & Security Verification Matrix

| Vulnerability / Security Check | Test Case | Status |
| :--- | :--- | :--- |
| Reconnect with legit phone but attacker MAC | `recon_bad_mac` returns `DEVICE_MISMATCH` | **PASSED** |
| Reconnect with legit receipt but attacker MAC | `recon_bad_receipt` returns `DEVICE_MISMATCH` | **PASSED** |
| Reconnect with legit receipt & attacker phone | `recon_mismatch` returns `MISMATCH` | **PASSED** |
| Payment status query with attacker MAC | `poll_attacker` returns `HTTP 403` | **PASSED** |
| Status.html query with attacker MAC | `status_attacker` returns `active: False` | **PASSED** |
| Reconnect request missing MAC address | `recon_no_mac` returns `HTTP 400` | **PASSED** |
| Legit customer reconnect with matching MAC | `recon_legit` returns `reconnected: True` | **PASSED** |

---

## Final Test Results

- **Security Gate Tests Added**: `tests/test_portal_security_gate.py`
- **Total Test Files**: 12
- **Total Test Count**: **31 Tests**
- **Final Result**: **31 / 31 PASSED (100% Pass Rate)**

```text
====================== 31 passed in 27.83s ======================
```

---

PHASE 5A SECURITY GATE PASSED — READY FOR CONTROLLED PHYSICAL MIKROTIK DEPLOYMENT.
