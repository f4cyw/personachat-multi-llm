"""
PersonaChat FastAPI 메인 애플리케이션
웹 GUI와 API 서버 통합
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
from pathlib import Path

from app.api.chat_routes import router as chat_router

# FastAPI 앱 생성
app = FastAPI(
    title="PersonaChat API",
    description="AI 페르소나 채팅 시스템",
    version="1.0.0"
)

# CORS 미들웨어 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 개발용, 프로덕션에서는 특정 도메인만 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 라우터 등록
app.include_router(chat_router)

# 정적 파일 서빙 (프론트엔드)
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

# 루트 경로에서 HTML 파일 서빙
@app.get("/")
async def root():
    """메인 페이지 (웹 GUI)"""
    frontend_file = frontend_path / "index.html"
    if frontend_file.exists():
        return FileResponse(str(frontend_file))
    else:
        return {"message": "PersonaChat API Server", "docs": "/docs"}

# 헬스 체크
@app.get("/health")
async def health_check():
    """서버 상태 확인"""
    return {
        "status": "healthy",
        "service": "PersonaChat API",
        "version": "1.0.0"
    }

# 서버 정보
@app.get("/info")
async def server_info():
    """서버 정보"""
    return {
        "service": "PersonaChat",
        "version": "1.0.0",
        "description": "AI 페르소나 채팅 시스템",
        "features": [
            "다중 LLM 제공업체 지원",
            "페르소나 기반 대화",
            "이미지 프롬프트 생성",
            "비용 추적",
            "PostgreSQL + pgvector"
        ],
        "endpoints": {
            "web_gui": "/",
            "api_docs": "/docs",
            "chat": "/api/chat/send",
            "personas": "/api/personas",
            "stats": "/api/stats/{user_id}"
        }
    }

if __name__ == "__main__":
    import uvicorn
    
    # 개발 서버 실행
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )