from fastapi import HTTPException, status

class AimtechException(Exception):
    """Base exception for application errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message

class PackageNotFoundException(AimtechException):
    def __init__(self):
        super().__init__("PACKAGE_NOT_FOUND", "The requested hotspot package does not exist.")

class RouterNotFoundException(AimtechException):
    def __init__(self):
        super().__init__("ROUTER_NOT_FOUND", "The specified MikroTik router was not found.")

class PaymentProcessingException(AimtechException):
    def __init__(self, detail: str):
        super().__init__("PAYMENT_PROCESSING_ERROR", detail)

class InvalidVoucherException(AimtechException):
    def __init__(self, detail: str = "Invalid or expired voucher code."):
        super().__init__("INVALID_VOUCHER", detail)
