"""API Key аутентификация."""

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from src.config import get_settings

# Header для API ключа
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    """
    Проверяет API ключ из заголовка X-API-Key.

    Raises:
        HTTPException: если ключ отсутствует или невалидный
    """
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required. Use X-API-Key header.",
        )

    settings = get_settings()
    if api_key not in settings.api_keys_list:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )

    return api_key
