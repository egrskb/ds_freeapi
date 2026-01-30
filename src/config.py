"""Конфигурация приложения через pydantic-settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения из переменных окружения."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API ключи (через запятую)
    api_keys: str = "ddsnmvds-332sdsvd-123cas-csa31"

    # Rate limiting
    rate_limit: str = "10/minute"

    # DeepSeek
    deepseek_url: str = "https://chat.deepseek.com"

    # Браузер
    browser_headless: bool = True

    # Путь к файлу сессии
    session_path: str = "session.json"

    @property
    def api_keys_list(self) -> list[str]:
        """Возвращает список API ключей."""
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]


@lru_cache
def get_settings() -> Settings:
    """Возвращает кэшированные настройки."""
    return Settings()
