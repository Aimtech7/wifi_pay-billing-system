import uuid
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import logger

class PaymentProviderResponse(BaseModel):
    success: bool
    status: str  # PENDING, SUCCESS, FAILED, CANCELLED, TIMEOUT
    checkout_request_id: Optional[str] = None
    merchant_request_id: Optional[str] = None
    provider_reference: Optional[str] = None
    transaction_reference: Optional[str] = None
    failure_reason: Optional[str] = None
    raw_response: Optional[Dict[str, Any]] = None

class PaymentProvider(ABC):
    @abstractmethod
    async def initiate_stk_push(
        self,
        phone_number: str,
        amount: float,
        package_id: str,
        customer_id: Optional[str] = None
    ) -> PaymentProviderResponse:
        pass

    @abstractmethod
    async def query_payment_status(self, checkout_request_id: str) -> PaymentProviderResponse:
        pass


class MockPaymentProvider(PaymentProvider):
    """Mock payment provider for development, testing, and offline operations."""
    async def initiate_stk_push(
        self,
        phone_number: str,
        amount: float,
        package_id: str,
        customer_id: Optional[str] = None
    ) -> PaymentProviderResponse:
        checkout_id = f"ws_CO_MOCK_{uuid.uuid4().hex[:12].upper()}"
        merchant_id = f"MOCK_MERCHANT_{uuid.uuid4().hex[:8].upper()}"
        logger.info(f"[MOCK PAYMENT] Initiated STK Push for {phone_number}, Amount: KES {amount}, CheckoutID: {checkout_id}")

        return PaymentProviderResponse(
            success=True,
            status="PENDING",
            checkout_request_id=checkout_id,
            merchant_request_id=merchant_id,
            provider_reference=checkout_id,
            raw_response={"mock": True, "ResponseCode": "0", "CustomerMessage": "Success. Request accepted for processing"}
        )

    async def query_payment_status(self, checkout_request_id: str) -> PaymentProviderResponse:
        logger.info(f"[MOCK PAYMENT] Query status for CheckoutID: {checkout_request_id}")
        return PaymentProviderResponse(
            success=True,
            status="SUCCESS",
            checkout_request_id=checkout_request_id,
            transaction_reference=f"R{uuid.uuid4().hex[:9].upper()}",
            raw_response={"mock": True, "ResultCode": "0"}
        )

    async def query_stk_status(self, checkout_request_id: str) -> Dict[str, Any]:
        """Queries mock payment status returning dictionary format compatible with ReconciliationService."""
        logger.info(f"[MOCK PAYMENT] Query STK status for CheckoutID: {checkout_request_id}")
        return {
            "ResponseCode": "0",
            "ResultCode": "0",
            "ResultDesc": "The service request is processed successfully.",
            "MerchantRequestId": f"REQ_{checkout_request_id[:8]}",
            "CheckoutRequestId": checkout_request_id,
            "MpesaReceiptNumber": f"REC_{uuid.uuid4().hex[:8].upper()}",
            "status": "SUCCESS"
        }


def get_payment_provider() -> PaymentProvider:
    """Factory function returning active PaymentProvider instance based on environment settings."""
    if getattr(settings, "ENVIRONMENT", "").lower() == "testing" or settings.PAYMENT_PROVIDER.lower() == "mock":
        return MockPaymentProvider()
    provider_name = settings.PAYMENT_PROVIDER.lower()
    if provider_name == "daraja":
        from app.services.mpesa_daraja import MpesaDarajaProvider
        return MpesaDarajaProvider()
    return MockPaymentProvider()
