#!/usr/bin/env python3
"""
Интерактивный CLI чат для DeepSeek API.

Зависимости:
    pip install httpx rich

Использование:
    python -m scripts.chat
"""

import asyncio
import json
import os
import sys
from pathlib import Path

# Пытаемся импортировать красоту, если нет - фоллбэк на print
try:
    import httpx
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.prompt import Prompt
    from rich.status import Status
    HAS_LIBS = True
except ImportError:
    HAS_LIBS = False


def load_api_key():
    """Загружает API ключ из .env или просит ввести."""
    # Search in current directory and project root (relative to this script)
    potential_paths = [
        Path(".env"),
        Path(__file__).parent.parent / ".env"
    ]
    
    api_key = "your-secret-key-1"  # Default fallback
    
    for env_path in potential_paths:
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("API_KEYS="):
                        keys = line.split("=", 1)[1].strip().split(",")
                        if keys:
                            api_key = keys[0].strip()
                        return api_key # Return immediately if found
    return api_key


async def chat_loop():
    if not HAS_LIBS:
        print("❌ Для работы скрипта нужны библиотеки: httpx и rich")
        print("👉 Установите их командой: pip install httpx rich")
        return

    console = Console()
    api_key = load_api_key()
    url = "http://localhost:8000/api/chat"
    
    console.print(Panel.fit(
        "[bold blue]DeepSeek Bypass CLI[/bold blue]\n"
        f"[dim]API URL: {url}[/dim]\n"
        "[dim]Для выхода введите 'exit' или 'quit'[/dim]",
        title="Welcome"
    ))

    # Проверка health check
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get("http://localhost:8000/api/health")
            resp.raise_for_status()
            status_data = resp.json()
            if not status_data.get("session_active"):
                console.print("[bold red]⚠️  Сессия DeepSeek не активна![/bold red]")
                console.print("   Запустите: [green]python -m scripts.login[/green]")
                return
    except Exception as e:
        console.print(f"[bold red]❌ Ошибка подключения к серверу: {e}[/bold red]")
        console.print("   Убедитесь что запущен: [green]uvicorn src.main:app --reload[/green]")
        return

    history = []

    while True:
        try:
            print() # Пустая строка для отступа
            user_input = Prompt.ask("[bold green]You[/bold green]")
            
            if user_input.lower() in ("exit", "quit"):
                console.print("[blue]Bye![/blue]")
                break
                
            if not user_input.strip():
                continue

            with console.status("[bold yellow]DeepSeek думает...[/bold yellow]", spinner="dots"):
                async with httpx.AsyncClient(timeout=120.0) as client:
                    response = await client.post(
                        url,
                        headers={"X-API-Key": api_key},
                        json={"prompt": user_input}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        answer = data.get("response", "")
                        
                        console.print("\n[bold purple]DeepSeek[/bold purple]:")
                        console.print(Markdown(answer))
                    elif response.status_code == 429:
                        console.print("[bold red]⏳ Слишком много запросов (Rate Limit)[/bold red]")
                    elif response.status_code == 503:
                         console.print("[bold red]⚠️  Сессия истекла.[/bold red] Запустите login script.")
                    else:
                        console.print(f"[bold red]Error {response.status_code}:[/bold red] {response.text}")

        except KeyboardInterrupt:
            console.print("\n[blue]Bye![/blue]")
            break
        except Exception as e:
            console.print(f"\n[bold red]Error:[/bold red] {e}")


if __name__ == "__main__":
    if not HAS_LIBS:
        print("❌ Ошибка: не установлены библиотеки httpx и rich")
        print("👉 Выполните: pip install httpx rich")
    else:
        try:
            asyncio.run(chat_loop())
        except KeyboardInterrupt:
            pass
