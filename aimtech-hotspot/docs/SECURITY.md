# Aimtech Hotspot - Security Guidelines & Best Practices

1. **Server-Side Price Authority**: Client requests only submit `package_id`. The backend queries price, speed limits, and time durations directly from PostgreSQL.
2. **Password & JWT Security**: Admin passwords are hashed using Bcrypt. Access tokens are cryptographically signed with HS256 JWT using environment-driven secret keys.
3. **Payment Idempotency**: Duplicate M-Pesa callbacks or double-clicked STK push prompts do not result in double subscription creation.
4. **No Secrets in Logs**: Structured logging filters out passwords, tokens, API keys, and sensitive payload parameters.
