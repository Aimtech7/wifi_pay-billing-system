import os
from typing import List, Union
from pydantic import ConfigDict
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    model_config = ConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

    # Application
    APP_NAME: str = "Aimtech Hotspot Billing System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev_secret_key_aimtech_hotspot_2026"

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    # Database & Redis
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/aimtech_hotspot"
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT Security
    JWT_SECRET_KEY: str = "dev_jwt_secret_key_aimtech_hotspot_2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Payment Provider Selection ("mock" or "daraja")
    PAYMENT_PROVIDER: str = "mock"

    # M-Pesa Daraja Integration
    MPESA_ENVIRONMENT: str = "sandbox"  # sandbox or production
    MPESA_CONSUMER_KEY: str = "mock_consumer_key"
    MPESA_CONSUMER_SECRET: str = "mock_consumer_secret"
    MPESA_SHORTCODE: str = "174379"
    MPESA_PASSKEY: str = "mock_passkey_bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"
    MPESA_CALLBACK_URL: str = "http://localhost:8000/api/v1/payments/webhook"
    MPESA_ACCOUNT_REFERENCE: str = "AimtechWiFi"
    MPESA_TRANSACTION_DESCRIPTION: str = "WiFi Package Purchase"
    MPESA_TIMEOUT: int = 60

    # Router Provider Selection ("mock" or "mikrotik")
    ROUTER_PROVIDER: str = "mock"
    ROUTER_ENCRYPTION_KEY: str = "aimtech_router_secret_encryption_key_2026"

    # MikroTik Integration
    MIKROTIK_ENABLED: bool = False
    MIKROTIK_HOST: str = "10.66.148.49"
    MIKROTIK_PORT: int = 8728
    MIKROTIK_REST_PORT: int = 443
    MIKROTIK_USERNAME: str = "api_user"
    MIKROTIK_PASSWORD: str = "api_password"
    MIKROTIK_USE_SSL: bool = False

settings = Settings()
