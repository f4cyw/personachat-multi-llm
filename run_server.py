#!/usr/bin/env python3
"""
PersonaChat 웹 서버 실행 스크립트
"""

import uvicorn
import sys
import os
from pathlib import Path

# 현재 디렉토리를 Python 경로에 추가
sys.path.insert(0, str(Path(__file__).parent))

def main():
    """서버 실행"""
    print("🚀 PersonaChat 웹 서버 시작")
    print("=" * 50)
    print("📱 웹 GUI: http://localhost:8000")
    print("📚 API 문서: http://localhost:8000/docs")
    print("🔧 서버 정보: http://localhost:8000/info")
    print("=" * 50)
    
    try:
        # FastAPI 앱 실행
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info",
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n🛑 서버가 종료되었습니다.")
    except Exception as e:
        print(f"❌ 서버 시작 실패: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()