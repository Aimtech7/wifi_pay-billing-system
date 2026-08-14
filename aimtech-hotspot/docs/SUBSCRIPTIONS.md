# Subscription Lifecycle & Package Stacking Specification

## Subscription States
- `PENDING`: Created, awaiting provisioning.
- `ACTIVE`: Access active, customer connected or permitted to connect.
- `EXPIRED`: Access time/data limit exhausted.
- `CANCELLED`: Subscription cancelled by admin.
- `SUSPENDED`: Access temporarily suspended.
- `COMPLETED`: Data limit fully used.

## Package Stacking Policy
When a customer with an active subscription purchases an additional package:
1. System queries for existing `ACTIVE` subscriptions where `expires_at > UTC NOW`.
2. New subscription `started_at` is set to the existing `expires_at`.
3. New subscription `expires_at` is set to `started_at + new_package_duration`.
4. Full purchased access duration is preserved.

## Automatic Expiration Engine
`ExpirationEngine.process_expired_subscriptions()` scans for active subscriptions past `expires_at`, transitions them to `EXPIRED`, and invokes `RouterService.disconnect_user()`.
