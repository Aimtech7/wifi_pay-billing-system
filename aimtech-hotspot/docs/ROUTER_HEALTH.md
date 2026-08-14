# Router Health & Heartbeat Engine

## Overview

The `RouterHealthService` monitors all registered MikroTik routers in the network through dual health verification mechanisms:

1. **Pull Health Polling**: Periodically queries `/rest/system/resource` and `/rest/ip/hotspot/active` to update CPU load, memory utilization, RouterOS version, uptime, and active session count.
2. **Push Heartbeat API**: Receives HTTP `POST /api/v1/routers/heartbeat` metrics pushed directly by MikroTik script or edge agent.

## Heartbeat Authentication

- Each router is issued a unique `api_secret` during registration.
- Incoming heartbeats must provide matching `router_identifier` and `api_secret`.
- Status automatically transitions between `ONLINE` and `OFFLINE` based on heartbeat frequency.
