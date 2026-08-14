# Aimtech Captive Portal Deployment Guide (Phase 5B Preparation)

This guide documents the procedures for deploying the Aimtech WiFiPay Captive Portal files onto MikroTik RouterOS storage once Phase 5B physical installation begins.

## Target Directory on RouterOS
On MikroTik RouterOS v7, HotSpot web files reside under:
```
/flash/hotspot/
```

## Required Files Checklist
The following files from `aimtech-hotspot/hotspot/` must be uploaded to the router:
- `login.html`
- `status.html`
- `logout.html`
- `expired.html`
- `error.html`
- `rlogin.html`
- `radvert.html`
- `redirect.html`
- `portal-config.js`
- `portal.js`
- `md5.js`
- `quotes.json`
- `prices.json`

## FTP / SFTP Upload Commands (Phase 5B Only)
```bash
# Upload files to MikroTik hAP lite via SFTP / SCP
scp -P 22 hotspot/* admin@192.168.88.1:/flash/hotspot/
```

> [!WARNING]
> DO NOT upload or execute these commands until Phase 5B physical deployment is authorized.
