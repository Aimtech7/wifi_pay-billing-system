# Payment State Machine Specification

## Payment States
- `CREATED`: Payment record initialized.
- `PENDING`: STK push request submitted to provider, waiting for customer PIN entry.
- `PROCESSING`: Asynchronous callback received, transaction processing in progress.
- `SUCCESS`: M-Pesa transaction confirmed successful. Subscription & revenue recorded.
- `FAILED`: Transaction rejected, invalid PIN, or insufficient funds.
- `CANCELLED`: Transaction cancelled by customer on mobile device.
- `TIMEOUT`: Transaction timed out without customer response.
- `EXPIRED`: Payment request expired.
- `REVERSED`: Transaction reversed by administrator / provider.

## Valid State Transition Diagram
```
CREATED → PENDING → SUCCESS (Finalized)
   │         │
   │         ├─────→ FAILED / CANCELLED / TIMEOUT (Finalized)
   │         └─────→ RECONCILED → SUCCESS / FAILED
   └───────────────→ EXPIRED
```

## Idempotency Rules
- Webhook callbacks matching an existing `SUCCESS` payment return HTTP 200 immediately.
- Duplicate callbacks cannot create multiple subscriptions, revenue entries, or router activations.
