"""Runtime configuration."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    rc_server_url: str = "https://platform.ringcentral.com"
    rc_client_id: str
    rc_client_secret: str
    rc_jwt: str
    output_dir: Path = Field(default=Path("data"))
    max_retries: int = Field(default=4, ge=1, le=10)
    retry_base_seconds: float = Field(default=2.0, gt=0)
