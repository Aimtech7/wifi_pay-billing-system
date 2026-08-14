# Router Provisioning Engine Specification

## Provisioning Flow

1. **Payment Confirmation**: Customer completes M-Pesa STK Push or redeems voucher.
2. **Subscription Creation**: Billing engine calculates duration and bandwidth package parameters.
3. **Profile Resolution**: `ProvisioningEngine.generate_profile_name()` generates a standardized RouterOS User Profile name (e.g. `AIM-24H-10M`).
4. **Profile Assurance**: `router_service.ensure_profile()` creates or updates the target profile on the router with exact `rate_limit` (e.g. `10M/10M`) and `shared_users=1`.
5. **User Provisioning**: `router_service.activate_user()` provisions the hotspot user credentials and MAC binding on the router.
6. **Session Activation**: Hotspot client is granted immediate internet access.

## Deprovisioning & Expiration

1. **Expiration Worker**: Background worker checks for active subscriptions where `expires_at <= now()`.
2. **Deprovision Command**: Expiration engine calls `provisioning_engine.deprovision_customer_access()`.
3. **User Removal & Disconnect**: `router_service.deactivate_user()` deletes the hotspot user record and forcibly drops active TCP/UDP sessions from `/ip/hotspot/active`.
4. **Subscription Mark**: Subscription status transitions to `EXPIRED`.
