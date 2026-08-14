# Aimtech Captive Portal Payment & Provisioning Workflow

## End-to-End Sequence

```
CUSTOMER            CAPTIVE PORTAL           BACKEND API            SAFARICOM DARAJA        MIKROTIK ROUTER
   |                      |                       |                        |                       |
   |-- 1. Select Package->|                       |                        |                       |
   |-- 2. Enter Phone --->|                       |                        |                       |
   |                      |-- 3. POST /portal/pay>|                        |                       |
   |                      |                       |-- 4. Initiate STK ---->|                       |
   |                      |<-- 5. Return Pay ID --|                        |                       |
   |<-- 6. Show Prompt ---|                       |                        |                       |
   |                      |                       |                        |                       |
   |=== 7. Enter M-Pesa PIN on Mobile Phone =============================>|                       |
   |                      |                       |                        |                       |
   |                      |                       |<-- 8. Callback Webhook-|                       |
   |                      |                       |    (Payment SUCCESS)   |                       |
   |                      |                       |-- 9. Activate Sub ---->|                       |
   |                      |                       |-- 10. Provision User ------------------------->|
   |                      |-- 11. Poll Status --->|                        |                       |
   |                      |<-- 12. PROVISIONED ---|                        |                       |
   |<-- 13. Auto-Login ---|                       |                        |                       |
```

## Controlled Polling Schedule
1. **Immediate**: 1st check after 2 seconds.
2. **2nd Check**: after 3 seconds.
3. **3rd & 4th Checks**: after 5 seconds.
4. **Final Checks**: every 10 seconds up to 12 total attempts (max ~60 seconds).
