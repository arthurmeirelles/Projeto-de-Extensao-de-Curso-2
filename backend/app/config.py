from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="HR_",
        extra="ignore",
    )

    db_user: str = "postgres"
    db_password: str                     # required — fails fast if .env missing
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "employees"

    cors_origins: list[str] = [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()