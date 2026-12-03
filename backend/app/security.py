from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from cryptography.fernet import Fernet
from app.config import settings


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(data: dict, expires_minutes: int | None = None) -> str:
    to_encode = data.copy()
    expire_delta = timedelta(minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.now(timezone.utc) + expire_delta
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def _get_fernet() -> Fernet:
    if not settings.FERNET_KEY:
        raise ValueError("FERNET_KEY is missing in .env")
    return Fernet(settings.FERNET_KEY.encode("utf-8"))


def encrypt_field(plain_text: str) -> str:
    fernet = _get_fernet()
    return fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")


def decrypt_field(cipher_text: str) -> str:
    fernet = _get_fernet()
    return fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
