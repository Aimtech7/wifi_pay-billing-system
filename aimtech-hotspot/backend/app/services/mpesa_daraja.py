import base64
import time
import httpx
from datetime import datetime
from typing import Dict, Any, Optional
from app.core.config import settings
from app.core.logging import logger
from app.core.phone import normalize_kenyan_phone
from app.core.exceptions import AimtechException
from app.services.payment import PaymentProvider, PaymentProviderResponse

class DarajaException(AimtechException):
    def __init__(self, message: str = "M-Pesa Daraja API error", code: str = "DARAJA_ERROR"):
        super().__init__(message=message, code=code)

class MpesaDarajaClient:
    def __init__(self):
        self.env = settings.MPESA_ENVIRONMENT.lower()
        if self.env == "production":
            self.base_url = "https://api.safaricom.co.ke"
        else:
            self.base_url = "https://sandbox.safaricom.co.ke"

        self._cached_token: Optional[str] = None
        self._token_expires_at: float = 0.0

    async def get_oauth_token(self) -> str:
        """Retrieves and caches OAuth access token from Safaricom Daraja API."""
        now = time.time()
        if self._cached_token and now < (self._token_expires_at - 60):
            return self._cached_token

        auth_string = f"{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}"
        encoded_auth = base64.b64encode(auth_string.encode()).decode()

        headers = {
            "Authorization": f"Basic {encoded_auth}",
            "Content-Type": "application/json"
        }

        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, headers=headers)
                if response.status_code != 200:
                    logger.error(f"Daraja OAuth authentication failed: {response.text}")
                    raise DarajaException("Failed to authenticate with M-Pesa Daraja API", code="DARAJA_AUTH_FAILED")
                
                data = response.json()
                token = data.get("access_token")
                expires_in = int(data.get("expires_in", 3599))

                self._cached_token = token
                self._token_expires_at = now + expires_in
                logger.info("Successfully acquired new M-Pesa Daraja OAuth access token.")
                return token
        except httpx.RequestError as e:
            logger.error(f"Daraja OAuth network error: {str(e)}")
            raise DarajaException("M-Pesa Daraja API unreachable", code="DARAJA_NETWORK_ERROR")

    async def initiate_stk_push(
        self,
        phone_number: str,
        amount: float,
        account_reference: Optional[str] = None,
        transaction_desc: Optional[str] = None
    ) -> Dict[str, Any]:
        """Initiates an M-Pesa Express (STK Push) transaction."""
        token = await self.get_oauth_token()
        normalized_phone = normalize_kenyan_phone(phone_number)
        
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        password_str = f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}"
        password_b64 = base64.b64encode(password_str.encode()).decode()

        payload = {
            "BusinessShortCode": settings.MPESA_SHORTCODE,
            "Password": password_b64,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),  # Integer amount for STK Push
            "PartyA": normalized_phone,
            "PartyB": settings.MPESA_SHORTCODE,
            "PhoneNumber": normalized_phone,
            "CallBackURL": settings.MPESA_CALLBACK_URL,
            "AccountReference": account_reference or settings.MPESA_ACCOUNT_REFERENCE,
            "TransactionDesc": transaction_desc or settings.MPESA_TRANSACTION_DESCRIPTION
        }

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"

        try:
            async with httpx.AsyncClient(timeout=float(settings.MPESA_TIMEOUT)) as client:
                response = await client.post(url, json=payload, headers=headers)
                data = response.json()

                if response.status_code != 200 or data.get("ResponseCode") != "0":
                    error_msg = data.get("ResponseDescription") or data.get("errorMessage") or "STK Push request failed"
                    logger.error(f"Daraja STK Push Error: {error_msg}")
                    raise DarajaException(error_msg, code="STK_PUSH_FAILED")

                return data
        except httpx.RequestError as e:
            logger.error(f"Daraja STK Push Network Exception: {str(e)}")
            raise DarajaException("M-Pesa STK Push API request timed out", code="STK_PUSH_TIMEOUT")

    async def query_stk_status(self, checkout_request_id: str) -> Dict[str, Any]:
        """Queries STK Push transaction status from Daraja."""
        token = await self.get_oauth_token()
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        password_str = f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}"
        password_b64 = base64.b64encode(password_str.encode()).decode()

        payload = {
            "BusinessShortCode": settings.MPESA_SHORTCODE,
            "Password": password_b64,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id
        }

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        url = f"{self.base_url}/mpesa/stkpushquery/v1/query"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                return response.json()
        except httpx.RequestError as e:
            logger.error(f"Daraja STK Query Error: {str(e)}")
            raise DarajaException("Failed to query Daraja transaction status", code="STK_QUERY_FAILED")


class MpesaDarajaProvider(PaymentProvider):
    """Production/Sandbox implementation of M-Pesa Daraja payment provider."""
    def __init__(self, daraja_client: Optional[MpesaDarajaClient] = None):
        self.client = daraja_client or MpesaDarajaClient()

    async def initiate_stk_push(
        self,
        phone_number: str,
        amount: float,
        package_id: str,
        customer_id: Optional[str] = None
    ) -> PaymentProviderResponse:
        normalized_phone = normalize_kenyan_phone(phone_number)
        daraja_resp = await self.client.initiate_stk_push(
            phone_number=normalized_phone,
            amount=amount,
            account_reference=f"PKG-{package_id[:8]}",
            transaction_desc="WiFi Access Package"
        )

        checkout_request_id = daraja_resp.get("CheckoutRequestID")
        merchant_request_id = daraja_resp.get("MerchantRequestID")

        return PaymentProviderResponse(
            success=True,
            status="PENDING",
            checkout_request_id=checkout_request_id,
            merchant_request_id=merchant_request_id,
            provider_reference=checkout_request_id,
            raw_response=daraja_resp
        )

    async def query_payment_status(self, checkout_request_id: str) -> PaymentProviderResponse:
        result = await self.client.query_stk_status(checkout_request_id)
        result_code = str(result.get("ResultCode", ""))

        if result_code == "0":
            status = "SUCCESS"
        elif result_code in ("1032", "1037"):
            status = "CANCELLED"
        elif result_code != "":
            status = "FAILED"
        else:
            status = "PENDING"

        return PaymentProviderResponse(
            success=True,
            status=status,
            checkout_request_id=checkout_request_id,
            raw_response=result
        )
