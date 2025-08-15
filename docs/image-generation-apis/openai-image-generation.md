# OpenAI Image Generation API Documentation

**최종 업데이트**: 2025-08-15  
**모델**: gpt-image-1 (GPT-4o 이미지 생성)

## 개요

OpenAI의 최신 이미지 생성 모델 `gpt-image-1`은 GPT-4o 프레임워크에 내장되어 있으며, 기존 DALL-E 3보다 향상된 품질과 멀티모달 통합을 제공합니다.

## 주요 특징

### 모델 정보
- **모델명**: `gpt-image-1`
- **기반**: GPT-4o multimodal framework  
- **품질**: DALL-E 3 대비 향상된 이미지 품질
- **해상도**: 최대 4096×4096 픽셀 지원
- **워터마크**: SynthID 워터마크 자동 포함

### DALL-E 3와의 차이점
- 스타일 수정자나 품질 설정을 별도로 받지 않음
- 텍스트 프롬프트와 크기 선택만으로 고품질 이미지 생성
- 대화형 및 반복적 워크플로에 더 적합
- GPT-4o와의 통합으로 향후 확장성 향상

## API 사용법

### 기본 요청
```python
import openai

client = openai.AsyncOpenAI(api_key="your-api-key")

response = await client.images.generate(
    model="gpt-image-1",
    prompt="A detailed description of the image you want",
    size="1024x1024",
    quality="standard",
    n=1
)

image_url = response.data[0].url
```

### 지원 매개변수
- **model**: `"gpt-image-1"`
- **prompt**: 이미지 설명 텍스트 (최대 4000자)
- **size**: `"1024x1024"`, `"1024x1792"`, `"1792x1024"`
- **quality**: `"standard"`, `"hd"`  
- **n**: 생성할 이미지 수 (1-10)

## 가격 정보 (2025년 예상)

| 크기 | Standard | HD |
|------|----------|-----|
| 1024×1024 | $0.040 | $0.080 |
| 1024×1792 | $0.080 | $0.160 |
| 1792×1024 | $0.080 | $0.160 |

*실제 가격은 OpenAI 공식 사이트에서 확인하세요.

## 사용 제한사항

### 콘텐츠 정책
- 성인 콘텐츠 금지
- 폭력적이거나 혐오 콘텐츠 금지  
- 공인이나 실존 인물 생성 제한
- 저작권 침해 콘텐츠 금지

### 기술적 제한
- 텍스트가 포함된 이미지 생성에 한계
- 정확한 손 또는 얼굴 디테일에 제약
- 매우 구체적인 레이아웃 요구사항 처리에 한계

## 모범 사례

### 효과적인 프롬프트 작성
1. **구체적 설명**: 색상, 스타일, 조명, 구도 등을 명확히 기술
2. **예술 스타일**: "photorealistic", "oil painting", "digital art" 등 스타일 지정
3. **품질 키워드**: "high quality", "detailed", "professional" 등 추가
4. **분위기 설정**: 감정이나 분위기를 설명하는 형용사 사용

### 예시 프롬프트
```text
A young Korean woman with soft oval face, large almond-shaped brown eyes, 
shoulder-length dark brown wavy hair, fair porcelain skin, gentle smile, 
wearing a cream knit sweater, sitting at a cozy cafe table with natural 
lighting streaming through windows, photorealistic style, high quality, 
professional photography, depth of field, warm atmosphere
```

## 응답 처리

### 성공 응답 구조
```python
{
    "data": [
        {
            "url": "https://oaidalleapiprodscus.blob.core.windows.net/...",
            "revised_prompt": "Enhanced version of your original prompt"
        }
    ]
}
```

### 오류 처리
- **400**: 잘못된 요청 매개변수
- **401**: 인증 실패
- **429**: 요청 한도 초과  
- **500**: 서버 내부 오류

## 보안 및 준수사항

### 워터마크
- 모든 생성 이미지에 SynthID 워터마크 자동 포함
- AI 생성 이미지임을 식별할 수 있도록 함
- 딥페이크 및 허위정보 방지에 기여

### 데이터 보안
- 생성된 이미지 URL은 1시간 후 만료
- 프롬프트 데이터는 30일 후 삭제
- GDPR 및 기타 데이터 보호 규정 준수

## 참고 링크
- OpenAI Platform Documentation: https://platform.openai.com/docs
- GPT-4o Image Generation Blog: https://openai.com/index/introducing-4o-image-generation/
- Usage Guidelines: https://platform.openai.com/docs/usage-policies