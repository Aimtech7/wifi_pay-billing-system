# Aimtech Hotspot - API Specification & Documentation

## API Versioning & Base Path
All REST API endpoints are versioned under `/api/v1`.

### Key Endpoints

| Resource | Path | Method | Description |
| :--- | :--- | :--- | :--- |
| **Health** | `/api/v1/health` | GET | System, database, and Redis health status |
| **Auth** | `/api/v1/auth/login` | POST | Admin authentication & JWT token generation |
| **Auth** | `/api/v1/auth/me` | GET | Current logged-in admin user details |
| **Packages** | `/api/v1/packages/` | GET | List active packages for captive portal |
| **Packages** | `/api/v1/packages/` | POST | Create new package (Admin) |
| **Payments** | `/api/v1/payments/stk-push` | POST | Initiate M-Pesa payment STK push |
| **Payments** | `/api/v1/payments/status/{id}` | GET | Check transaction status |
| **Payments** | `/api/v1/payments/webhook` | POST | M-Pesa Daraja payment callback handler |
| **Sessions** | `/api/v1/sessions/active` | GET | List active router sessions |
| **Vouchers** | `/api/v1/vouchers/activate` | POST | Validate and redeem voucher PIN |
| **Routers** | `/api/v1/routers/` | GET | List registered MikroTik routers |
| **Reports** | `/api/v1/reports/summary` | GET | Financial and session analytics summary |
