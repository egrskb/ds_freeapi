"""Управление сессией DeepSeek."""

import asyncio
import json
import logging
from pathlib import Path

from playwright.async_api import Browser, BrowserContext, Page

from src.browser.parser import (
    extract_last_response,
    send_prompt_to_chat,
    wait_for_response_complete,
)
from src.browser.stealth import close_browser, create_stealth_context
from src.config import get_settings

logger = logging.getLogger(__name__)


class DeepSeekSession:
    """
    Управляет сессией браузера для взаимодействия с DeepSeek.

    Аналог session файла в Telethon — сохраняет cookies и localStorage
    для повторного использования без логина.
    """

    def __init__(self):
        self.settings = get_settings()
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None
        self._lock = asyncio.Lock()

    @property
    def session_path(self) -> Path:
        """Путь к файлу сессии."""
        return Path(self.settings.session_path)

    def is_session_saved(self) -> bool:
        """Проверяет существует ли сохранённая сессия."""
        return self.session_path.exists()

    async def initialize(self) -> bool:
        """
        Инициализирует сессию: загружает сохранённую или создаёт новую.

        Returns:
            True если сессия активна и готова к работе
        """
        async with self._lock:
            if self.page is not None:
                return True

            storage_state = str(self.session_path) if self.is_session_saved() else None

            try:
                self.browser, self.context = await create_stealth_context(storage_state)
                self.page = await self.context.new_page()

                # Переходим на DeepSeek
                await self.page.goto(self.settings.deepseek_url, wait_until="networkidle")

                # Проверяем залогинены ли мы
                if await self._is_logged_in():
                    logger.info("Сессия активна, пользователь залогинен")
                    return True
                else:
                    logger.warning("Сессия не активна или истекла")
                    return False

            except Exception as e:
                logger.error(f"Ошибка инициализации сессии: {e}")
                await self.close()
                return False

    async def _is_logged_in(self) -> bool:
        """Проверяет залогинен ли пользователь."""
        if not self.page:
            return False

        try:
            # Ждём немного для загрузки страницы
            await asyncio.sleep(2)

            # Проверяем URL — DeepSeek редиректит на /sign_in если не залогинен
            current_url = self.page.url
            logger.debug(f"Current URL: {current_url}")

            if "/sign_in" in current_url or "/login" in current_url:
                logger.debug("Detected login page URL, user not logged in")
                return False

            # Проверяем наличие элементов страницы логина (ds-* компоненты)
            login_page_indicators = [
                'input.ds-input__input[placeholder*="телефон"]',
                'input.ds-input__input[placeholder*="phone"]',
                'input.ds-input__input[placeholder*="email"]',
                'button.ds-basic-button--primary:has-text("Войти")',
                'button.ds-basic-button--primary:has-text("Sign")',
            ]

            for selector in login_page_indicators:
                try:
                    if await self.page.locator(selector).count() > 0:
                        logger.debug(f"Found login indicator: {selector}")
                        return False
                except Exception:
                    continue

            # Проверяем наличие элементов чата (залогинен)
            chat_indicators = [
                'textarea#chat-input',
                'textarea[id*="chat"]',
                'div[class*="chat-input"]',
                'div[class*="input-container"]',
            ]

            for selector in chat_indicators:
                try:
                    if await self.page.locator(selector).count() > 0:
                        logger.debug(f"Found chat indicator: {selector}")
                        return True
                except Exception:
                    continue

            # Если URL не содержит sign_in и мы на chat.deepseek.com — скорее всего залогинен
            if "chat.deepseek.com" in current_url and "/sign_in" not in current_url:
                logger.debug("On main chat URL without /sign_in, assuming logged in")
                return True

            return False

        except Exception as e:
            logger.error(f"Ошибка проверки авторизации: {e}")
            return False

    async def send_prompt(self, prompt: str, timeout: int = 120) -> str:
        """
        Отправляет промпт в DeepSeek и возвращает ответ.

        Args:
            prompt: текст промпта
            timeout: таймаут ожидания ответа в секундах

        Returns:
            Текст ответа от DeepSeek
        """
        async with self._lock:
            if not self.page:
                raise RuntimeError("Сессия не инициализирована")

            if not await self._is_logged_in():
                raise RuntimeError("Пользователь не авторизован")

            # Создаём новый чат для чистого контекста
            await self._start_new_chat()

            # Отправляем промпт
            await send_prompt_to_chat(self.page, prompt)

            # Ждём завершения генерации
            if not await wait_for_response_complete(self.page, timeout):
                raise TimeoutError(f"Таймаут ожидания ответа ({timeout}с)")

            # Извлекаем ответ
            response = await extract_last_response(self.page)

            if not response:
                # Debug: сохраняем HTML страницы
                debug_path = "debug_response.html"
                content = await self.page.content()
                with open(debug_path, "w", encoding="utf-8") as f:
                    f.write(content)
                logger.error(f"Saved debug HTML to {debug_path}")
                
                raise RuntimeError("Не удалось извлечь ответ")

            return response

    async def _start_new_chat(self) -> None:
        """Начинает новый чат для чистого контекста."""
        if not self.page:
            return

        try:
            # Пробуем найти кнопку нового чата
            new_chat_selectors = [
                'button[class*="new-chat"]',
                'a[href*="new"]',
                'div[class*="new-chat"]',
            ]

            for selector in new_chat_selectors:
                try:
                    btn = self.page.locator(selector).first
                    if await btn.count() > 0:
                        await btn.click()
                        await asyncio.sleep(1)
                        return
                except Exception:
                    continue

            # Если кнопка не найдена, просто обновляем страницу
            await self.page.goto(self.settings.deepseek_url, wait_until="networkidle")
            await asyncio.sleep(1)

        except Exception as e:
            logger.warning(f"Не удалось начать новый чат: {e}")

    async def save_session(self) -> None:
        """Сохраняет текущую сессию (cookies + localStorage)."""
        if self.context:
            await self.context.storage_state(path=str(self.session_path))
            logger.info(f"Сессия сохранена в {self.session_path}")

    async def close(self) -> None:
        """Закрывает браузер и освобождает ресурсы."""
        self.page = None
        self.context = None

        if self.browser:
            await close_browser(self.browser)
            self.browser = None


# Глобальный экземпляр сессии
_session: DeepSeekSession | None = None


async def get_session() -> DeepSeekSession:
    """Возвращает глобальный экземпляр сессии."""
    global _session
    if _session is None:
        _session = DeepSeekSession()
    return _session
