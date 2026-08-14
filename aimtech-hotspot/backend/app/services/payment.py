import abc
import uuid
import random
from typing import Dict, Any, Optional

class PaymentProvider(abc.ABC):
    """Abstract Base Class for Payment Gateway Providers."""

    @abc.abstractmethod
    async def initiate_stk_push(
        self,
        phone_number: str,
        amount: float,
        account_reference: str,
        transaction_desc: str
    ) -> Dict[str, Any]:
        """Initiate STK push request to customer mobile device."""
        pass

    @abc.abstractmethod
    async def query_stk_status(self, checkout_request_id: str) -> Dict[str, Any]:
        """Query status of STK push transaction."""
        pass

class MockPaymentProvider(PaymentProvider):
    """Mock Payment Provider for testing and development without live M-Pesa API."""

    def __init__(self):
        self._transactions: Dict[str, Dict[str, Any]] = {}

    async def initiate_stk_push(
        self,
        phone_number: str,
        amount: float,
        account_reference: str,
        transaction_desc: str
    ) -> Dict[str, Any]:
        checkout_request_id = f"ws_CO_{uuid.uuid4().hex[:16]}"
        merchant_request_id = f"MR_{uuid.uuid4().hex[:8]}"

        self._transactions[checkout_request_id] = {
            "merchant_request_id": merchant_request_id,
            "checkout_request_id": checkout_request_id,
            "phone_number": phone_number,
            "amount": amount,
            "status": "PENDING",
            "attempts": 0
        }

        return {
            "MerchantRequestID": merchant_request_id,
            "CheckoutRequestID": checkout_request_id,
            "ResponseCode": "0",
            "ResponseDescription": "Success. Request accepted for processing",
            "CustomerMessage": "Success. Request accepted for processing"
        }

    async def query_stk_status(self, checkout_request_id: str) -> Dict[str, Any]:
        tx = self._transactions.get(checkout_request_id)
        if not tx:
            return {
                "ResultCode": "1",
                "ResultDesc": "Transaction not found"
            }

        tx["attempts"] += 1

        # Simulate success after 1 poll attempt in mock mode
        if tx["attempts"] >= 1:
            tx["status"] = "SUCCESS"
            mpesa_receipt = f"MOCK{uuid.uuid4().hex[:6].upper()}"
            return {
                "ResultCode": "0",
                "ResultDesc": "The service request has been processed successfully.",
                "MpesaReceiptNumber": mpesa_receipt,
                "Amount": tx["amount"],
                "PhoneNumber": tx["phone_number"]
            }

        return {
            "ResponseCode": "4002",
            "ResponseDescription": "Transaction is being processed"
        }

# Global Provider Instance (Swap with MpesaPaymentProvider in production)
payment_provider: PaymentProvider = MockPaymentProvider()
