#!/usr/bin/env python3
"""
Интерактивный скрипт входа в DeepSeek.

Запускает браузер в видимом режиме для ручного входа в аккаунт.
После входа сохраняет сессию для дальнейшего использования.

Использование:
    python -m scripts.login
"""

import asyncio
import sys
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from playwright.async_api import async_playwright
from playwright_stealth import Stealth

from src.config import get_settings


async def interactive_login():
    """
    Запускает браузер для ручного входа в DeepSeek.

    Аналог первого запуска Telethon — нужно ввести учётные данные один раз,
    после чего сессия сохраняется для последующих запусков.
    """
    settings = get_settings()
    session_path = Path(settings.session_path)

    print("=" * 60)
    print("🔐 DeepSeek Interactive Login")
    print("=" * 60)
    print()

    if session_path.exists():
        print(f"⚠️  Файл сессии уже существует: {session_path}")
        answer = input("Перезаписать? (y/N): ").strip().lower()
        if answer != "y":
            print("Отменено.")
            return
        print()

    print("📝 Инструкция:")
    print("   1. Сейчас откроется браузер с DeepSeek")
    print("   2. Войдите в свой аккаунт любым способом")
    print("   3. После успешного входа вернитесь в терминал")
    print("   4. Нажмите Enter для сохранения сессии")
    print()
    input("Нажмите Enter чтобы открыть браузер...")

    # Stealth конфигурация
    stealth = Stealth(
        navigator_languages_override=("ru-RU", "ru", "en-US", "en"),
        init_scripts_only=True,
    )

    async with stealth.use_async(async_playwright()) as p:
        # Запускаем ВИДИМЫЙ браузер для ручного входа
        browser = await p.chromium.launch(
            headless=False,  # ВАЖНО: видимый режим!
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--start-maximized",
            ],
        )

        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 900},
            locale="ru-RU",
            timezone_id="Europe/Moscow",
        )

        page = await context.new_page()

        print()
        print("🌐 Открываю DeepSeek...")
        await page.goto(settings.deepseek_url, wait_until="networkidle")

        print()
        print("=" * 60)
        print("👆 Браузер открыт! Войдите в аккаунт DeepSeek")
        print("=" * 60)
        print()

        # Ждём ввода от пользователя
        input("✅ После входа нажмите Enter здесь...")

        # Сохраняем сессию
        await context.storage_state(path=str(session_path))

        print()
        print(f"💾 Сессия сохранена в: {session_path}")
        print()
        print("✨ Готово! Теперь можно запускать API сервер:")
        print("   uvicorn src.main:app --reload")
        print()

        await browser.close()


def main():
    """Entry point."""
    try:
        asyncio.run(interactive_login())
    except KeyboardInterrupt:
        print("\n\n❌ Отменено пользователем")
        sys.exit(1)


if __name__ == "__main__":
    main()
