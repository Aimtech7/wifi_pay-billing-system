# Prepaid Voucher Engine Specification

## Voucher States
- `GENERATED` / `ACTIVE`: Voucher issued, available for redemption.
- `USED`: Voucher code successfully redeemed.
- `EXPIRED`: Voucher passed expiration date.
- `DISABLED`: Voucher revoked by administrator.

## Code Format & Security
- Cryptographically secure 12-character format: `AIM-XXXX-XXXX`.
- Uses `secrets.choice()` with unambiguous character set (`ABCDEFGHJKLMNPQRSTUVWXYZ23456789`).

## Concurrency Protection
Voucher redemption utilizes PostgreSQL row-level pessimistic locking (`SELECT ... FOR UPDATE`) inside an explicit database transaction to prevent race conditions during concurrent redemption attempts.
