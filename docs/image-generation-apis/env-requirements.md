# 이미지 생성 서비스 환경 설정 요구사항

## .env 파일에 추가해야 할 환경 변수

### 1. OpenAI 설정
```bash
# OpenAI API 키 (gpt-image-1 모델 접근용)
OPENAI_API_KEY=your_openai_api_key_here

# OpenAI 조직 ID (선택사항)
OPENAI_ORG_ID=your_org_id_here
```

### 2. Google Gemini/Imagen 설정  
```bash
# Google Gemini API 키 (Imagen 3/4 및 Gemini 2.0 Flash 접근용)
GEMINI_API_KEY=your_gemini_api_key_here

# Imagen 3 로케일 설정 (en, es-MX, ja, zh, hi)
IMAGEN_LOCALE=en

# Imagen 3 모델 티어 (fast, standard, premium)
IMAGEN_MODEL_TIER=standard

# Imagen 3 안전 필터링 레벨 (low, medium, high)
IMAGEN_SAFETY_LEVEL=medium
```

### 3. 이미지 저장 설정 (선택사항)
```bash
# 로컬 이미지 저장 경로
IMAGE_SAVE_PATH=./generated_images

# 이미지 저장 최대 크기 (MB)
IMAGE_MAX_SIZE_MB=10

# 이미지 자동 저장 여부
AUTO_SAVE_IMAGES=true
```

### 4. 지역/언어별 최적화 설정 (선택사항)
```bash
# 주 사용 언어 (한국어 사용자를 위한 설정)
PRIMARY_LANGUAGE=ko

# 이미지 설명 번역 활성화 (한국어→영어 자동 번역)
AUTO_TRANSLATE_PROMPTS=true

# 문화적 컨텍스트 자동 추가 (한국 문화 요소)
ADD_CULTURAL_CONTEXT=true
```

### 5. 비용 모니터링 설정 (선택사항)
```bash
# 일일 최대 이미지 생성 비용 (USD)
DAILY_IMAGE_COST_LIMIT=10.00

# 비용 알림 임계값 (USD)  
COST_ALERT_THRESHOLD=5.00

# 비용 추적 활성화
ENABLE_COST_TRACKING=true
```

## API 키 획득 방법

### OpenAI API 키 생성
1. [OpenAI Platform](https://platform.openai.com) 접속
2. 계정 로그인 후 'API Keys' 섹션으로 이동
3. '+ Create new secret key' 클릭
4. 키 이름 입력 후 생성
5. **중요**: 생성된 키는 즉시 복사 (다시 볼 수 없음)

### Google Gemini API 키 생성
1. [Google AI Studio](https://aistudio.google.com) 접속
2. Google 계정으로 로그인
3. 'Get API key' 버튼 클릭  
4. 새 프로젝트 생성 또는 기존 프로젝트 선택
5. API 키 생성 및 복사

## 필수 의존성 패키지

```bash
# Python 패키지 설치
pip install openai>=1.40.0
pip install aiohttp>=3.8.0
pip install python-dotenv>=1.0.0

# Google AI 패키지 (선택사항 - 고급 기능용)
pip install google-generativeai>=0.5.0
```

## 환경 변수 검증 코드

```python
import os
from dotenv import load_dotenv

def validate_image_generation_env():
    """이미지 생성 환경 변수 검증"""
    load_dotenv()
    
    # 필수 API 키 확인
    openai_key = os.getenv('OPENAI_API_KEY')
    gemini_key = os.getenv('GEMINI_API_KEY')
    
    print("🔍 환경 변수 검증 결과:")
    print("-" * 30)
    
    if openai_key:
        print("✅ OPENAI_API_KEY: 설정됨")
    else:
        print("❌ OPENAI_API_KEY: 누락됨")
    
    if gemini_key:
        print("✅ GEMINI_API_KEY: 설정됨")
    else:
        print("❌ GEMINI_API_KEY: 누락됨")
    
    # 선택사항 설정 확인
    optional_vars = [
        'IMAGE_SAVE_PATH',
        'IMAGEN_LOCALE',
        'IMAGEN_MODEL_TIER', 
        'PRIMARY_LANGUAGE',
        'DAILY_IMAGE_COST_LIMIT',
        'ENABLE_COST_TRACKING'
    ]
    
    print("\n📋 선택사항 설정:")
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {value}")
        else:
            print(f"⚪ {var}: 설정되지 않음 (기본값 사용)")
    
    # 검증 결과
    if openai_key and gemini_key:
        print("\n🎉 모든 필수 환경 변수가 설정되었습니다!")
        return True
    else:
        print("\n⚠️ 일부 필수 환경 변수가 누락되었습니다.")
        return False

if __name__ == "__main__":
    validate_image_generation_env()
```

## 예시 .env 파일

```bash
# PersonaChat 이미지 생성 설정
# ================================

# 기존 LLM 설정
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 이미지 생성 추가 설정  
IMAGE_SAVE_PATH=./generated_images
AUTO_SAVE_IMAGES=true
IMAGE_MAX_SIZE_MB=10

# Imagen 3 특수 설정
IMAGEN_LOCALE=ko
IMAGEN_MODEL_TIER=standard
IMAGEN_SAFETY_LEVEL=medium

# 지역/언어별 최적화
PRIMARY_LANGUAGE=ko
AUTO_TRANSLATE_PROMPTS=true
ADD_CULTURAL_CONTEXT=true

# 비용 모니터링
DAILY_IMAGE_COST_LIMIT=10.00
COST_ALERT_THRESHOLD=5.00
ENABLE_COST_TRACKING=true

# 데이터베이스 (기존)
DATABASE_URL=postgresql://username:password@localhost:5432/personachat_dev
```

## 보안 주의사항

⚠️ **중요**: API 키는 절대 Git에 커밋하지 마세요!

1. `.env` 파일이 `.gitignore`에 포함되어 있는지 확인
2. API 키는 환경 변수로만 관리
3. 프로덕션 환경에서는 보안 볼트 서비스 사용 권장
4. API 키 노출 시 즉시 재생성

## 테스트 방법

환경 설정 완료 후 다음 명령어로 테스트:

```bash
cd /path/to/personachat
source .venv/bin/activate
python test_image_generation.py
```

정상 동작 시 두 이미지 파일이 생성됩니다:
- `test_openai_image.jpg`  
- `test_gemini_image.jpg`