"""
FastAPI 챗봇 애플리케이션 메인 진입점
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import os
from dotenv import load_dotenv

# 환경 변수 로드
load_dotenv()

# FastAPI 앱 인스턴스 생성
app = FastAPI(
    title="Multi-LLM Chatbot API",
    description="다중 LLM 제공업체를 지원하는 챗봇 API - 구조화된 출력 전용",
    version="1.0.0"
)

# API 라우터 포함
from app.api import api_v1_router
app.include_router(api_v1_router, prefix="/api")

# 정적 파일 서빙 (frontend 폴더)
app.mount("/static", StaticFiles(directory="frontend"), name="static")

# CORS 설정
cors_origins = os.getenv("CORS_ORIGINS", '["http://localhost:3000"]')
app.add_middleware(
    CORSMiddleware,
    allow_origins=eval(cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """헬스 체크 엔드포인트"""
    return {"message": "Multi-LLM Chatbot API is running!"}

@app.get("/health")
async def health_check():
    """상태 확인"""
    return {"status": "healthy"}

if __name__ == "__main__":
    # 서버 설정
    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", 8000))
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )