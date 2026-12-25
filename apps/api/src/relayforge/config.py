from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_MARKERS = ("dev-only", "change-me", "RelayForge-Demo-Only")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    relayforge_env: str = "development"
    relayforge_log_level: str = "INFO"

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    access_token_ttl_seconds: int = 900
    refresh_token_ttl_seconds: int = 604800
    jwt_secret: str = "dev-only-change-me-relayforge-jwt-secret"
    jwt_issuer: str = "relayforge-local"
    jwt_audience: str = "relayforge-api"

    database_url: str = (
        "postgresql+psycopg://relayforge_app:dev-only-app-password@localhost:5433/relayforge"
    )
    migration_database_url: str = (
        "postgresql+psycopg://relayforge_migrator:dev-only-migrator-password@localhost:5433/relayforge"
    )
    redis_url: str = "redis://localhost:6379/0"

    seed_demo_data: bool = False
    demo_password: str = "RelayForge-Demo-Only-1"

    login_rate_limit: int = 10
    login_rate_window_seconds: int = 900

    temporal_address: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "relayforge-support"
    northstar_sim_url: str = "http://localhost:8090"
    approval_ttl_seconds: int = 86400
    outbox_poll_interval_seconds: float = 1.0
    credential_encryption_key: str = "ZGV2LW9ubHktcmVsYXlmb3JnZS1mZXJuZXQta2V5ISE="
    connector_dev_allowlist: str = (
        "localhost:8090,127.0.0.1:8090,simulations:8090,localhost:5433,127.0.0.1:5433,localhost:5432,127.0.0.1:5432,postgres:5432"
    )
    csv_upload_dir: str = "var/csv-uploads"
    customer_pg_host: str = "localhost"
    customer_pg_port: int = 5433
    customer_pg_database: str = "customer_ops"
    customer_pg_user: str = "customer_reader"
    customer_pg_password: str = "dev-only-customer-reader-password"
    connector_rate_limit: int = 120
    connector_rate_window_seconds: int = 60

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.relayforge_env.lower() == "production"

    @model_validator(mode="after")
    def reject_development_secrets_in_production(self) -> "Settings":
        if not self.is_production:
            return self
        suspects = [
            self.jwt_secret,
            self.database_url,
            self.migration_database_url,
            self.demo_password,
            self.credential_encryption_key,
            self.customer_pg_password,
        ]
        if any(marker in value for value in suspects for marker in DEV_MARKERS):
            raise ValueError(
                "Production mode refuses development secrets. Set unique JWT, database, and demo values."
            )
        if self.credential_encryption_key == "ZGV2LW9ubHktcmVsYXlmb3JnZS1mZXJuZXQta2V5ISE=":
            raise ValueError("Production mode refuses the development credential encryption key.")
        if self.seed_demo_data:
            raise ValueError("Production mode refuses SEED_DEMO_DATA=true.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
