# Multi-LLM Chatbot Backend

다중 LLM 제공업체를 지원하는 FastAPI 기반 챗봇 백엔드 애플리케이션입니다.

## 📁 프로젝트 구조

```
.
├── main.py                     # FastAPI 애플리케이션 진입점
├── requirements.txt            # Python 의존성 패키지 목록
├── .env                       # 환경 변수 (API 키, 설정)
├── .gitignore                 # Git 무시 파일 목록
├── .venv/                     # Python 가상환경
│
├── app/                       # 메인 애플리케이션 폴더
│   ├── __init__.py
│   ├── api/                   # API 라우터
│   │   ├── __init__.py
│   │   └── v1/               # API v1 엔드포인트
│   │       └── __init__.py
│   ├── core/                 # 핵심 설정 및 보안
│   │   └── __init__.py
│   ├── models/               # 데이터베이스 모델
│   │   └── __init__.py
│   ├── services/             # 비즈니스 로직 서비스
│   │   └── __init__.py
│   ├── utils/                # 유틸리티 함수
│   │   └── __init__.py
│   └── providers/            # LLM 제공업체별 구현
│       ├── __init__.py
│       ├── openai/           # OpenAI (ChatGPT)
│       ├── gemini/           # Google Gemini
│       ├── anthropic/        # Anthropic (Claude)
│       ├── grok/             # X.AI (Grok)
│       ├── deepseek/         # DeepSeek
│       └── openrouter/       # OpenRouter
│
├── data/                     # 데이터 저장소
│   └── users/               # 사용자별 데이터베이스
│
├── tests/                    # 테스트
│   ├── __init__.py
│   ├── unit/                # 단위 테스트
│   │   └── __init__.py
│   └── integration/         # 통합 테스트
│       └── __init__.py
│
├── static/                   # 정적 파일 (CSS, JS, 이미지)
└── templates/               # HTML 템플릿 (필요시)
```

## 🚀 시작하기

### 1. 가상환경 활성화
```bash
source .venv/bin/activate  # macOS/Linux
# 또는
.venv\Scripts\activate     # Windows
```

### 2. 의존성 설치
```bash
pip install -r requirements.txt
```

### 3. 환경 변수 설정
`.env` 파일에서 API 키들을 설정하세요:
```bash
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
# ... 기타 API 키들
```

### 4. 서버 실행
```bash
python main.py
```

서버가 `http://localhost:8000`에서 실행됩니다.

## 📋 지원 LLM 제공업체

- **OpenAI**: GPT-4o-mini
- **Google Gemini**: Gemini-2.5-flash 
- **Anthropic**: Claude-3.5-sonnet
- **X.AI**: Grok-beta
- **DeepSeek**: DeepSeek-chat
- **OpenRouter**: 다양한 모델 지원

## 🛠️ 개발 가이드

### 폴더별 역할

- **`app/api/`**: FastAPI 라우터 및 엔드포인트 정의
- **`app/core/`**: 설정, 보안, 인증 등 핵심 기능
- **`app/models/`**: SQLAlchemy 데이터베이스 모델
- **`app/services/`**: 비즈니스 로직 및 서비스 계층
- **`app/utils/`**: 공통 유틸리티 함수
- **`app/providers/`**: LLM 제공업체별 클라이언트 구현
- **`data/`**: 사용자별 SQLite 데이터베이스 파일
- **`tests/`**: 단위 테스트 및 통합 테스트

### API 문서
서버 실행 후 `http://localhost:8000/docs`에서 Swagger UI를 통해 API 문서를 확인할 수 있습니다.

## 🔧 설정

환경 변수는 `.env` 파일에서 관리됩니다:
- `LLM_PROVIDER`: 사용할 기본 LLM 제공업체
- `SERVER_HOST`, `SERVER_PORT`: 서버 설정
- `DATABASE_URL`: 데이터베이스 연결 설정
- `REDIS_URL`: Redis 연결 설정 (세션 관리용)