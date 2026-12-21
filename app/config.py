"""Runtime configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"
    require_auth: bool = True
    api_key: str = "local-dev-key"
    service_identity: str = "workflow-api"

    database_url: str = ""

    gemini_mode: str = "mock"
    google_cloud_project: str = ""
    vertex_location: str = "us-central1"
    gemini_model: str = "gemini-2.0-flash"

    secret_manager_project: str = ""
    api_key_secret_id: str = ""

    pubsub_project: str = ""
    pubsub_topic: str = ""

    decision_latency_budget_ms: int = 80


@lru_cache
def get_settings() -> Settings:
    return Settings()


def reset_settings() -> None:
    get_settings.cache_clear()
