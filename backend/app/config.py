from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    environment: str = "development"
    secret_key: str = "dev_secret_key_change_me"

    # Database
    database_url: str = "sqlite+aiosqlite:///./dataforge.db"
    sync_database_url: str = "sqlite:///./dataforge.db"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Anthropic
    anthropic_api_key: str = ""

    # Clerk
    clerk_secret_key: str = ""
    clerk_webhook_secret: str = ""

    # Storage
    artifacts_storage_path: str = "./artifacts"

    # App
    app_name: str = "DataForge AI"
    api_v1_prefix: str = "/api/v1"
    debug: bool = True

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
