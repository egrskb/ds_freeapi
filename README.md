# DeepSeek Bypass API

API сервис для взаимодействия с DeepSeek через headless браузер с anti-detection.

## Возможности

- 🔒 **Stealth режим** — обход детекции ботов (playwright-stealth + headless=new)
- 🔐 **API ключи** — аутентификация через X-API-Key header
- ⏱️ **Rate limiting** — ограничение запросов (настраивается)
- 💾 **Сессии** — сохранение cookies/localStorage как в Telethon

## Быстрый старт

### 1. Установка

```bash
cd ds_freeapi

# Создаём виртуальное окружение
python -m venv .venv
source .venv/bin/activate

# Устанавливаем зависимости
pip install -e .

# Устанавливаем браузер для Playwright
playwright install chromium
```

### 2. Настройка

```bash
# Копируем пример конфига
cp .env.example .env

# Редактируем .env
# API_KEYS=your-secret-key
# RATE_LIMIT=10/minute
```

### 3. Первый вход (интерактивный)

```bash
python -m scripts.login
```

Откроется браузер — войдите в аккаунт DeepSeek вручную.
После входа нажмите Enter в терминале.
Сессия сохранится в `session.json`.

### 4. Запуск API

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

## Использование API

### Health Check

```bash
curl http://localhost:8000/api/health
```

### Отправка промпта

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "X-API-Key: your-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Привет! Как дела?"}'
```

### Ответ

```json
{
  "response": "Привет! У меня всё хорошо, спасибо...",
  "model": "deepseek"
}
```

## API Endpoints

| Метод | Путь                  | Описание                    |
| ----- | --------------------- | --------------------------- |
| GET   | `/api/health`         | Проверка состояния          |
| POST  | `/api/chat`           | Отправка промпта            |
| POST  | `/api/session/save`   | Сохранить сессию            |
| POST  | `/api/session/reinit` | Переинициализировать сессию |

## Конфигурация (.env)

| Переменная         | Описание                    | По умолчанию                |
| ------------------ | --------------------------- | --------------------------- |
| `API_KEYS`         | Список ключей через запятую | `dev-key`                   |
| `RATE_LIMIT`       | Лимит запросов              | `10/minute`                 |
| `DEEPSEEK_URL`     | URL DeepSeek                | `https://chat.deepseek.com` |
| `BROWSER_HEADLESS` | Headless режим              | `true`                      |
| `SESSION_PATH`     | Путь к файлу сессии         | `session.json`              |

## Документация API

После запуска доступна по адресу: http://localhost:8000/docs
