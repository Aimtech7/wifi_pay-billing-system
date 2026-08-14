import re
from app.core.exceptions import AimtechException

class InvalidPhoneNumberException(AimtechException):
    def __init__(self, message: str = "Invalid Kenyan phone number format"):
        super().__init__(message=message, code="INVALID_PHONE_NUMBER")

def normalize_kenyan_phone(phone: str) -> str:
    """
    Normalizes a Kenyan phone number string to Safaricom Daraja standard format: 2547XXXXXXXX or 2541XXXXXXXX.
    
    Supported input formats:
    - 0712345678 -> 254712345678
    - 0112345678 -> 254112345678
    - 254712345678 -> 254712345678
    - 254112345678 -> 254112345678
    - +254712345678 -> 254712345678
    - +254112345678 -> 254112345678
    - 712345678 -> 254712345678
    - 112345678 -> 254112345678
    """
    if not phone:
        raise InvalidPhoneNumberException("Phone number cannot be empty")

    # Strip spaces, dashes, plus signs, and quotes
    cleaned = re.sub(r"[\s\-\+\'\"]", "", str(phone).strip())

    # Match patterns
    if cleaned.startswith("0") and len(cleaned) == 10 and cleaned[1] in ("7", "1"):
        normalized = "254" + cleaned[1:]
    elif cleaned.startswith("254") and len(cleaned) == 12 and cleaned[3] in ("7", "1"):
        normalized = cleaned
    elif len(cleaned) == 9 and cleaned[0] in ("7", "1"):
        normalized = "254" + cleaned
    else:
        raise InvalidPhoneNumberException(
            f"Phone number '{phone}' is invalid. Must be a valid Kenyan mobile number (e.g. 07XXXXXXXX or 01XXXXXXXX)."
        )

    if not re.match(r"^254[71]\d{8}$", normalized):
        raise InvalidPhoneNumberException(f"Phone number '{phone}' failed validation check")

    return normalized
