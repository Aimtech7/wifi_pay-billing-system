# Aimtech Hotspot - Development Guide

## Environment Setup

### Local Python Virtual Environment
```bash
cd aimtech-hotspot/backend
python -m venv .venv
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

## Running Database Migrations

Alembic handles all database schema changes.

```bash
# Apply migrations to latest revision
alembic upgrade head

# Rollback last migration
alembic downgrade -1

# Create a new migration revision after modifying models
alembic revision --autogenerate -m "describe_changes"
```

## Seeding Database

To seed initial test data (test admin user, mock router, test packages, test customers):

```bash
python -m app.db.seed
```

Default seeded development credentials:
* **Admin Email**: `admin@localhost`
* **Admin Password**: `Admin@123456!`
* **Mock Router ID**: `TEST-ROUTER-001`
