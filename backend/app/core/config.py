from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    # Application
    app_name: str = "Research Task Analytics API"
    api_prefix: str = "/api"
    forecast_aggregation_mode: Literal["sql", "python"] = "sql"

    # PostgreSQL (single source of truth)
    postgres_user: str = "research_user"
    postgres_password: str = "change_me_in_local_env"
    postgres_db: str = "research_tasks"
    postgres_test_db: str = "research_tasks_test"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # Optional full URL override (e.g., for hosted platforms like Render.com)
    database_url: str | None = None

    # Security
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # CORS (comma-separated origins)
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def build_database_url(self, database_name: str | None = None) -> URL | str:
        if self.database_url and database_name is None:
            return self.database_url
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=database_name or self.postgres_db,
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()