# PHYSICAL MIKROTIK hAP LITE DEPLOYMENT RUNBOOK

## Objective
Step-by-step operational runbook for executing the physical deployment of the Aimtech WiFiPay Hotspot system on a MikroTik hAP lite router.

> [!IMPORTANT]
> **SAFETY BOUNDARY**: This runbook is to be executed manually step-by-step by an authorized field network engineer. Do NOT execute automated scripts blindly.

---

## Deployment Step Execution Sequence

### STEP 1: Physical Local Connection
- Connect management PC ethernet cable to port `ether2` on hAP lite.
- Power on router. Verify `PWR` LED is solid green.

### STEP 2: Router Identification & Connection
- Launch WinBox or SSH to `192.168.88.1` (Default credentials: `admin` / no password).
- Verify identity: `/system identity print`.

### STEP 3: RouterOS Version Check
- Check RouterOS version: `/system resource print`.
- Confirm RouterOS version (v7.x recommended, e.g., 7.18 SMIPS).

### STEP 4: Architecture Verification
- Confirm architecture is `smips` (`RB941-2nD`).

### STEP 5: Binary System Backup
- Execute binary backup:
  ```routeros
  /system backup save name=pre_aimtech_backup.backup password=AimtechBackupSecret2026!
  ```

### STEP 6: Configuration Export
- Export existing configuration:
  ```routeros
  /export file=pre_aimtech_export.rsc
  ```

### STEP 7: Download Backups to Management Workstation
- Download `.backup` and `.rsc` files via WinBox Files window or SFTP.

### STEP 8: Inspect Current Interfaces & Bridge
- Check existing interfaces: `/interface print`.
- Ensure `ether2`, `ether3`, `ether4`, `wlan1` are bound to `bridge1`.

### STEP 9: Confirm Out-of-Band Recovery Access
- Verify WinBox MAC connection works (`MAC WinBox`) in case IP configuration changes.

### STEP 10: Configure Router Management Services & Credentials
- Create dedicated `aimtech-api` group and `aimtech_admin` user.
- Enable API on port `8728` and REST on port `443` restricted to management subnet `10.5.50.0/24`.

### STEP 11: Configure WAN Uplink (`ether1`)
- Attach ISP cable to `ether1`. Configure DHCP client:
  ```routeros
  /ip dhcp-client add interface=ether1 disabled=no
  ```

### STEP 12: Configure LAN & Wireless Interface (`wlan1`)
- Set IP address `10.5.50.1/24` on `bridge1`.
- Set SSID `Aimtech_WiFi_TEST` on `wlan1` with `frequency=auto` and `mode=ap-bridge`.

### STEP 13: Configure DHCP Server & DNS
- Setup DHCP pool `10.5.50.10-10.5.50.254` on `bridge1`.
- Set DNS servers `10.5.50.1`, `8.8.8.8`. Enable `allow-remote-requests=yes`.

### STEP 14: Configure RouterOS HotSpot Server
- Run HotSpot setup on `bridge1` with DNS name `wifipay.aimtech.co` and `HTML Directory=flash/hotspot`.

### STEP 15: Upload Captive Portal Files
- Upload modernized portal files (`login.html`, `status.html`, `logout.html`, `expired.html`, `error.html`, `portal.js`, `portal-config.js`, `md5.js`, CSS/images) into `/flash/hotspot/` via SFTP.

### STEP 16: Configure Walled Garden Rules
- Add walled garden IP rules for Aimtech Backend (`10.5.50.1:8000`) and Safaricom Daraja subnets (`196.201.214.0/24`, `196.201.213.0/24`, `api.safaricom.co.ke`).

### STEP 17: Register Router with Aimtech Admin Portal
- In Admin Portal UI, add Router:
  - Router Identifier: `RTR-KITALE-001`
  - Host IP: `10.5.50.1`
  - API Protocol: `REST` / `NATIVE`
  - Credentials: `aimtech_admin` / `StrongServicePassword2026!`

### STEP 18: Execute Router Health Check
- Run `/api/v1/routers/{id}/health` from Admin Portal to verify connectivity.

### STEP 19: Conduct Controlled End-to-End Acceptance Tests
1. **TEST 1**: Connect test phone to `Aimtech_WiFi_TEST`.
2. **TEST 2**: Verify automatic browser redirect to `http://wifipay.aimtech.co/login.html`.
3. **TEST 3**: Verify package catalog loads dynamically from backend (`/api/v1/portal/packages`).
4. **TEST 4**: Initiate test package purchase with test M-Pesa phone number.
5. **TEST 5**: Receive M-Pesa STK push prompt and enter PIN.
6. **TEST 6**: Verify payment callback sets `Payment=SUCCESS` and `Subscription=ACTIVE`.
7. **TEST 7**: Verify Aimtech Backend provisions MAC address on MikroTik router.
8. **TEST 8**: Verify automatic CHAP MD5 submission and instant internet access.
9. **TEST 9**: Navigate to `http://wifipay.aimtech.co/status.html` and verify active plan status.
10. **TEST 10**: Verify session expiration & automatic access revocation upon plan completion.
