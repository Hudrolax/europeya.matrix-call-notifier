from __future__ import annotations

from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    synapse_db_dsn: str = Field(alias="SYNAPSE_DB_DSN")
    synapse_base_url: str = Field(alias="SYNAPSE_BASE_URL")
    local_server_name: str = Field(alias="LOCAL_SERVER_NAME")

    synapse_admin_user: str | None = Field(default=None, alias="SYNAPSE_ADMIN_USER")
    synapse_admin_password: str | None = Field(default=None, alias="SYNAPSE_ADMIN_PASSWORD")
    synapse_admin_access_token: str | None = Field(default=None, alias="SYNAPSE_ADMIN_ACCESS_TOKEN")

    poll_interval_seconds: float = Field(default=3.0, alias="POLL_INTERVAL_SECONDS")
    batch_size: int = Field(default=100, alias="BATCH_SIZE")
    request_timeout_seconds: float = Field(default=10.0, alias="REQUEST_TIMEOUT_SECONDS")
    app_state_db_path: str = Field(default="/app/var/state.db", alias="APP_STATE_DB_PATH")
    notice_msgtype: str = Field(default="m.text", alias="NOTICE_MSGTYPE")
    notice_body_template: str = Field(
        default="В Matrix поступает входящий звонок от {caller}. Откройте Element X, чтобы принять вызов.",
        alias="NOTICE_BODY_TEMPLATE",
    )
    bootstrap_from_stream_ordering: int | None = Field(default=None, alias="BOOTSTRAP_FROM_STREAM_ORDERING")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @model_validator(mode="after")
    def validate_admin_auth(self) -> "Settings":
        if self.synapse_admin_access_token:
            return self

        if self.synapse_admin_user and self.synapse_admin_password:
            return self

        raise ValueError(
            "Configure either SYNAPSE_ADMIN_ACCESS_TOKEN or both SYNAPSE_ADMIN_USER and SYNAPSE_ADMIN_PASSWORD."
        )

    @property
    def normalized_synapse_base_url(self) -> str:
        return self.synapse_base_url.rstrip("/")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
