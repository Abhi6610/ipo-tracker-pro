import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings

# Optional bcrypt import (installed via requirements.txt)
try:
    import bcrypt  # type: ignore

    _HAS_BCRYPT = True
except Exception:
    _HAS_BCRYPT = False


def hash_password(password: str) -> str:
    """Hash a password using bcrypt (preferred) or salted scrypt."""
    if _HAS_BCRYPT:
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"$scrypt${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Constant-time password verification supporting bcrypt and scrypt hashes."""
    if not plain_password or not hashed_password:
        return False
    try:
        if hashed_password.startswith("$2"):
            if not _HAS_BCRYPT:
                return False
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
        if hashed_password.startswith("$scrypt$"):
            _, _, salt_b64, dk_b64 = hashed_password.split("$", 3)
            salt = base64.b64decode(salt_b64)
            expected = base64.b64decode(dk_b64)
            actual = hashlib.scrypt(plain_password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=len(expected))
            return hmac.compare_digest(actual, expected)
    except Exception:
        return False
    return False


def _get_fernet() -> Fernet:
    """Return a Fernet instance derived from FIELD_ENCRYPTION_KEY or JWT_SECRET_KEY."""
    settings = get_settings()
    key = settings.FIELD_ENCRYPTION_KEY.strip()
    if key:
        return Fernet(key.encode("utf-8"))
    # Deterministic fallback key derived from JWT_SECRET_KEY for local dev convenience
    digest = hashlib.sha256(settings.JWT_SECRET_KEY.encode("utf-8")).digest()
    derived = base64.urlsafe_b64encode(digest)
    return Fernet(derived)


def encrypt_sensitive_field(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    f = _get_fernet()
    return f.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_sensitive_field(ciphertext: Optional[str]) -> Optional[str]:
    if not ciphertext:
        return None
    try:
        f = _get_fernet()
        return f.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return None


def hash_identifier_for_uniqueness(value: str) -> str:
    """Salted HMAC-SHA256 digest used for duplicate checks without storing plaintext."""
    settings = get_settings()
    normalized = value.strip().upper()
    return hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        normalized.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def mask_pan(pan: str) -> str:
    """Mask Indian PAN (e.g., ABCDE1234F -> ABCDE****F)."""
    cleaned = re.sub(r"\s+", "", pan.upper())
    if len(cleaned) != 10:
        if len(cleaned) <= 4:
            return "*" * len(cleaned)
        return cleaned[:2] + "*" * (len(cleaned) - 4) + cleaned[-2:]
    return f"{cleaned[:5]}****{cleaned[-1]}"


def mask_demat(demat_number: str) -> str:
    """Mask Demat BO/Account number (e.g., 1208160012345678 -> 1208****5678)."""
    cleaned = re.sub(r"\s+", "", demat_number.upper())
    if len(cleaned) <= 8:
        return "*" * max(0, len(cleaned) - 4) + cleaned[-4:]
    return f"{cleaned[:4]}{'*' * (len(cleaned) - 8)}{cleaned[-4:]}"


def mask_upi(upi_id: Optional[str]) -> Optional[str]:
    """Mask UPI ID (e.g., abhishek.kumar@okaxis -> ab****@okaxis)."""
    if not upi_id or "@" not in upi_id:
        return None
    handle, domain = upi_id.split("@", 1)
    if len(handle) <= 2:
        masked_handle = "*" * len(handle)
    else:
        masked_handle = f"{handle[:2]}{'*' * min(6, len(handle) - 2)}"
    return f"{masked_handle}@{domain}"


def validate_pan_format(pan: str) -> bool:
    return bool(re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]$", pan.strip().upper()))


def create_access_token(subject: str, extra_claims: Optional[Dict[str, Any]] = None) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
