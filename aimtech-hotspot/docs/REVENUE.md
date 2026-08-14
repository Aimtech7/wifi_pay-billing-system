# Revenue Ledger & Accounting Specification

## Recognized Revenue
- Revenue is recognized exclusively upon successful payment finalization (`status == SUCCESS`).
- Each successful payment creates exactly ONE immutable `RevenueEntry` record linked via a unique foreign key constraint (`payment_id`).
- Pending, failed, or cancelled payments create zero revenue entries.

## Reporting Aggregations
- `GET /api/v1/reports/summary`: Gross recognized revenue, transaction count, average transaction value.
- `GET /api/v1/reports/revenue/daily`: Daily totals.
- `GET /api/v1/reports/revenue/weekly`: Weekly totals.
- `GET /api/v1/reports/revenue/monthly`: Monthly totals.
