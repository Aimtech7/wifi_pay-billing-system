# Safaricom M-Pesa Daraja Integration Specification

## Overview
The platform integrates Safaricom M-Pesa Express (STK Push) via the `MpesaDarajaProvider` and `MpesaDarajaClient`.

## Configuration Parameters
- `PAYMENT_PROVIDER`: `daraja` or `mock`
- `MPESA_ENVIRONMENT`: `sandbox` or `production`
- `MPESA_CONSUMER_KEY`: Safaricom app consumer key
- `MPESA_CONSUMER_SECRET`: Safaricom app consumer secret
- `MPESA_SHORTCODE`: Paybill / Till shortcode
- `MPESA_PASSKEY`: STK push passkey
- `MPESA_CALLBACK_URL`: Public HTTPS callback endpoint (`/api/v1/payments/webhook`)

## Authentication & Token Management
`MpesaDarajaClient` retrieves OAuth access tokens from `/oauth/v1/generate?grant_type=client_credentials` using HTTP Basic Authentication (`base64(consumer_key:consumer_secret)`). Tokens are cached in Redis / Memory and refreshed automatically prior to expiry.

## Phone Number Normalization
Kenyan mobile numbers are normalized to `2547XXXXXXXX` or `2541XXXXXXXX` format using `normalize_kenyan_phone()`.
