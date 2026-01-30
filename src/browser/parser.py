"""Парсинг ответов DeepSeek."""

import asyncio

from playwright.async_api import Page


async def wait_for_response_complete(page: Page, timeout: int = 120) -> bool:
    """
    Ожидает завершения генерации ответа DeepSeek.

    Args:
        page: страница браузера
        timeout: таймаут в секундах

    Returns:
        True если ответ получен, False если таймаут
    """
    # Стратегия:
    # 1. Ждём появления элемента с markdown (начало ответа)
    # 2. Ждём пока текст перестанет меняться в течение 5 секунд
    
    try:
        # Ждём появления контейнера ответа (таймаут 60 сек на случай очереди)
        last_message = page.locator('.ds-markdown').last
        await last_message.wait_for(state="attached", timeout=60000)
    except Exception:
        return False # Ответ так и не начался

    # Проверка стабильности текста
    start_stability_check = asyncio.get_event_loop().time()
    previous_text = ""
    stable_count = 0
    max_stable_checks = 10  # 5 секунд стабильности (10 * 0.5с)
    
    while (asyncio.get_event_loop().time() - start_stability_check) < timeout:
        try:
            current_text = await last_message.inner_text()
        except:
            current_text = ""
        
        if current_text and current_text == previous_text:
            stable_count += 1
            if stable_count >= max_stable_checks:
                return True
        else:
            stable_count = 0
            previous_text = current_text
            
        await asyncio.sleep(0.5)

    return False


async def extract_last_response(page: Page) -> str:
    """
    Извлекает последний ответ из чата DeepSeek.

    Args:
        page: страница браузера

    Returns:
        Текст последнего ответа
    """
    # Селекторы для сообщений ассистента
    assistant_selectors = [
        '.ds-markdown',  # Самый надежный селектор (содержит markdown)
        'div[class*="ds-markdown"]',
        'div[data-role="assistant"]',
        'div[class*="message"][class*="bot"]',
    ]

    for selector in assistant_selectors:
        try:
            # Ждём появления хотя бы одного элемента (таймаут 2 сек)
            try:
                await page.locator(selector).first.wait_for(state="attached", timeout=2000)
            except Exception:
                pass

            # Ищем все элементы
            messages = await page.locator(selector).all()

            if messages:
                # Берём последний
                last_message = messages[-1]
                
                # Ждём пока текст станет непустым (стриминг)
                for _ in range(10):
                    text = await last_message.inner_text()
                    if text and text.strip():
                         return text.strip()
                    await asyncio.sleep(0.5)

        except Exception:
            continue

    # Fallback: пробуем получить весь текст из области чата
    try:
        chat_area = page.locator('div[class*="chat"], main')
        text = await chat_area.inner_text()
        blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
        if blocks:
            # Ищем последний длинный блок (обычно ответ длиннее промпта)
            return blocks[-1]
    except Exception:
        pass

    return ""


async def send_prompt_to_chat(page: Page, prompt: str) -> None:
    """
    Отправляет промпт в чат DeepSeek.

    Args:
        page: страница браузера
        prompt: текст промпта
    """
    # Селекторы для поля ввода
    input_selectors = [
        'textarea[placeholder*="DeepSeek"]',  # Актуальный плейсхолдер
        'textarea[placeholder*="Message"]',
        'textarea[placeholder*="сообщение"]',
        'textarea[class*="input"]',
        "textarea",
    ]

    input_field = None
    for selector in input_selectors:
        try:
            locator = page.locator(selector).first
            if await locator.count() > 0:
                input_field = locator
                break
        except Exception:
            continue

    if not input_field:
        raise RuntimeError("Не найдено поле ввода")

    # Очищаем и вводим промпт
    await input_field.click()
    await input_field.fill(prompt)

    # Небольшая задержка перед отправкой
    await asyncio.sleep(0.3)

    # Отправляем Enter или кликаем кнопку Send
    send_selectors = [
        'button[data-testid="send-button"]',
        'button[class*="send"]',
        'button[aria-label*="Send"]',
    ]

    sent = False
    for selector in send_selectors:
        try:
            btn = page.locator(selector).first
            if await btn.count() > 0 and await btn.is_enabled():
                await btn.click()
                sent = True
                break
        except Exception:
            continue

    if not sent:
        # Fallback: отправляем через Enter
        await input_field.press("Enter")
