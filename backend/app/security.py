import base64
import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet

from .config import settings


def hash_password(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def verify_password(p: str, h: str) -> bool:
    try:
        return bcrypt.checkpw(p.encode(), h.encode())
    except ValueError:
        return False


def create_token(user) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode({"sub": str(user.id), "org": str(user.org_id), "exp": exp}, settings.jwt_secret, algorithm="HS256")


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])


def _fernet() -> Fernet:
    key = settings.secret_encryption_key
    if not key:  # dev fallback: derive from JWT secret. Set SECRET_ENCRYPTION_KEY in real use.
        key = base64.urlsafe_b64encode(hashlib.sha256(settings.jwt_secret.encode()).digest()).decode()
    return Fernet(key)


def encrypt_secret(secret: bytes) -> str:
    return _fernet().encrypt(secret).decode()


def decrypt_secret(token: str) -> bytes:
    return _fernet().decrypt(token.encode())


def sha256_hex_str(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()
