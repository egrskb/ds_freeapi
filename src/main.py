"""FastAPI приложение для DeepSeek Bypass API."""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.auth import verify_api_key
from src.browser.session import DeepSeekSession, get_session
from src.config import get_settings
from src.models import ErrorResponse, HealthResponse, PromptRequest, PromptResponse
from src.rate_limiter import limiter

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle менеджер приложения."""
    logger.info("🚀 Запуск DeepSeek Bypass API...")

    # Инициализация сессии при старте
    session = await get_session()
    if session.is_session_saved():
        logger.info("📂 Найдена сохранённая сессия, инициализирую...")
        if await session.initialize():
            logger.info("✅ Сессия успешно загружена")
        else:
            logger.warning("⚠️  Сессия недействительна, требуется повторный вход")
    else:
        logger.warning("⚠️  Сессия не найдена. Запустите: python -m scripts.login")

    yield

    # Закрытие сессии при остановке
    logger.info("🛑 Остановка сервера...")
    await session.close()


# FastAPI приложение
app = FastAPI(
    title="DeepSeek Bypass API",
    description="API для обхода DeepSeek через headless браузер со stealth режимом",
    version="0.1.0",
    lifespan=lifespan,
)

# Rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
async def root():
    """Редирект на документацию."""
    return {"message": "DeepSeek Bypass API", "docs": "/docs"}


@app.get(
    "/api/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Проверка состояния сервиса",
)
async def health_check():
    """Возвращает статус сервиса и состояние сессии."""
    session = await get_session()
    return HealthResponse(
        status="ok",
        session_active=session.page is not None,
    )


@app.post(
    "/api/chat",
    response_model=PromptResponse,
    responses={
        401: {"model": ErrorResponse, "description": "API key required"},
        403: {"model": ErrorResponse, "description": "Invalid API key"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
        503: {"model": ErrorResponse, "description": "Session not ready"},
    },
    tags=["Chat"],
    summary="Отправить промпт в DeepSeek",
)
@limiter.limit(get_settings().rate_limit)
async def chat(
    request: Request,
    body: PromptRequest,
    api_key: str = Depends(verify_api_key),
):
    """
    Отправляет промпт в DeepSeek и возвращает ответ.

    Требует валидный API ключ в заголовке `X-API-Key`.
    """
    session = await get_session()

    # Проверяем инициализирована ли сессия
    if session.page is None:
        if not await session.initialize():
            return JSONResponse(
                status_code=503,
                content={"detail": "Сессия не инициализирована. Запустите: python -m scripts.login"},
            )

    try:
        logger.info(f"📨 Получен запрос: {body.prompt[:50]}...")

        response_text = await session.send_prompt(body.prompt)

        logger.info(f"✅ Ответ получен: {response_text[:50]}...")

        return PromptResponse(response=response_text)

    except TimeoutError as e:
        logger.error(f"⏱️ Таймаут: {e}")
        return JSONResponse(
            status_code=504,
            content={"detail": str(e)},
        )

    except RuntimeError as e:
        logger.error(f"❌ Ошибка: {e}")
        return JSONResponse(
            status_code=500,
            content={"detail": str(e)},
        )

    except Exception as e:
        logger.exception(f"💥 Неожиданная ошибка: {e}")
        return JSONResponse(
            status_code=500,
            content={"detail": f"Внутренняя ошибка: {e}"},
        )


@app.post(
    "/api/session/save",
    tags=["Session"],
    summary="Сохранить текущую сессию",
)
async def save_session(api_key: str = Depends(verify_api_key)):
    """Сохраняет текущую сессию браузера (cookies + localStorage)."""
    session = await get_session()
    await session.save_session()
    return {"message": "Сессия сохранена"}


@app.post(
    "/api/session/reinit",
    tags=["Session"],
    summary="Переинициализировать сессию",
)
async def reinit_session(api_key: str = Depends(verify_api_key)):
    """Закрывает и заново инициализирует сессию браузера."""
    session = await get_session()
    await session.close()

    if await session.initialize():
        return {"message": "Сессия переинициализирована"}
    else:
        return JSONResponse(
            status_code=503,
            content={"detail": "Не удалось инициализировать сессию"},
        )
