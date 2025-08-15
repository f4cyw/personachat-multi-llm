# Google Gemini Imagen API Documentation

**최종 업데이트**: 2025-08-15  
**모델**: Imagen 3/4 via Gemini API

## 개요

Google의 Imagen 3/4는 Gemini API를 통해 접근 가능한 최첨단 이미지 생성 모델입니다. 높은 품질의 이미지 생성과 다양한 예술 스타일을 지원합니다.

## 모델 정보

### 사용 가능한 모델
1. **Imagen 3 Fast**: `imagen-3-fast-generate-001`
   - 빠른 생성 속도
   - 표준 품질
   - $0.03 per image

2. **Imagen 3 Standard**: `imagen-3-generate-001`  
   - 높은 품질
   - 더 정교한 디테일
   - $0.04 per image

3. **Imagen 4**: `imagen-4-generate-001`
   - 최고 품질
   - 최신 모델
   - $0.08 per image

### Gemini 2.0 Flash Image Generation
**모델명**: `gemini-2.0-flash-preview-image-generation`
- Gemini의 내장 이미지 생성 기능
- 텍스트와 이미지의 맥락적 연관성 강화
- 대화형 이미지 편집 지원

## 주요 특징

### 품질 및 스타일
- 사진 같은 현실감부터 인상주의 풍경, 추상 구성, 애니메이션 캐릭터까지
- 아티팩트 없는 시각적으로 매력적인 이미지
- 다양한 예술 스타일 지원

### 안전성
- 모든 생성 이미지에 SynthID 워터마크 자동 포함
- AI 생성 이미지 식별 가능
- 잘못된 정보 및 오인 방지

## API 사용법

### Gemini API 방식 (권장)
```python
import google.generativeai as genai

genai.configure(api_key="your-api-key")

model = genai.GenerativeModel(
    model_name='gemini-2.0-flash-preview-image-generation'
)

response = model.generate_content(
    contents=["Generate an image of a young Korean woman..."],
    generation_config=genai.GenerationConfig(
        response_modalities=['TEXT', 'IMAGE']
    )
)
```

### REST API 방식
```python
import aiohttp

url = "https://generativelanguage.googleapis.com/v1beta/models/imagen-3-fast-generate-001:generateContent"

payload = {
    "contents": [{
        "parts": [{
            "text": "Your image description here"
        }]
    }],
    "generationConfig": {
        "response_modalities": ["TEXT", "IMAGE"]
    }
}

async with aiohttp.ClientSession() as session:
    async with session.post(f"{url}?key={api_key}", json=payload) as response:
        result = await response.json()
```

## 지원 매개변수

### 이미지 설정
- **aspect_ratio**: `"1:1"`, `"9:16"`, `"16:9"`, `"3:4"`, `"4:3"`
- **generation_count**: 1-8 (한 번에 생성할 이미지 수)
- **seed**: 재현 가능한 결과를 위한 시드값

### 텍스트 설정  
- **prompt**: 이미지 설명 텍스트
- **negative_prompt**: 제외하고 싶은 요소들
- **language**: 최적 성능 언어 (영어, 스페인어, 일본어, 중국어, 힌디어)

## 가격 정보 (2025년 공식)

| 모델 | 가격 | 특징 |
|------|------|------|
| Imagen 3 Fast | $0.03/image | 빠른 생성 |
| Imagen 3 Standard | $0.04/image | 고품질 |  
| Imagen 4 | $0.08/image | 최고 품질 |
| Gemini 2.0 Flash | $0.05/image | 맥락적 생성 |

## 사용 모드

### 1. 텍스트-이미지 생성
```python
prompt = """
A young Korean woman with soft features, 
wearing a cream sweater in a cozy cafe, 
natural lighting, photorealistic style
"""

response = model.generate_content([prompt])
```

### 2. 이미지 편집  
```python
# 기존 이미지와 함께 편집 요청
response = model.generate_content([
    "Change the sweater color to blue",
    {"inline_data": {"mime_type": "image/jpeg", "data": base64_image}}
])
```

### 3. 대화형 편집
```python
# 다중 턴 대화로 점진적 편집
chat = model.start_chat()
response1 = chat.send_message(["Create a portrait of a woman"])
response2 = chat.send_message(["Make her smile more"])
```

## 언어 지원

### 최적 성능 언어
1. **English**: 가장 높은 품질과 정확도
2. **Spanish (Mexico)**: 라틴 아메리카 문화 반영
3. **Japanese**: 아시아 문화 및 미학 이해  
4. **Chinese**: 중화권 문화 컨텍스트
5. **Hindi**: 인도 문화 요소 포함

## 응답 처리

### 성공 응답 구조
```python
# Gemini API 응답
if response.candidates:
    for part in response.candidates[0].content.parts:
        if part.inline_data:
            image_data = part.inline_data.data  # Base64
            mime_type = part.inline_data.mime_type
```

### 오류 처리
- **SAFETY**: 안전 정책 위반으로 생성 중단
- **RECITATION**: 저작권 문제로 생성 제한
- **OTHER**: 기타 기술적 문제

## 제한사항 및 고려사항

### 기술적 제한
- 오디오/비디오 입력 지원 안 함
- 이미지 생성이 항상 트리거되지 않을 수 있음
- 일부 지역에서 가용성 제한

### 콘텐츠 정책
- 유해하거나 부적절한 콘텐츠 생성 금지
- 실존 인물의 얼굴 생성 제한
- 저작권 보호 콘텐츠 생성 금지

## 모범 사례

### 효과적인 프롬프트 작성
1. **구체적이고 상세한 설명**: 색상, 조명, 구도, 스타일 명시
2. **문화적 맥락 고려**: 지역별 특성과 문화 요소 포함
3. **예술 스타일 지정**: "photorealistic", "impressionist", "anime" 등
4. **품질 키워드 사용**: "high quality", "detailed", "professional"

### 예시 프롬프트
```text
A young Korean woman, 24 years old, with soft oval face and gentle smile,
large almond-shaped brown eyes, shoulder-length wavy dark brown hair,
wearing cream colored knit sweater, sitting in cozy neighborhood cafe,
natural soft lighting through window, warm atmosphere, photorealistic style,
high quality, professional photography, depth of field, Korean beauty aesthetics
```

## Gemini vs Imagen 선택 가이드

### Gemini 이미지 생성을 선택하는 경우:
- 맥락적 연관성이 중요한 경우
- 텍스트와 이미지의 통합 작업
- 대화형 이미지 편집이 필요한 경우

### Imagen을 선택하는 경우:  
- 높은 품질의 사진 같은 이미지 필요
- 전문적인 예술 스타일링 요구
- 단일 이미지 생성에 집중

## 참고 링크
- Google AI Developer Documentation: https://ai.google.dev/gemini-api/docs/image-generation
- Imagen Documentation: https://ai.google.dev/gemini-api/docs/imagen  
- Google Developers Blog: https://developers.googleblog.com/en/imagen-3-arrives-in-the-gemini-api/