"""
채팅 API 엔드포인트 - 구조화된 출력 전용
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from ...models.schemas import (
    LLMRequest, 
    LLMResponse, 
    LLMProvider, 
    ChatbotPersonality
)
from ...services.llm_service import llm_service

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    """채팅 요청 모델"""
    user_id: str
    session_id: str
    message: str
    provider: Optional[LLMProvider] = None
    model: Optional[str] = None
    persona: Optional[ChatbotPersonality] = None
    conversation_history: List[Dict[str, str]] = []
    max_tokens: int = 1000
    temperature: float = 0.7


class ChatResponse(BaseModel):
    """채팅 응답 모델"""
    success: bool
    response: Optional[LLMResponse] = None
    error: Optional[str] = None


@router.post("/send", response_model=ChatResponse)
async def send_message(request: ChatRequest) -> ChatResponse:
    """
    메시지 전송 및 구조화된 응답 받기
    
    모든 LLM 제공업체는 반드시 구조화된 ChatbotResponse 형태로 응답합니다.
    """
    try:
        # 기본 제공업체 설정
        if request.provider is None:
            default_provider = llm_service.get_default_provider()
            if default_provider is None:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="사용 가능한 LLM 제공업체가 없습니다"
                )
            request.provider = default_provider
        
        # 제공업체 사용 가능성 확인
        if not llm_service.is_provider_available(request.provider):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{request.provider.value} 제공업체를 사용할 수 없습니다"
            )
        
        # 기본 모델 설정
        if request.model is None:
            supported_models = llm_service.get_supported_models(request.provider)
            if not supported_models:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{request.provider.value} 제공업체의 지원 모델이 없습니다"
                )
            request.model = supported_models[0]  # 첫 번째 모델 사용
        
        # LLM 요청 생성
        llm_request = LLMRequest(
            user_id=request.user_id,
            session_id=request.session_id,
            message=request.message,
            persona=request.persona,
            conversation_history=request.conversation_history,
            provider=request.provider,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        # 구조화된 응답 생성
        llm_response = await llm_service.generate_response(llm_request)
        
        return ChatResponse(
            success=llm_response.success,
            response=llm_response,
            error=llm_response.error if not llm_response.success else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return ChatResponse(
            success=False,
            error=f"내부 서버 오류: {str(e)}"
        )


@router.get("/providers", response_model=Dict[str, Any])
async def get_providers():
    """사용 가능한 LLM 제공업체 및 모델 정보"""
    try:
        return {
            "available_providers": [provider.value for provider in llm_service.get_available_providers()],
            "supported_models": {
                provider.value: llm_service.get_supported_models(provider)
                for provider in LLMProvider
            },
            "stats": llm_service.get_provider_stats()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"제공업체 정보 조회 실패: {str(e)}"
        )


@router.post("/test-connections", response_model=Dict[str, Any])
async def test_connections():
    """모든 제공업체 연결 테스트"""
    try:
        test_results = await llm_service.test_all_connections()
        
        return {
            "test_results": {
                provider.value: success 
                for provider, success in test_results.items()
            },
            "summary": {
                "total_tested": len(test_results),
                "successful": sum(test_results.values()),
                "failed": len(test_results) - sum(test_results.values())
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"연결 테스트 실패: {str(e)}"
        )


class PersonaTestRequest(BaseModel):
    """페르소나 테스트 요청"""
    persona: ChatbotPersonality
    test_message: str = "안녕하세요! 자기소개를 해주세요."
    provider: Optional[LLMProvider] = None


@router.post("/test-persona", response_model=ChatResponse)
async def test_persona(request: PersonaTestRequest) -> ChatResponse:
    """
    캐릭터 페르소나 테스트
    
    지정된 페르소나로 구조화된 응답을 생성하여 캐릭터가 올바르게 작동하는지 확인합니다.
    """
    try:
        # 기본 제공업체 설정
        if request.provider is None:
            request.provider = llm_service.get_default_provider()
            if request.provider is None:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="사용 가능한 LLM 제공업체가 없습니다"
                )
        
        # 테스트 요청 생성
        chat_request = ChatRequest(
            user_id="persona_test",
            session_id="persona_test_session",
            message=request.test_message,
            provider=request.provider,
            persona=request.persona,
            conversation_history=[],
            max_tokens=500,
            temperature=0.8  # 페르소나 특성이 잘 드러나도록 높은 창의성
        )
        
        return await send_message(chat_request)
        
    except HTTPException:
        raise
    except Exception as e:
        return ChatResponse(
            success=False,
            error=f"페르소나 테스트 실패: {str(e)}"
        )