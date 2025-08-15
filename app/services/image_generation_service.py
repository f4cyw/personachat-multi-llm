"""
이미지 생성 서비스 - PersonaChat 통합
OpenAI gpt-image-1 + Google Gemini Imagen 3 지원
"""

import os
import time
import json
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional
from decimal import Decimal
import aiohttp
import openai
from dotenv import load_dotenv
from uuid import uuid4

load_dotenv()


class PersonaChatImageService:
    """PersonaChat 통합 이미지 생성 서비스"""
    
    def __init__(self):
        # API 클라이언트 초기화
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key:
            self.openai_client = openai.AsyncOpenAI(api_key=openai_key)
            print("✅ OpenAI 클라이언트 초기화 완료")
        else:
            self.openai_client = None
            print("⚠️ OPENAI_API_KEY 없음")

        self.gemini_api_key = os.getenv('GEMINI_API_KEY')
        if self.gemini_api_key:
            print("✅ Gemini API 키 확인 완료")
        else:
            print("⚠️ GEMINI_API_KEY 없음")
        
        # 환경 설정 로드
        self.image_save_path = os.getenv('IMAGE_SAVE_PATH', './generated_images')
        self.auto_save = os.getenv('AUTO_SAVE_IMAGES', 'true').lower() == 'true'
        
        # 품질 기본값
        self.openai_quality = os.getenv('OPENAI_DEFAULT_QUALITY', 'hd')
        self.openai_size = os.getenv('OPENAI_DEFAULT_SIZE', '1024x1024')
        self.gemini_aspect_ratio = os.getenv('GEMINI_DEFAULT_ASPECT_RATIO', '1:1')
        
        # 비용 모니터링
        self.enable_cost_tracking = os.getenv('ENABLE_COST_TRACKING', 'true').lower() == 'true'
        
        # 기본 프로바이더 설정
        self.default_provider = os.getenv('DEFAULT_IMAGE_PROVIDER', 'gemini')
        
    async def generate_image_for_conversation(self, 
                                            conversation_data: Dict[str, Any],
                                            user_id: str,
                                            session_id: str,
                                            provider: str = "auto") -> Dict[str, Any]:
        """
        대화에 대한 이미지 생성
        
        Args:
            conversation_data: 대화 데이터 (image_prompt, response 등 포함)
            user_id: 사용자 ID
            session_id: 세션 ID
            provider: 'openai', 'gemini', 'auto'
        
        Returns:
            이미지 생성 결과
        """
        image_prompt = conversation_data.get('image_prompt')
        if not image_prompt:
            return {
                "success": False,
                "error": "이미지 프롬프트가 없습니다"
            }
        
        # 프로바이더 자동 선택
        if provider == "auto":
            provider = self.default_provider
        
        # 사용자별 폴더 생성
        user_folder = self._get_user_image_folder(user_id)
        
        try:
            if provider == "openai":
                result = await self._generate_openai_image(
                    prompt=image_prompt,
                    size=self.openai_size,
                    quality=self.openai_quality
                )
            elif provider == "gemini":
                result = await self._generate_gemini_image(
                    prompt=image_prompt,
                    aspect_ratio=self.gemini_aspect_ratio
                )
            else:
                return {
                    "success": False,
                    "error": f"지원되지 않는 프로바이더: {provider}"
                }
            
            if result["success"] and self.auto_save:
                # 파일명 생성: {session_id}_{timestamp}.jpg
                timestamp = int(time.time() * 1000)
                filename = f"{session_id}_{timestamp}.jpg"
                file_path = user_folder / filename
                
                # 로컬 저장
                saved_path = await self._save_image_locally(result, str(file_path))
                if saved_path:
                    result["file_path"] = saved_path
                    result["file_name"] = filename
                    result["relative_path"] = f"generated_images/{user_id}/{filename}"
            
            # 추가 메타데이터
            result["user_id"] = user_id
            result["session_id"] = session_id
            result["generation_timestamp"] = int(time.time())
            
            # 비용 추적 기록 저장 (별도 테이블)
            if self.enable_cost_tracking and result["success"]:
                await self._save_cost_tracking_record(result, conversation_data)
            
            return result
            
        except Exception as e:
            print(f"❌ 이미지 생성 실패: {e}")
            return {
                "success": False,
                "error": str(e),
                "user_id": user_id,
                "session_id": session_id
            }
    
    async def _generate_openai_image(self, 
                                   prompt: str, 
                                   size: str = "1024x1024",
                                   quality: str = "hd") -> Dict[str, Any]:
        """OpenAI gpt-image-1으로 이미지 생성"""
        if not self.openai_client:
            return {"success": False, "error": "OpenAI 클라이언트 없음"}
        
        start_time = time.time()
        request_id = f"openai_img_{int(time.time() * 1000)}"
        
        try:
            print(f"🖼️ OpenAI gpt-image-1 이미지 생성...")
            print(f"   프롬프트: {prompt[:100]}...")
            
            response = await self.openai_client.images.generate(
                model="gpt-image-1",
                prompt=prompt,
                size=size,
                quality=quality,
                n=1
            )
            
            processing_time = int((time.time() - start_time) * 1000)
            
            if response.data:
                image_data = response.data[0]
                image_url = image_data.url
                revised_prompt = getattr(image_data, 'revised_prompt', prompt)
                
                cost = self._calculate_openai_cost(size, quality)
                
                print(f"✅ OpenAI 이미지 생성 완료 (${cost:.4f})")
                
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
                return {"success": False, "error": "빈 응답"}
                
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
    
    async def _generate_gemini_image(self, 
                                   prompt: str, 
                                   aspect_ratio: str = "1:1") -> Dict[str, Any]:
        """Gemini 2.0 Flash로 이미지 생성"""
        if not self.gemini_api_key:
            return {"success": False, "error": "Gemini API 키 없음"}
        
        start_time = time.time()
        request_id = f"gemini_img_{int(time.time() * 1000)}"
        
        try:
            model_name = "gemini-2.0-flash-preview-image-generation"
            print(f"🖼️ Gemini {model_name} 이미지 생성...")
            print(f"   프롬프트: {prompt[:100]}...")
            
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
            
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "responseModalities": ["TEXT", "IMAGE"]
                }
            }
            
            headers = {'Content-Type': 'application/json'}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{url}?key={self.gemini_api_key}", 
                    json=payload, 
                    headers=headers
                ) as response:
                    response_data = await response.json()
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # 응답 구조 디버깅
            print(f"🔍 Gemini 이미지 응답 구조 디버깅:")
            print(f"  - response_data keys: {list(response_data.keys()) if response_data else 'None'}")
            if 'candidates' in response_data:
                print(f"  - candidates 개수: {len(response_data['candidates'])}")
                if response_data['candidates']:
                    candidate = response_data['candidates'][0]
                    print(f"  - candidate keys: {list(candidate.keys())}")
                    if 'content' in candidate:
                        print(f"  - content keys: {list(candidate['content'].keys())}")
                        if 'parts' in candidate['content']:
                            parts = candidate['content']['parts']
                            print(f"  - parts 개수: {len(parts)}")
                            for i, part in enumerate(parts):
                                print(f"  - part {i} keys: {list(part.keys())}")
            
            if 'candidates' in response_data and response_data['candidates']:
                candidate = response_data['candidates'][0]
                
                if 'content' in candidate and 'parts' in candidate['content']:
                    parts = candidate['content']['parts']
                    
                    # 이미지 파트 찾기
                    image_part = None
                    for part in parts:
                        if 'inlineData' in part and part['inlineData']['mimeType'].startswith('image/'):
                            image_part = part
                            break
                    
                    if image_part:
                        image_data = image_part['inlineData']['data']
                        mime_type = image_part['inlineData']['mimeType']
                        
                        cost = self._calculate_gemini_cost(model_name)
                        
                        print(f"✅ Gemini 이미지 생성 완료 (${cost:.4f})")
                        
                        return {
                            "success": True,
                            "image_data": image_data,  # Base64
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
                        return {"success": False, "error": "이미지 데이터 없음"}
                else:
                    return {"success": False, "error": "응답 형식 오류"}
            else:
                return {"success": False, "error": "빈 응답", "raw_response": response_data}
                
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
    
    def _get_user_image_folder(self, user_id: str) -> Path:
        """사용자별 이미지 저장 폴더 생성"""
        user_folder = Path(self.image_save_path) / user_id
        user_folder.mkdir(parents=True, exist_ok=True)
        return user_folder
    
    async def _save_image_locally(self, result: Dict[str, Any], file_path: str) -> Optional[str]:
        """생성된 이미지를 로컬에 저장"""
        try:
            if result["provider"] == "openai" and "image_url" in result:
                # OpenAI - URL에서 다운로드
                async with aiohttp.ClientSession() as session:
                    async with session.get(result["image_url"]) as response:
                        if response.status == 200:
                            image_data = await response.read()
                            with open(file_path, 'wb') as f:
                                f.write(image_data)
                            print(f"✅ 이미지 저장: {file_path}")
                            return file_path
                        
            elif result["provider"] == "gemini" and "image_data" in result:
                # Gemini - Base64 디코딩
                import base64
                image_data = base64.b64decode(result["image_data"])
                with open(file_path, 'wb') as f:
                    f.write(image_data)
                print(f"✅ 이미지 저장: {file_path}")
                return file_path
            
            return None
                
        except Exception as e:
            print(f"❌ 이미지 저장 실패: {e}")
            return None
    
    def _calculate_openai_cost(self, size: str, quality: str) -> float:
        """OpenAI 이미지 생성 비용 계산"""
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
        costs = {
            "gemini-2.0-flash-preview-image-generation": 0.05,
            "imagen-3-fast-generate-001": 0.03,
            "imagen-3-generate-001": 0.04,
            "imagen-4-generate-001": 0.08
        }
        
        return costs.get(model, 0.05)
    
    def get_image_url_for_frontend(self, file_path: str, user_id: str) -> str:
        """프론트엔드용 이미지 URL 생성"""
        if file_path and Path(file_path).exists():
            # 상대 경로 생성 (웹 서버에서 제공)
            relative_path = Path(file_path).relative_to(Path(self.image_save_path))
            return f"/generated_images/{relative_path}"
        return None
    
    async def cleanup_old_images(self, days_old: int = 30):
        """오래된 이미지 파일 정리"""
        try:
            import time
            cutoff_time = time.time() - (days_old * 24 * 60 * 60)
            
            base_path = Path(self.image_save_path)
            if not base_path.exists():
                return
            
            deleted_count = 0
            for image_file in base_path.rglob("*.jpg"):
                if image_file.stat().st_mtime < cutoff_time:
                    image_file.unlink()
                    deleted_count += 1
            
            print(f"🧹 {deleted_count}개의 오래된 이미지 파일 삭제 완료")
            
        except Exception as e:
            print(f"❌ 이미지 정리 실패: {e}")
    
    async def _save_cost_tracking_record(self, result: Dict[str, Any], conversation_data: Dict[str, Any]):
        """이미지 생성 비용 추적 기록 저장 (기존 LLM 테이블에 통합)"""
        try:
            from app.database.models import LLMAPICall, get_postgresql_db_manager
            from uuid import UUID
            
            manager = await get_postgresql_db_manager()
            session = await manager.get_session()
            
            try:
                # conversation_id 처리 - UUID가 아닌 경우 None으로 설정
                conversation_id = conversation_data.get("conversation_id")
                if conversation_id:
                    try:
                        # UUID 형식인지 확인
                        UUID(conversation_id)
                    except (ValueError, TypeError):
                        print(f"⚠️ conversation_id가 유효한 UUID가 아님: {conversation_id}, None으로 설정")
                        conversation_id = None
                
                # 이미지 생성 비용 기록을 LLM API 테이블에 저장
                cost_record = LLMAPICall(
                    request_id=result.get("request_id", str(uuid4())),
                    call_type="image",  # 이미지 생성 호출
                    call_stage=None,    # 이미지는 stage 없음
                    
                    # 사용자/세션 정보
                    user_id=result.get("user_id"),
                    session_id=result.get("session_id"),
                    conversation_id=conversation_id,
                    
                    # 모델 정보
                    provider=result.get("provider"),
                    model_name=result.get("model"),
                    
                    # 토큰 정보 (이미지는 기본값 설정)
                    input_tokens=0,
                    output_tokens=0,
                    cost_per_input_token=None,
                    cost_per_output_token=None,
                    
                    # 직접 비용 정보
                    total_cost_usd=Decimal(str(result.get("cost_usd", 0))),
                    
                    # 이미지 전용 정보
                    image_prompt=result.get("original_prompt") or result.get("revised_prompt"),
                    image_size=result.get("size"),
                    image_quality=result.get("quality"),
                    image_aspect_ratio=result.get("aspect_ratio"),
                    image_file_path=result.get("file_path"),
                    image_file_name=result.get("file_name"),
                    
                    # 성능 정보
                    processing_time_ms=result.get("processing_time_ms"),
                    response_success=result.get("success", False),
                    error_message=result.get("error")
                )
                
                session.add(cost_record)
                await session.commit()
                
                print(f"💰 이미지 생성 비용 기록 저장 (통합 테이블): ${result.get('cost_usd', 0):.4f}")
                
            finally:
                await session.close()
                
        except Exception as e:
            print(f"❌ 비용 추적 기록 저장 실패: {e}")


# 전역 인스턴스
image_service = PersonaChatImageService()

async def get_image_service() -> PersonaChatImageService:
    """이미지 생성 서비스 인스턴스 반환"""
    return image_service


if __name__ == "__main__":
    # 테스트 코드
    async def test():
        service = PersonaChatImageService()
        
        test_data = {
            "image_prompt": "A young Korean woman with soft features, wearing a cream sweater in a cozy cafe, photorealistic style"
        }
        
        result = await service.generate_image_for_conversation(
            conversation_data=test_data,
            user_id="test_user",
            session_id="test_session",
            provider="auto"  # 기본 프로바이더 (gemini) 사용
        )
        
        print(f"결과: {json.dumps(result, indent=2, ensure_ascii=False)}")
    
    asyncio.run(test())