# Aimtech Hotspot Billing System

A modern, high-performance, independent MikroTik Hotspot Billing and SaaS Platform built with **Python 3**, **FastAPI**, **SQLAlchemy 2.0 (AsyncIO)**, **PostgreSQL**, **Redis**, and **Docker**.

---

## 🚀 Features & Architecture

* **Decoupled Architecture**: Clean separation between Backend API, Payment Gateway Engine, MikroTik Router Abstraction, Admin Portal, and Captive Portal.
* **Server-Side Price Authority**: Absolute protection against client-side tampering. Prices, durations, and speed limits are queried exclusively from the database using immutable package IDs.
* **Idempotent Payment Engine**: Complete M-Pesa STK Push and callback processing with deduplication protection against duplicate transaction webhooks.
* **Mock Provider Infrastructure**: Fully testable payment (`MockPaymentProvider`) and router (`MockRouterService`) implementations enabling total offline development and automated unit testing without physical MikroTik hardware or live M-Pesa API credentials.
* **Granular Admin RBAC**: Role-based access control (`SUPER_ADMIN`, `ADMIN`, `SUPPORT`, `ACCOUNTANT`) with password hashing and JWT authentication.

---

## 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.11 / FastAPI |
| **ORM & Migrations** | SQLAlchemy 2.0 (Async) & Alembic |
| **Relational Database** | PostgreSQL 15+ |
| **Caching & In-Memory Store** | Redis 7+ |
| **Containerization** | Docker & Docker Compose |
| **Testing** | Pytest & HTTPX AsyncClient |

---

## 📁 Repository Directory Structure

```
aimtech-hotspot/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # OpenAPI REST routes
│   │   ├── core/            # Config, Security, Logging, Exceptions
│   │   ├── db/              # Session, Base, & Models (SQLAlchemy)
│   │   ├── schemas/         # Pydantic Schemas (v2)
│   │   ├── services/        # Billing, Payment, Router, Session Services
│   │   └── main.py          # FastAPI Application Entrypoint
│   ├── migrations/          # Alembic Database Migrations
│   ├── tests/               # Pytest Suite
│   ├── Dockerfile
│   ├── requirements.txt
│   └── alembic.ini
├── docs/                    # Technical & Architectural Documentation
├── docker-compose.yml       # Docker Services Stack (Backend, Postgres, Redis)
├── .env.example             # Environment Variables Template
└── README.md
```

---

## 🚦 Quick Start (Local Development)

### 1. Prerequisites
* Python 3.11+
* Docker & Docker Compose (optional, for containerized database/redis)

### 2. Environment Setup
```bash
cd aimtech-hotspot
cp .env.example .env
```

### 3. Running with Docker Compose
```bash
docker compose up -d
```
The FastAPI documentation server will be accessible at:
* **Interactive OpenAPI Docs**: `http://localhost:8000/docs`
* **Health Check**: `http://localhost:8000/api/v1/health`

---

## 🧪 Running Automated Tests
```bash
cd aimtech-hotspot/backend
pip install -r requirements.txt
pytest
```
