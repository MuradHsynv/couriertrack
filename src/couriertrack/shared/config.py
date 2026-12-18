from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ACTIVE_ORDER_STATUSES: frozenset[str] = frozenset({"ASSIGNED", "PICKED_UP", "IN_TRANSIT", "FAILED"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = (
        "postgresql+psycopg://courier:change_me_local_only@localhost:5432/couriertrack"
    )
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    LOG_LEVEL: str = "INFO"
    MAX_ACTIVE_ORDERS: int = 5
    MAX_ATTEMPTS: int = 3
    REQUIRE_AUTH: bool = False
    NOTIFICATION_WORKER_TOKEN: SecretStr = SecretStr("")
    LOCATION_RETENTION_SECONDS: int = Field(default=900, ge=120, le=86400)

    @property
    def secure_cookie(self) -> bool:
        return self.APP_ENV not in {"development", "test"}

    @property
    def auth_required(self) -> bool:
        return self.secure_cookie or self.REQUIRE_AUTH


settings = Settings()
