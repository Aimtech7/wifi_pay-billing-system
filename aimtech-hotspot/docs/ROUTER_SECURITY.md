# Router Security & Credential Encryption

## Security Directives

1. **At-Rest Encryption**: All router management credentials (`api_password`) are stored in PostgreSQL using Fernet symmetric encryption derived via SHA-256 from `SECRET_KEY`.
2. **Schema Sanitization**: `RouterResponse` and REST API schemas strictly exclude `api_password` and `encrypted_api_password` to prevent accidental credential leakage in API logs or responses.
3. **Dedicated Low-Privilege API Group**: RouterOS admin user `aimtech_admin` belongs to a dedicated group (`aimtech-api-group`) with access restricted strictly to API endpoints.
4. **Transport Security**: Management communication requires TLS 1.2 or higher over HTTPS REST (Port 443) or encrypted WireGuard tunnels.
5. **No Static Shared Secrets**: Heartbeats require per-router `api_secret` tokens.
