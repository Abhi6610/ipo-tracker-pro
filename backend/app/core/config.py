import os
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "IPO Tracker Pro"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    TIMEZONE: str = "Asia/Kolkata"
    API_V1_PREFIX: str = "/api/v1"

    # Database (PostgreSQL recommended in production; SQLite supported locally)
    DATABASE_URL: str = "sqlite:///./ipo_tracker_pro.db"

    # Security & JWT
    JWT_SECRET_KEY: str = "dev-only-change-me-in-production-use-64-char-random-secret-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    FIELD_ENCRYPTION_KEY: str = ""

    # CORS
    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:3000,http://127.0.0.1:3000,"
        "https://ipo-tracker-pro2.ab6869shek.workers.dev"
    )

    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 180
    AUTH_RATE_LIMIT_PER_MINUTE: int = 30

    # Initial Admin Account Bootstrap (Change immediately in production via .env)
    DEFAULT_ADMIN_EMAIL: str = "admin@ipotrackerpro.app"
    DEFAULT_ADMIN_PASSWORD: str = "Admin@12345!"

    # Optional Google OAuth
    GOOGLE_OAUTH_CLIENT_ID: str = ""
    GOOGLE_OAUTH_CLIENT_SECRET: str = ""
    GOOGLE_OAUTH_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"

    # Live Market Data Synchronization
    DATA_PROVIDER_MODE: str = "live"
    SYNC_ENABLED: bool = True
    SYNC_INTERVAL_MINUTES: int = 30
    SYNC_CACHE_TTL_SECONDS: int = 300
    HTTP_TIMEOUT_SECONDS: float = 12.0
    HTTP_MAX_RETRIES: int = 2

    # 1. IPOAlerts.in (https://ipoalerts.in) - Returns 1 real IPO/status without key; full feed + GMP addon with key
    IPOALERTS_BASE_URL: str = "https://api.ipoalerts.in"
    IPOALERTS_API_KEY: str = ""
    IPOALERTS_ENABLE_GMP: bool = False

    # 2. Upstox Developer API v2 (https://upstox.com/developer/api-documentation)
    UPSTOX_BASE_URL: str = "https://api.upstox.com"
    UPSTOX_ACCESS_TOKEN: str = ""

    # 3. DalalOS REST API (https://dalalos.in)
    DALALOS_BASE_URL: str = "https://mcp.dalalos.in"
    DALALOS_API_KEY: str = ""

    # 4. Authorized Exchange / Financial / Market Data / Registrar APIs
    NSE_API_BASE_URL: str = ""
    NSE_API_KEY: str = ""
    BSE_API_BASE_URL: str = ""
    BSE_API_KEY: str = ""
    AUTHORIZED_FINANCIALS_API_URL: str = ""
    AUTHORIZED_FINANCIALS_API_KEY: str = ""
    AUTHORIZED_MARKET_DATA_API_URL: str = ""
    AUTHORIZED_MARKET_DATA_API_KEY: str = ""
    REGISTRAR_STATUS_API_URL: str = ""
    REGISTRAR_STATUS_API_KEY: str = ""

    @property
    def normalized_database_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            url = "postgresql+psycopg2://" + url[len("postgres://"):]
        elif url.startswith("postgresql://") and "+psycopg2" not in url and "+asyncpg" not in url:
            url = "postgresql+psycopg2://" + url[len("postgresql://"):]
        # Ensure SSL for remote Neon PostgreSQL connections
        if url.startswith("postgresql+psycopg2://") and "localhost" not in url and "127.0.0.1" not in url and "sslmode=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}sslmode=require"
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        origins: List[str] = []
        for raw in self.CORS_ORIGINS.split(","):
            origin = raw.strip().strip('"').strip("'").rstrip("/")
            if not origin or origin == "*":
                continue
            if not origin.startswith(("http://", "https://")):
                origin = f"https://{origin}"
            if origin not in origins:
                origins.append(origin)
        for default_origin in ("https://ipo-tracker-pro2.ab6869shek.workers.dev",):
            if default_origin not in origins:
                origins.append(default_origin)
        return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and "change-me" in settings.JWT_SECRET_KEY.lower():
        if not os.getenv("ALLOW_INSECURE_SECRET"):
            raise RuntimeError("JWT_SECRET_KEY must be set to a strong random value in production.")
    return settings
