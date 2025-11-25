"""Health check endpoints"""
from fastapi import APIRouter
from src.core.logging import get_logger
from src.core.config import settings

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
    }
