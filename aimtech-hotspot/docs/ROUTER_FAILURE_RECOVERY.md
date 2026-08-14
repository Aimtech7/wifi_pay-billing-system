# Router Failure Recovery & State Reconciliation

## Resilient Provisioning

If a router is temporarily unreachable during customer subscription activation:

1. **Non-Blocking Payment**: The customer's payment and subscription are committed successfully (`provisioning_status = "PROVISIONING_FAILED"`).
2. **Background Retry Queue**: `ProvisioningEngine.retry_failed_provisioning()` periodically scans for subscriptions in `PROVISIONING_FAILED` state and re-attempts router provisioning.
3. **State Reconciliation**: `ProvisioningEngine.reconcile_router_state()` compares active backend subscriptions with live Hotspot users on the router, automatically provisioning missing users or dropping orphan sessions.
