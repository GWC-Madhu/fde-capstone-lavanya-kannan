"""Settings, read from environment variables or the .env file. No secrets live in the code."""

from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        extra="ignore",
        hide_input_in_errors=True,  # never print a key in an error message
    )

    # No defaults: the app refuses to start without its keys.
    agent_api_key: SecretStr = Field(min_length=20)
    admin_api_key: SecretStr = Field(min_length=20)

    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'tickets.db').as_posix()}"
    cors_origins: list[str] = ["http://localhost:3000"]

    @model_validator(mode="after")
    def keys_must_differ(self):
        if self.agent_api_key == self.admin_api_key:
            raise ValueError("AGENT_API_KEY and ADMIN_API_KEY must be different")
        return self


settings = Settings()
