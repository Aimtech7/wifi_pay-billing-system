# Aimtech Hotspot - Database Schema & Design

## PostgreSQL Relational Schema Architecture

### Core Entities

1. **`admin_users`**: Administrative operators with role-based permissions (`SUPER_ADMIN`, `ADMIN`, `SUPPORT`, `ACCOUNTANT`). Password hashes stored using Passlib/Bcrypt.
2. **`customers`**: End-user accounts indexed by unique phone number.
3. **`devices`**: Client devices mapped to customers by MAC address (`macaddr` data type) and IP address.
4. **`packages`**: Data and time plans defined by bandwidth limits, download/upload speed limits, and pricing.
5. **`routers`**: MikroTik router inventory indexed by unique `router_identifier`.
6. **`payments`**: Idempotent financial transaction records containing M-Pesa `checkout_request_id` and `mpesa_receipt_number`.
7. **`subscriptions`**: Active user entitlement records linking Customer, Package, Payment, Device, and Router with strict `expires_at` timestamps.
8. **`sessions`**: Active and historical Wi-Fi connection sessions with uploaded/downloaded byte counters.
9. **`vouchers`**: Prepaid scratch-card codes linked to specific packages.
10. **`audit_logs`**: System audit trail capturing admin actions, IPs, resource IDs, and metadata without recording sensitive credentials.

---

## Indexing Strategy

To maintain sub-millisecond query performance, the following explicit composite indexes exist:
* `idx_customers_phone` -> `customers(phone_number)`
* `idx_devices_mac` -> `devices(mac_address)`
* `idx_payments_checkout_req` -> `payments(checkout_request_id)`
* `idx_payments_mpesa_ref` -> `payments(mpesa_receipt_number)`
* `idx_subscriptions_expires` -> `subscriptions(expires_at)`
* `idx_sessions_mac_status` -> `sessions(mac_address, status)`
