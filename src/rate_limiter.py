"""Rate limiting с slowapi."""

from slowapi import Limiter
from slowapi.util import get_remote_address

from src.config import get_settings

settings = get_settings()

# Limiter с ключом по IP адресу
limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit])
