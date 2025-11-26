"""Application configuration"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Environment
    ENVIRONMENT: str = Field(default="production")
    DEBUG: bool = Field(default=False)
    LOG_LEVEL: str = Field(default="INFO")
    
    # Application
    APP_NAME: str = Field(default="Dev2Production Bot")
    SECRET_KEY: str = Field(default="dev-secret-key-change-in-production-min-32-chars")
    
    # Telegram
    TELEGRAM_BOT_TOKEN: str = Field(..., min_length=40)
    TELEGRAM_WEBHOOK_SECRET: str = Field(default="default-webhook-secret-change-me-32chars")
    TELEGRAM_WEBHOOK_URL: str = Field(...)
    AGENT_GROUP_CHAT_ID: Optional[int] = Field(default=None)
    
    # LongCat.chat API (Primary)
    LONGCAT_API_KEY: Optional[str] = Field(default=None)
    LONGCAT_BASE_URL: str = Field(default="https://api.longcat.chat/openai")
    LONGCAT_MODEL: str = Field(default="LongCat-Flash-Chat")
    LONGCAT_MAX_TOKENS: int = Field(default=1000)
    LONGCAT_TIMEOUT: int = Field(default=30)
    LONGCAT_TEMPERATURE: float = Field(default=0.7)
    
    # Google Gemini API (Fallback)
    GEMINI_API_KEY: Optional[str] = Field(default=None)
    GEMINI_BASE_URL: str = Field(default="https://generativelanguage.googleapis.com/v1beta")
    GEMINI_MODEL: str = Field(default="gemini-2.5-flash")  # Free tier model (Nov 2025)
    GEMINI_MAX_TOKENS: int = Field(default=500)
    GEMINI_TIMEOUT: int = Field(default=30)
    GEMINI_TEMPERATURE: float = Field(default=0.7)
    
    # Rate Limiting
    RATE_LIMIT_PER_HOUR: int = Field(default=60)
    RATE_LIMIT_PER_DAY: int = Field(default=500)
    
    # LLM Quotas
    LLM_SESSION_LIMIT: int = Field(default=10)
    LLM_DAILY_LIMIT: int = Field(default=50)
    LLM_DAILY_BUDGET_USD: float = Field(default=100.0)
    
    @validator("TELEGRAM_BOT_TOKEN")
    def validate_telegram_token(cls, v):
        """Validate Telegram bot token format"""
        if not v or len(v) < 40:
            raise ValueError("Invalid Telegram bot token")
        return v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        # Don't fail if .env doesn't exist
        env_file_required = False


# Global settings instance
settings = Settings()
