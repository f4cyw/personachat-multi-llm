"""
PersonaChat API 패키지
"""

from fastapi import APIRouter
from .chat_routes import router as chat_router

# API v1 라우터 생성
api_v1_router = APIRouter(prefix="/v1")

# 채팅 라우터 포함
api_v1_router.include_router(chat_router)

__all__ = ["api_v1_router"]