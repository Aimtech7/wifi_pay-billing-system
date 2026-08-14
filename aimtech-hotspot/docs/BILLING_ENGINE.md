# Aimtech Hotspot Billing Engine Architecture

## Overview
The Aimtech Hotspot Billing Engine acts as the central financial and access control authority for the platform. It enforces server-side price integrity, provisions customer subscriptions, stacks active packages, records recognized revenue entries, and triggers user access via router abstractions.

## Core Flow
```
CUSTOMER → SELECT PACKAGE → PHONE NORMALIZATION → SERVER-SIDE PRICE LOOKUP
   ↓
MPESA STK PUSH / VOUCHER REDEMPTION → DARAJA CALLBACK / ROW-LOCKED REDEMPTION
   ↓
PAYMENT SUCCESS → REVENUE ENTRY RECOGNIZED → SUBSCRIPTION ACTIVATED / STACKED
   ↓
ROUTER SERVICE ACTIVATION (MockRouterService / MikroTik API)
```

## Key Principles
1. **Server-Side Price Authority**: Client browsers specify `package_id`. Price and duration are fetched strictly from PostgreSQL.
2. **Payment Provider Isolation**: `BillingService` depends on `PaymentProvider` abstraction, supporting `MockPaymentProvider` and `MpesaDarajaProvider`.
3. **Package Stacking Policy**: When an active subscriber purchases another package, access is queued from the existing expiration timestamp.
4. **Provisioning Resilience**: Provisioning failure on the router does NOT cancel payment or refund revenue; access is marked `PROVISIONING_FAILED` for retry.
