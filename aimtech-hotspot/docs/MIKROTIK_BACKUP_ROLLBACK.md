# MIKROTIK hAP LITE BACKUP & ROLLBACK DISASTER RECOVERY PROCEDURES

## Purpose
This document specifies the mandatory pre-deployment backup operations and emergency rollback procedures for physical MikroTik hAP lite hardware deployment.

> [!CAUTION]
> **CRITICAL RULE**: Never execute any configuration changes or RouterOS setup on a physical router without executing a verified binary backup (`.backup`) and script export (`.rsc`) first.

---

## 1. Pre-Deployment Backup Procedure (Step-by-Step)

### Step 1.1: Capture Router Identity & State Metadata
Connect via WinBox or SSH and execute:
```routeros
/system identity print
/system resource print
/system package print
/interface print
```
Record serial number, RouterOS version, software ID, and active packages.

### Step 1.2: Generate Complete Export Script (`.rsc`)
Generates human-readable configuration script excluding sensitive keys:
```routeros
/export file=pre_aimtech_deployment_export.rsc
```
Also generate verbose export including default settings:
```routeros
/export verbose file=pre_aimtech_verbose_export.rsc
```

### Step 1.3: Generate Binary System Backup (`.backup`)
Generates encrypted binary configuration snapshot (includes MAC addresses, passwords, IP assignments):
```routeros
/system backup save name=pre_aimtech_deployment_backup.backup password=AimtechBackupSecret2026!
```

### Step 1.4: Offload Backups to Offline Storage
Using SFTP, WinBox, or SCP, download both `.backup` and `.rsc` files to local management workstation storage:
```bash
scp admin@192.168.88.1:/pre_aimtech_deployment_backup.backup ./backups/
scp admin@192.168.88.1:/pre_aimtech_deployment_export.rsc ./backups/
```
Confirm file sizes on local workstation (`.backup` > 0 bytes, `.rsc` > 0 bytes).

---

## 2. Component Backup Checklist

Before proceeding to Phase 5B deployment, confirm backup of:
- [x] **Router Identity & System License**: Serial number & Software ID.
- [x] **Interface Configuration**: WAN (`ether1`), LAN (`bridge`), Wi-Fi (`wlan1`).
- [x] **Wireless Configuration**: SSIDs, security profiles, frequencies.
- [x] **IP Addresses & DHCP/DNS**: Address pools, static leases, DNS static records.
- [x] **HotSpot Profiles & User DB**: Existing active users, active profiles, walled garden rules.
- [x] **Firewall & NAT Rules**: Filter rules, NAT masquerade, raw tables.
- [x] **System Services**: WinBox, SSH, Web, API service ports and subnet restrictions.

---

## 3. Emergency Rollback Procedure (Recovery Steps)

If hardware deployment encounters critical errors, network lockouts, or provisioning failure, execute one of the following recovery paths:

### Recovery Path A: Soft Restore via Binary Backup (Preferred)
1. Upload `pre_aimtech_deployment_backup.backup` back to router root directory via WinBox or SFTP.
2. Execute restore command:
   ```routeros
   /system backup load name=pre_aimtech_deployment_backup.backup password=AimtechBackupSecret2026!
   ```
3. Allow router to reboot automatically (1-2 minutes).

### Recovery Path B: Configuration Export Import (If Soft Restore Fails)
1. Reset router to blank state:
   ```routeros
   /system reset-configuration keep-users=no no-defaults=yes
   ```
2. Upload `pre_aimtech_deployment_export.rsc`.
3. Import script:
   ```routeros
   /import file-name=pre_aimtech_deployment_export.rsc
   ```

### Recovery Path C: Physical Reset Button Recovery (Hard Reset)
1. Unplug power cord from hAP lite.
2. Hold down **RESET** button on router back panel.
3. Plug in power cord while holding **RESET**.
4. Hold until `ACT` LED starts flashing, then release **RESET** immediately.
5. Router resets to default IP `192.168.88.1` (Username `admin`, blank password).
6. Connect via WinBox, upload original `.backup` file, and execute Path A.
