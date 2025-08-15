"""
API v1 (¤À
"""

from fastapi import APIRouter
from .chat import router as chat_router

# v1 API |°0 Ý1
api_v1_router = APIRouter(prefix="/v1")

# X |°0 ìh
api_v1_router.include_router(chat_router)

__all__ = ["api_v1_router"]