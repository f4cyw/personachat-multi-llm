"""
이미지 생성 서비스 테스트 구현
- OpenAI gpt-image-1 (GPT-4o 이미지 생성)  
- Google Imagen 3/4 (Gemini API)
"""

import asyncio
import os
import time
import json
from typing import Dict, Any, Optional
from decimal import Decimal
import aiohttp
import openai
from dotenv import load_dotenv

# 환경 변수 로드
load_dotenv()


class ImageGenerationService:
    """이미지 생성 서비스 - OpenAI 및 Gemini 지원"""
    
    def __init__(self):
        """초기화"""
        # OpenAI 클라이언트 초기화
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if openai_api_key:
            self.openai_client = openai.AsyncOpenAI(api_key=openai_api_key)
            print("✅ OpenAI 클라이언트 초기화 완료")
        else:
            self.openai_client = None
            print("⚠️ OPENAI_API_KEY가 설정되지 않음")
        
        # Gemini 설정
        self.gemini_api_key = os.getenv('GEMINI_API_KEY')
        if self.gemini_api_key:
            print("✅ Gemini API 키 확인 완료")
        else:
            print("⚠️ GEMINI_API_KEY가 설정되지 않음")
    
    async def generate_openai_image(self, 
                                   prompt: str, 
                                   size: str = "1024x1024",
                                   quality: str = "hd") -> Dict[str, Any]:
        """
        OpenAI gpt-image-1 모델로 이미지 생성
        
        Args:
            prompt: 이미지 생성 프롬프트
            size: 이미지 크기 ("1024x1024", "1024x1792", "1792x1024")
            quality: 품질 ("standard", "hd")
        
        Returns:
            생성 결과 딕셔너리
        """
        if not self.openai_client:
            return {
                "success": False,
                "error": "OpenAI 클라이언트가 초기화되지 않음"
            }
        
        start_time = time.time()
        request_id = f"openai_img_{int(time.time() * 1000)}"
        
        try:
            print(f"🖼️ OpenAI gpt-image-1으로 이미지 생성 시작...")
            print(f"   프롬프트: {prompt[:100]}...")
            print(f"   크기: {size}, 품질: {quality}")
            
            # OpenAI Images API 호출
            response = await self.openai_client.images.generate(
                model="gpt-image-1",  # 최신 GPT-4o 이미지 생성 모델
                prompt=prompt,
                size=size,
                quality=quality,  # "standard", "hd"
                n=1
            )
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # 응답 처리
            if response.data:
                image_data = response.data[0]
                image_url = image_data.url
                revised_prompt = getattr(image_data, 'revised_prompt', prompt)
                
                # 비용 계산 (2025년 기준 예상 가격)
                cost = self._calculate_openai_cost(size, quality)
                
                print(f"✅ OpenAI 이미지 생성 완료")
                print(f"   처리 시간: {processing_time}ms")
                print(f"   예상 비용: ${cost:.4f}")
                print(f"   이미지 URL: {image_url}")
                
                return {
                    "success": True,
                    "image_url": image_url,
                    "revised_prompt": revised_prompt,
                    "original_prompt": prompt,
                    "model": "gpt-image-1",
                    "provider": "openai",
                    "size": size,
                    "quality": quality,
                    "cost_usd": cost,
                    "processing_time_ms": processing_time,
                    "request_id": request_id
                }
            else:
                return {
                    "success": False,
                    "error": "OpenAI에서 빈 응답을 받음"
                }
                
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            print(f"❌ OpenAI 이미지 생성 실패: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "openai",
                "processing_time_ms": processing_time,
                "request_id": request_id
            }
    
    async def generate_gemini_image(self, 
                                   prompt: str, 
                                   aspect_ratio: str = "1:1") -> Dict[str, Any]:
        """
        Google Gemini 2.0 Flash로 이미지 생성
        
        Args:
            prompt: 이미지 생성 프롬프트
            aspect_ratio: 가로세로 비율 ("1:1", "9:16", "16:9", "3:4", "4:3")
        
        Returns:
            생성 결과 딕셔너리
        """
        if not self.gemini_api_key:
            return {
                "success": False,
                "error": "Gemini API 키가 설정되지 않음"
            }
        
        start_time = time.time()
        request_id = f"gemini_img_{int(time.time() * 1000)}"
        
        try:
            model_name = "gemini-2.0-flash-preview-image-generation"
            print(f"🖼️ Gemini {model_name}로 이미지 생성 시작...")
            print(f"   프롬프트: {prompt[:100]}...")
            print(f"   가로세로 비율: {aspect_ratio}")
            
            # Gemini 2.0 Flash 이미지 생성 API 사용
            model_name = "gemini-2.0-flash-preview-image-generation"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
            
            # 요청 페이로드 - Gemini 2.0 Flash 이미지 생성
            payload = {
                "contents": [{
                    "parts": [{
                        "text": prompt
                    }]
                }],
                "generationConfig": {
                    "responseModalities": ["TEXT", "IMAGE"]  # 필수: 텍스트와 이미지 응답 모두 요청
                }
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            # HTTP 요청
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{url}?key={self.gemini_api_key}", 
                    json=payload, 
                    headers=headers
                ) as response:
                    response_data = await response.json()
            
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"🔍 Gemini 응답: {response_data}")
            
            # 응답 처리
            if 'candidates' in response_data and response_data['candidates']:
                candidate = response_data['candidates'][0]
                
                # 이미지 데이터 확인
                if 'content' in candidate and 'parts' in candidate['content']:
                    parts = candidate['content']['parts']
                    
                    # 이미지 파트 찾기
                    image_part = None
                    for part in parts:
                        if 'inlineData' in part and part['inlineData']['mimeType'].startswith('image/'):
                            image_part = part
                            break
                    
                    if image_part:
                        # Base64 이미지 데이터 추출
                        image_data = image_part['inlineData']['data']
                        mime_type = image_part['inlineData']['mimeType']
                        
                        # 비용 계산 (2025년 기준 예상 가격)
                        cost = self._calculate_gemini_cost(model_name)
                        
                        print(f"✅ Gemini 이미지 생성 완료")
                        print(f"   처리 시간: {processing_time}ms")
                        print(f"   예상 비용: ${cost:.4f}")
                        print(f"   MIME 타입: {mime_type}")
                        print(f"   이미지 데이터 크기: {len(image_data)} bytes (base64)")
                        
                        return {
                            "success": True,
                            "image_data": image_data,  # Base64 인코딩된 이미지
                            "mime_type": mime_type,
                            "original_prompt": prompt,
                            "model": model_name,
                            "provider": "gemini",
                            "aspect_ratio": aspect_ratio,
                            "cost_usd": cost,
                            "processing_time_ms": processing_time,
                            "request_id": request_id
                        }
                    else:
                        return {
                            "success": False,
                            "error": "Gemini 응답에서 이미지 데이터를 찾을 수 없음",
                            "raw_response": response_data
                        }
                else:
                    return {
                        "success": False,
                        "error": "Gemini 응답 형식 오류",
                        "raw_response": response_data
                    }
            else:
                return {
                    "success": False,
                    "error": "Gemini에서 빈 응답을 받음",
                    "raw_response": response_data
                }
                
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            print(f"❌ Gemini 이미지 생성 실패: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "gemini",
                "processing_time_ms": processing_time,
                "request_id": request_id
            }
    
    def _calculate_openai_cost(self, size: str, quality: str) -> float:
        """OpenAI 이미지 생성 비용 계산"""
        # 2025년 예상 가격 (실제 가격은 OpenAI 공식 문서 확인 필요)
        base_costs = {
            "1024x1024": 0.04,
            "1024x1792": 0.08,
            "1792x1024": 0.08
        }
        
        base_cost = base_costs.get(size, 0.04)
        
        # HD 품질은 2배
        if quality == "hd":
            base_cost *= 2
        
        return base_cost
    
    def _calculate_gemini_cost(self, model: str) -> float:
        """Gemini 이미지 생성 비용 계산"""
        # 2025년 Gemini API 가격 (공식 문서 기준)
        costs = {
            "gemini-2.0-flash-preview-image-generation": 0.05,  # Gemini 2.0 Flash 이미지 생성
            "imagen-3-fast-generate-001": 0.03,                 # Imagen 3 Fast
            "imagen-3-generate-001": 0.04,                      # Imagen 3 Standard
            "imagen-4-generate-001": 0.08                       # Imagen 4
        }
        
        return costs.get(model, 0.05)
    
    async def save_image_locally(self, result: Dict[str, Any], filename: str) -> str:
        """생성된 이미지를 로컬에 저장"""
        try:
            if result["provider"] == "openai" and "image_url" in result:
                # OpenAI - URL에서 다운로드
                async with aiohttp.ClientSession() as session:
                    async with session.get(result["image_url"]) as response:
                        if response.status == 200:
                            image_data = await response.read()
                            
                            # 파일 저장
                            with open(filename, 'wb') as f:
                                f.write(image_data)
                            
                            print(f"✅ OpenAI 이미지 저장 완료: {filename}")
                            return filename
                        else:
                            print(f"❌ 이미지 다운로드 실패: HTTP {response.status}")
                            return None
            
            elif result["provider"] == "gemini" and "image_data" in result:
                # Gemini - Base64 데이터 디코딩
                import base64
                
                image_data = base64.b64decode(result["image_data"])
                
                # 파일 저장
                with open(filename, 'wb') as f:
                    f.write(image_data)
                
                print(f"✅ Gemini 이미지 저장 완료: {filename}")
                return filename
            else:
                print(f"❌ 지원되지 않는 이미지 형식")
                return None
                
        except Exception as e:
            print(f"❌ 이미지 저장 실패: {e}")
            return None


async def test_image_generation():
    """이미지 생성 서비스 테스트"""
    service = ImageGenerationService()
    
    # 테스트 프롬프트
    test_prompt = "Young Korean woman with soft oval face, large almond-shaped brown eyes, shoulder-length dark brown wavy hair, fair porcelain skin, gentle smile, wearing cream knit sweater, sitting at cafe table, natural lighting, photorealistic, high quality"
    
    print("=" * 60)
    print("🧪 이미지 생성 서비스 테스트 시작")
    print("=" * 60)
    
    # 1. OpenAI gpt-image-1 테스트
    print("\n1️⃣ OpenAI gpt-image-1 테스트")
    print("-" * 40)
    
    openai_result = await service.generate_openai_image(
        prompt=test_prompt,
        size="1024x1024",
        quality="hd"  # "standard", "hd"
    )
    
    if openai_result["success"]:
        print("✅ OpenAI 테스트 성공!")
        print(f"   비용: ${openai_result['cost_usd']:.4f}")
        print(f"   처리시간: {openai_result['processing_time_ms']}ms")
        
        # 로컬 저장 시도
        if await service.save_image_locally(openai_result, "test_openai_image.jpg"):
            print("   이미지 로컬 저장 완료: test_openai_image.jpg")
    else:
        print("❌ OpenAI 테스트 실패:")
        print(f"   오류: {openai_result.get('error', 'Unknown error')}")
    
    print(f"\nOpenAI 결과: {json.dumps(openai_result, indent=2, ensure_ascii=False)}")
    
    # 2. Gemini Imagen 3 테스트
    print("\n2️⃣ Gemini Imagen 3 테스트")
    print("-" * 40)
    
    gemini_result = await service.generate_gemini_image(
        prompt=test_prompt,
        aspect_ratio="1:1"
    )
    
    if gemini_result["success"]:
        print("✅ Gemini 테스트 성공!")
        print(f"   비용: ${gemini_result['cost_usd']:.4f}")
        print(f"   처리시간: {gemini_result['processing_time_ms']}ms")
        
        # 로컬 저장 시도
        if await service.save_image_locally(gemini_result, "test_gemini_image.jpg"):
            print("   이미지 로컬 저장 완료: test_gemini_image.jpg")
    else:
        print("❌ Gemini 테스트 실패:")
        print(f"   오류: {gemini_result.get('error', 'Unknown error')}")
    
    print(f"\nGemini 결과: {json.dumps(gemini_result, indent=2, ensure_ascii=False)}")
    
    # 3. 비용 비교
    print("\n📊 비용 비교")
    print("-" * 40)
    
    if openai_result.get("success") and gemini_result.get("success"):
        openai_cost = openai_result["cost_usd"]
        gemini_cost = gemini_result["cost_usd"]
        
        print(f"OpenAI (gpt-image-1): ${openai_cost:.4f}")
        print(f"Gemini (imagen-3): ${gemini_cost:.4f}")
        
        if openai_cost < gemini_cost:
            savings = ((gemini_cost - openai_cost) / gemini_cost) * 100
            print(f"OpenAI가 {savings:.1f}% 저렴")
        elif gemini_cost < openai_cost:
            savings = ((openai_cost - gemini_cost) / openai_cost) * 100
            print(f"Gemini가 {savings:.1f}% 저렴")
        else:
            print("비용이 동일함")
    
    print("\n🏁 테스트 완료")


if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(test_image_generation())