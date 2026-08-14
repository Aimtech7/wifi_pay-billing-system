# Payment Reconciliation Specification

## Overview
The `ReconciliationService` scans for transactions remaining in `PENDING` or `PROCESSING` state longer than a configurable threshold (default: 120 seconds).

## Reconciliation Logic
1. System queries Daraja `/mpesa/stkpushquery/v1/query` using `checkout_request_id`.
2. If Daraja reports `ResultCode == 0` (`SUCCESS`), the system executes `BillingService.process_payment_status()`.
3. If Daraja reports failure or cancellation, status is updated accordingly.
4. If payment has no `checkout_request_id`, status transitions to `TIMEOUT`.
