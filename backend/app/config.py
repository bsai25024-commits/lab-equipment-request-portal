import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Lab Equipment Request Portal")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    SERVER_IP: str = os.getenv("SERVER_IP", "127.0.0.1")

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://lab_user:lab_pass123@127.0.0.1:5432/lab_portal_db",
    )

    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "change-me-in-env")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "false").lower() == "true"

    FERNET_KEY: str = os.getenv("FERNET_KEY", "")

    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@lab.edu.pk")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "Admin@1234")


settings = Settings()
