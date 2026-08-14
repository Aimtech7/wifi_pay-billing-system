# MIKROTIK FIRST DEPLOYMENT PRE-FLIGHT CHECKLIST

## Purpose
This document provides the mandatory pre-deployment verification checklist prior to attaching physical power and management cables to the MikroTik hAP lite router.

---

## 1. Hardware & Environment Verification

- [ ] **Hardware Model**: MikroTik hAP lite (`RB941-2nD` / `RB941-2nD-TC`).
- [ ] **CPU & Architecture**: QCA9531 (650 MHz), `smips` architecture.
- [ ] **RAM & Flash Memory**: 32 MB RAM, 16 MB SPI Flash.
- [ ] **Power Supply**: Standard 5V microUSB power adapter connected to stable power outlet.
- [ ] **Physical Ports Inspection**: Ethernet ports `ether1` (WAN uplink) and `ether2..4` (LAN switch) intact.

---

## 2. Software Infrastructure & Secrets Audit

- [ ] **Backend Status**: Aimtech FastAPI backend initialized (`http://localhost:8000` or production host).
- [ ] **Database & Migrations**: PostgreSQL / SQLite schema up to date (`alembic upgrade head`).
- [ ] **Payment Provider**: Safaricom M-Pesa Daraja production credentials configured in `.env`.
- [ ] **CORS Configuration**: Restricted to exact captive portal origins (`http://10.5.50.1`, `http://wifipay.aimtech.co`).
- [ ] **No Public Secrets in Captive Portal**: Verified zero API keys, database credentials, or secret tokens embedded in `hotspot/*.html` or `hotspot/*.js`.

---

## 3. Captive Portal File Integrity

- [ ] `login.html` (Main landing page & CHAP form)
- [ ] `status.html` (Active connection dashboard)
- [ ] `logout.html` (Session termination screen)
- [ ] `expired.html` (Plan renewal prompt)
- [ ] `error.html` (Error diagnostic page)
- [ ] `redirect.html` (Landing redirect hook)
- [ ] `rlogin.html` & `radvert.html` (RouterOS popup hooks)
- [ ] `portal.js` (Portal client engine)
- [ ] `portal-config.js` (`WIFIPAY_API_BASE_URL` = `http://10.5.50.1:8000`)
- [ ] `md5.js` (Client-side CHAP MD5 generator)
- [ ] All CSS styles & assets stored locally in `hotspot/` (no external CDNs).

---

## 4. Controlled Test Environment Isolation

- [ ] **Isolated SSID**: Initial deployment uses SSID `Aimtech_WiFi_TEST` (not broadcast to public users).
- [ ] **Test Client Device**: Dedicated mobile device or test laptop for controlled end-to-end payment verification.
- [ ] **Test M-Pesa Number**: Authorized phone number for test STK push verification.
