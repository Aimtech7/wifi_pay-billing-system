import base64
import hashlib
from cryptography.fernet import Fernet
from app.core.config import settings
from app.core.logging import logger

def _get_fernet_key() -> bytes:
    """Derives a deterministic 32-byte Base64 URL-safe Fernet key from settings.SECRET_KEY."""
    raw_key = getattr(settings, "ROUTER_ENCRYPTION_KEY", None) or settings.SECRET_KEY
    digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)

def encrypt_secret(plain_text: str) -> str:
    """Encrypts a plaintext string into a Fernet token string."""
    if not plain_text:
        return ""
    try:
        fernet = Fernet(_get_fernet_key())
        encrypted_bytes = fernet.encrypt(plain_text.encode("utf-8"))
        return encrypted_bytes.decode("utf-8")
    except Exception as e:
        logger.error(f"[CRYPTO] Failed to encrypt secret: {str(e)}")
        raise RuntimeError("Secret encryption failed") from e

def decrypt_secret(cipher_text: str) -> str:
    """Decrypts a Fernet token string back to plaintext."""
    if not cipher_text:
        return ""
    try:
        fernet = Fernet(_get_fernet_key())
        decrypted_bytes = fernet.decrypt(cipher_text.encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except Exception as e:
        logger.error(f"[CRYPTO] Failed to decrypt secret: {str(e)}")
        raise RuntimeError("Secret decryption failed") from e
