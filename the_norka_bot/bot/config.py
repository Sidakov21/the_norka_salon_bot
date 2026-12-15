from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    BOT_TOKEN: str
    ADMIN_IDS: list[int] = []
    MANAGER_CHAT_ID: int
    ADMIN_USERNAME: str = "the_norka_admin"

    DB_PATH: str = "data/bot.db"
    MEDIA_DIR: str = "media"
    TIMEZONE: str = "Europe/Moscow"
    LOG_LEVEL: str = "INFO"

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, value: object) -> list[int]:
        if isinstance(value, list):
            return [int(item) for item in value]
        if isinstance(value, int):
            return [value]
        if isinstance(value, str):
            return [int(item.strip()) for item in value.split(",") if item.strip()]
        return []

    @field_validator("ADMIN_USERNAME", mode="before")
    @classmethod
    def strip_at_sign(cls, value: str) -> str:
        return value.lstrip("@").strip()

    @property
    def admin_url(self) -> str:
        return f"https://t.me/{self.ADMIN_USERNAME}"

    @property
    def media_path(self) -> Path:
        return Path(self.MEDIA_DIR)


settings = Settings()
