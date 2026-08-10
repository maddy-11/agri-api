"""Application settings, loaded from the environment (.env supported)."""
from functools import lru_cache
from typing import Annotated, Any, List

from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- App -------------------------------------------------------------
    PROJECT_NAME: str = "Agri API"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development | staging | production
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 9000
    API_PREFIX: str = ""  # mobile contract uses unprefixed paths (/auth/me)
    LOG_LEVEL: str = "INFO"
    LOG_JSON: bool = False

    # --- Database --------------------------------------------------------
    DATABASE_URL: PostgresDsn = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/agri-api"
    )
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE: int = 1800
    DB_ECHO: bool = False

    # --- Security --------------------------------------------------------
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 30
    BCRYPT_ROUNDS: int = 12

    # --- CORS ------------------------------------------------------------
    CORS_ORIGINS: Annotated[List[str], NoDecode] = ["*"]

    # --- Domain ----------------------------------------------------------
    MOBILE_EMAIL_DOMAIN: str = "mobile.kehsan.pk"
    MAX_PHOTO_BYTES: int = 5 * 1024 * 1024
    OTP_TTL_MINUTES: int = 10

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, v: Any) -> Any:
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _force_asyncpg(cls, v: Any) -> Any:
        """Accept plain `postgresql://` URLs (as used in the deploy docs)."""
        if isinstance(v, str) and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    @property
    def sync_database_url(self) -> str:
        """psycopg2-style URL, used by Alembic."""
        return str(self.DATABASE_URL).replace("+asyncpg", "+psycopg2", 1)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
