"""
LLM API 클라이언트 통합 - 레거시 파일
새로운 구조: app/llm/factory.py + app/llm/providers/ 사용 권장
"""

# 새로운 구조에서 사용할 클래스들을 임포트
from .factory import LLMClientFactory
from .base import LLMClient

# 기존 코드와의 호환성을 위한 별칭
LLMClientFactory = LLMClientFactory

# 기존 LLMService는 유지 (다른 파일들이 사용 중)
import time
from typing import Dict, Any, Optional, List
from ..schemas.llm_schemas import LLMProvider, LLMConfig, LLMError, LLMResponse


class LLMService:
    """LLM 서비스 통합 관리"""
    
    def __init__(self, default_configs: Optional[Dict[str, LLMConfig]] = None):
        """
        초기화
        
        Args:
            default_configs: 프로바이더별 기본 설정
        """
        self.default_configs = default_configs or self._get_default_configs()
        self.clients = {}
    
    def _get_default_configs(self) -> Dict[str, LLMConfig]:
        """환경 설정에서 기본 설정 생성"""
        from ..config import config
        return config.get_llm_configs()
    
    async def call_analysis_llm(self,
                               messages: List[Dict[str, str]],
                               json_schema: Optional[Dict[str, Any]] = None,
                               config_override: Optional[LLMConfig] = None,
                               user_id: Optional[str] = None,
                               session_id: Optional[str] = None,
                               conversation_id: Optional = None) -> LLMResponse:
        """
        1차 분석 LLM 호출
        
        Args:
            messages: 메시지 목록
            json_schema: JSON 스키마
            config_override: 설정 오버라이드
            
        Returns:
            LLM 응답
        """
        config = config_override or self.default_configs["analysis"]
        client = LLMClientFactory.create_client(config)
        
        start_time = time.time()
        request_id = f"analysis_{int(time.time() * 1000)}"
        
        try:
            # call_llm에 메타데이터 전달
            result = await client.call_llm(
                messages, 
                json_schema,
                call_stage=1,  # 1차 분석
                user_id=user_id,
                session_id=session_id,
                conversation_id=conversation_id
            )
            processing_time = int((time.time() - start_time) * 1000)
            
            return LLMResponse(
                success=True,
                data=result,
                error=None,
                request_id=request_id,
                provider=config.provider,
                model_name=config.model_name,
                tokens_used=result.get("tokens_used"),
                processing_time_ms=processing_time,
                cost_usd=result.get("cost")
            )
            
        except Exception as e:
            return LLMResponse(
                success=False,
                data=None,
                error=LLMError(
                    error_type="api",
                    error_message=str(e),
                    retry_possible=True,
                    suggested_action="재시도하거나 다른 모델 사용"
                ),
                request_id=request_id,
                provider=config.provider,
                model_name=config.model_name
            )
    
    async def call_generation_llm(self,
                                 messages: List[Dict[str, str]],
                                 json_schema: Optional[Dict[str, Any]] = None,
                                 config_override: Optional[LLMConfig] = None,
                                 user_id: Optional[str] = None,
                                 session_id: Optional[str] = None,
                                 conversation_id: Optional = None) -> LLMResponse:
        """
        2차 생성 LLM 호출
        
        Args:
            messages: 메시지 목록
            json_schema: JSON 스키마
            config_override: 설정 오버라이드
            user_id: 사용자 ID
            session_id: 세션 ID
            conversation_id: 대화 ID
            
        Returns:
            LLM 응답
        """
        config = config_override or self.default_configs["generation"]
        client = LLMClientFactory.create_client(config)
        
        start_time = time.time()
        request_id = f"generation_{int(time.time() * 1000)}"
        
        try:
            # call_llm에 메타데이터 전달
            result = await client.call_llm(
                messages, 
                json_schema,
                call_stage=2,  # 2차 생성
                user_id=user_id,
                session_id=session_id,
                conversation_id=conversation_id
            )
            processing_time = int((time.time() - start_time) * 1000)
            
            return LLMResponse(
                success=True,
                data=result,
                error=None,
                request_id=request_id,
                provider=config.provider,
                model_name=config.model_name,
                tokens_used=result.get("tokens_used"),
                processing_time_ms=processing_time,
                cost_usd=result.get("cost")
            )
            
        except Exception as e:
            return LLMResponse(
                success=False,
                data=None,
                error=LLMError(
                    error_type="api",
                    error_message=str(e),
                    retry_possible=True,
                    suggested_action="재시도하거나 다른 모델 사용"
                ),
                request_id=request_id,
                provider=config.provider,
                model_name=config.model_name
            )
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """모든 클라이언트 통계 반환"""
        stats = {}
        for client_key, client in LLMClientFactory.get_cached_clients().items():
            stats[client_key] = client.get_stats()
        return stats


# 전역 LLM 서비스 인스턴스
llm_service = LLMService()