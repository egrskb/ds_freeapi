"""Stealth конфигурация браузера с anti-detection."""

from playwright.async_api import Browser, BrowserContext, async_playwright
from playwright_stealth import Stealth

from src.config import get_settings


async def create_stealth_context(
    storage_state: str | None = None,
) -> tuple[Browser, BrowserContext]:
    """
    Создаёт браузер и контекст с anti-detection настройками.

    Args:
        storage_state: путь к файлу сессии (cookies + localStorage)

    Returns:
        tuple[Browser, BrowserContext]: браузер и контекст
    """
    settings = get_settings()

    # Stealth конфигурация
    stealth = Stealth(
        navigator_languages_override=("ru-RU", "ru", "en-US", "en"),
        init_scripts_only=True,
    )

    # Playwright instance
    playwright = await async_playwright().start()

    # Запуск браузера с anti-detection флагами
    browser = await playwright.chromium.launch(
        headless=settings.browser_headless,
        args=[
            "--headless=new",  # Новый headless режим, сложнее детектить
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--window-size=1920,1080",
        ],
    )

    # Создание контекста с реалистичными настройками
    context_options = {
        "user_agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "viewport": {"width": 1920, "height": 1080},
        "locale": "ru-RU",
        "timezone_id": "Europe/Moscow",
        "permissions": ["geolocation"],
        "color_scheme": "dark",
    }

    # Восстановление сессии если есть
    if storage_state:
        context_options["storage_state"] = storage_state

    context = await browser.new_context(**context_options)

    # Применяем stealth к контексту
    await stealth.apply_stealth_async(context)

    return browser, context


async def close_browser(browser: Browser) -> None:
    """Закрывает браузер и освобождает ресурсы."""
    if browser:
        await browser.close()
