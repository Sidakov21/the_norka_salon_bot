from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    BOT_TOKEN: str
    ADMIN_IDS: str  # Меняем на str, чтобы спарсить вручную
    MANAGER_CHAT_ID: int | None = None
    ADMIN_USERNAME: str = "the_norka_admin"

    DB_PATH: str = "/data/bot.db"
    MEDIA_DIR: str = "media"
    TIMEZONE: str = "Europe/Moscow"
    LOG_LEVEL: str = "INFO"

    @property
    def admin_ids_list(self) -> list[int]:
        return [int(item.strip()) for item in self.ADMIN_IDS.split(",") if item.strip()]

    @field_validator("ADMIN_USERNAME", mode="before")
    @classmethod
    def strip_at_sign(cls, value: str) -> str:
        return str(value).lstrip("@").strip()

    @property
    def admin_url(self) -> str:
        return f"https://t.me/{self.ADMIN_USERNAME}"

    @property
    def media_path(self) -> Path:
        return Path(self.MEDIA_DIR)


settings = Settings()