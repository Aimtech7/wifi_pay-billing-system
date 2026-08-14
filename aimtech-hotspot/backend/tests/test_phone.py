import pytest
from app.core.phone import normalize_kenyan_phone, InvalidPhoneNumberException

def test_phone_normalization_valid():
    assert normalize_kenyan_phone("0712345678") == "254712345678"
    assert normalize_kenyan_phone("0112345678") == "254112345678"
    assert normalize_kenyan_phone("254712345678") == "254712345678"
    assert normalize_kenyan_phone("254112345678") == "254112345678"
    assert normalize_kenyan_phone("+254712345678") == "254712345678"
    assert normalize_kenyan_phone("+254112345678") == "254112345678"
    assert normalize_kenyan_phone("712345678") == "254712345678"
    assert normalize_kenyan_phone("112345678") == "254112345678"

def test_phone_normalization_invalid():
    with pytest.raises(InvalidPhoneNumberException):
        normalize_kenyan_phone("12345")

    with pytest.raises(InvalidPhoneNumberException):
        normalize_kenyan_phone("0912345678")

    with pytest.raises(InvalidPhoneNumberException):
        normalize_kenyan_phone("invalid_phone")
