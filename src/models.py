"""Pydantic модели для API."""

from pydantic import BaseModel, Field


class PromptRequest(BaseModel):
    """Запрос с промптом для DeepSeek."""

    prompt: str = Field(..., min_length=1, max_length=32000, description="Текст промпта")


class PromptResponse(BaseModel):
    """Ответ от DeepSeek."""

    response: str = Field(..., description="Текст ответа")
    model: str = Field(default="deepseek", description="Модель")


class HealthResponse(BaseModel):
    """Ответ health check."""

    status: str = "ok"
    session_active: bool = False


class ErrorResponse(BaseModel):
    """Ответ с ошибкой."""

    detail: str
