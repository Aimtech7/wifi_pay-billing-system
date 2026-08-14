# Aimtech Captive Portal Authentication & CHAP Specification

## Overview
MikroTik HotSpot authentication uses the Challenge-Handshake Authentication Protocol (CHAP) to prevent plaintext password transmission over Wi-Fi.

## CHAP MD5 Hashing Mechanism

1. **Variables Injected by RouterOS**:
   - `$(chap-id)`: 1-byte hexadecimal challenge identifier string (e.g. `\x01`).
   - `$(chap-challenge)`: 16-byte hexadecimal challenge string (e.g. `\x12\x34...`).
   - `$(mac)`: Client MAC address.

2. **JavaScript Hashing (`md5.js`)**:
   Upon payment completion or login form submission:
   ```javascript
   password = hexMD5("$(chap-id)" + username + "$(chap-challenge)")
   ```

3. **Form Submission to RouterOS (`$(link-login-only)`)**:
   ```html
   <form name="sendinlogin" action="$(link-login-only)" method="post">
     <input type="hidden" name="username" value="$(mac)" />
     <input type="hidden" name="password" value="HEX_MD5_HASH" />
     <input type="hidden" name="dst" value="$(link-orig)" />
   </form>
   ```

4. **Multi-Factor Session Security**:
   The Aimtech backend provisions HotSpot user access matching customer phone and device MAC, ensuring MAC spoofing alone cannot impersonate an active account.
