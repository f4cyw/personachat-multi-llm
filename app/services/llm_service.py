"""
통합 LLM 서비스 - 모든 제공업체 조율 및 구조화된 출력 강제
"""

import os
from typing import Dict, Optional, Type
from ..models.schemas import LLMRequest, LLMResponse, LLMProvider
# 새로운 프로바이더 구조 사용
from ..llm.factory import LLMClientFactory
from ..llm.base import LLMClient
from ..schemas.llm_schemas import LLMConfig


class LLMService:
    """다중 LLM 제공업체 통합 서비스"""
    
    def __init__(self):
        self.clients: Dict[LLMProvider, Optional[LLMClient]] = {}
        self._initialize_clients()
    
    def _initialize_clients(self):
        """팩토리를 사용한 클라이언트 초기화"""
        
        # 각 프로바이더별로 설정 생성 및 클라이언트 초기화
        provider_configs = {
            LLMProvider.OPENAI: {
                'api_key_env': 'OPENAI_API_KEY',
                'model': os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
                'cost_per_input_token': 0.000000150,
                'cost_per_output_token': 0.000000600
            },
            LLMProvider.GEMINI: {
                'api_key_env': 'GEMINI_API_KEY', 
                'model': os.getenv('GEMINI_MODEL', 'gemini-2.5-flash'),
                'cost_per_input_token': 0.000000075,
                'cost_per_output_token': 0.000000300
            },
            LLMProvider.ANTHROPIC: {
                'api_key_env': 'ANTHROPIC_API_KEY',
                'model': os.getenv('ANTHROPIC_MODEL', 'claude-3-5-sonnet-20241022'),
                'cost_per_input_token': 0.000003000,
                'cost_per_output_token': 0.000015000
            },
            LLMProvider.DEEPSEEK: {
                'api_key_env': 'DEEPSEEK_API_KEY',
                'model': os.getenv('DEEPSEEK_MODEL', 'deepseek-chat'),
                'cost_per_input_token': 0.000000140,
                'cost_per_output_token': 0.000000280
            },
            LLMProvider.OPENROUTER: {
                'api_key_env': 'OPENROUTER_API_KEY',
                'model': os.getenv('OPENROUTER_MODEL', 'openai/gpt-4o-mini'),
                'cost_per_input_token': 0.000000150,
                'cost_per_output_token': 0.000000600
            }
        }
        
        for provider, config_data in provider_configs.items():
            api_key = os.getenv(config_data['api_key_env'])
            if api_key and api_key != 'your_' + config_data['api_key_env'].lower() + '_here':
                try:
                    config = LLMConfig(
                        provider=provider,
                        model_name=config_data['model'],
                        api_key=api_key,
                        cost_per_input_token=config_data['cost_per_input_token'],
                        cost_per_output_token=config_data['cost_per_output_token']
                    )
                    
                    client = LLMClientFactory.create_client(config)
                    self.clients[provider] = client
                    print(f"✅ {provider.value} 클라이언트 초기화 완료")
                    
                except Exception as e:
                    print(f"❌ {provider.value} 클라이언트 초기화 실패: {e}")
                    self.clients[provider] = None
            else:
                print(f"⚠️ {config_data['api_key_env']}가 설정되지 않음")
                self.clients[provider] = None
    
    def get_available_providers(self) -> list[LLMProvider]:
        """사용 가능한 제공업체 목록 반환"""
        return [provider for provider, client in self.clients.items() if client is not None]
    
    def is_provider_available(self, provider: LLMProvider) -> bool:
        """특정 제공업체 사용 가능 여부 확인"""
        return self.clients.get(provider) is not None
    
    async def generate_response(self, request: LLMRequest) -> LLMResponse:
        """
        구조화된 응답 생성 (모든 제공업체 통합)
        
        중요: 모든 제공업체는 반드시 ChatbotResponse 형태로 구조화된 응답을 반환해야 함
        """
        
        # 제공업체 유효성 검사
        if not self.is_provider_available(request.provider):
            return self._create_error_response(
                request, 
                f"{request.provider.value} 제공업체가 사용 불가능합니다"
            )
        
        # 해당 제공업체 클라이언트 가져오기
        client = self.clients[request.provider]
        
        try:
            # 기존 LLMClient 사용 - 실제 구현은 app/llm/llm_client.py의 LLMService 사용
            from ..llm.llm_client import llm_service as new_llm_service
            
            # 새로운 LLM 서비스를 사용해서 응답 생성
            response = await new_llm_service.call_analysis_llm(
                messages=[{"role": "user", "content": request.message}],
                user_id=request.user_id,
                session_id=request.session_id
            )
            
            if response.success:
                print(f"✅ {request.provider.value} 구조화된 응답 성공")
                return self._convert_to_llm_response(request, response)
            else:
                print(f"⚠️ {request.provider.value} 응답 실패: {response.error}")
                return self._create_error_response(request, f"응답 생성 실패: {response.error}")
            
        except Exception as e:
            print(f"❌ {request.provider.value} 응답 생성 중 예외 발생: {e}")
            return self._create_error_response(request, f"응답 생성 실패: {str(e)}")
    
    def _convert_to_llm_response(self, request: LLMRequest, llm_response) -> LLMResponse:
        """LLMClient의 응답을 LLMResponse로 변환"""
        from ..models.schemas import ChatbotResponse, TokenUsage
        import uuid
        
        # 간단한 ChatbotResponse 생성 (실제로는 더 복잡한 변환 필요)
        chatbot_response = ChatbotResponse(
            message=llm_response.data.get('content', '응답을 생성했습니다.'),
            emotion="중립"
        )
        
        return LLMResponse(
            request_id=llm_response.request_id,
            user_id=request.user_id,
            session_id=request.session_id,
            provider=request.provider,
            model=request.model,
            chatbot_response=chatbot_response,
            token_usage=TokenUsage(
                prompt_tokens=llm_response.tokens_used or 0,
                completion_tokens=0,
                total_tokens=llm_response.tokens_used or 0
            ),
            response_time_ms=llm_response.processing_time_ms or 0,
            success=True
        )
    
    def _create_error_response(self, request: LLMRequest, error_message: str) -> LLMResponse:
        """오류 응답 생성"""
        from ..models.schemas import ChatbotResponse, TokenUsage
        import uuid
        
        return LLMResponse(
            request_id=str(uuid.uuid4()),
            user_id=request.user_id,
            session_id=request.session_id,
            provider=request.provider,
            model=request.model,
            chatbot_response=ChatbotResponse(
                message="죄송합니다. 현재 서비스에 일시적인 문제가 있습니다. 잠시 후 다시 시도해주세요.",
                emotion="미안함"
            ),
            token_usage=TokenUsage(prompt_tokens=0, completion_tokens=0, total_tokens=0),
            response_time_ms=0,
            error=error_message,
            success=False
        )
    
    async def test_all_connections(self) -> Dict[LLMProvider, bool]:
        """모든 제공업체 연결 테스트"""
        results = {}
        
        for provider, client in self.clients.items():
            if client is not None:
                try:
                    results[provider] = await client.test_connection()
                    status = "✅ 성공" if results[provider] else "❌ 실패"
                    print(f"{provider.value} 연결 테스트: {status}")
                except Exception as e:
                    results[provider] = False
                    print(f"{provider.value} 연결 테스트 실패: {e}")
            else:
                results[provider] = False
                print(f"{provider.value}: 클라이언트 미설정")
        
        return results
    
    def get_supported_models(self, provider: LLMProvider) -> list[str]:
        """특정 제공업체의 지원 모델 목록"""
        client = self.clients.get(provider)
        if client and hasattr(client, 'get_supported_models'):
            return client.get_supported_models()
        return []
    
    def get_all_supported_models(self) -> Dict[LLMProvider, list[str]]:
        """모든 제공업체의 지원 모델 목록"""
        all_models = {}
        for provider in LLMProvider:
            all_models[provider] = self.get_supported_models(provider)
        return all_models
    
    def get_default_provider(self) -> Optional[LLMProvider]:
        """기본 제공업체 반환 (환경 변수 또는 사용 가능한 첫 번째)"""
        # 환경 변수에서 기본 제공업체 확인
        default_provider_str = os.getenv("DEFAULT_LLM_PROVIDER", "").lower()
        
        if default_provider_str:
            try:
                default_provider = LLMProvider(default_provider_str)
                if self.is_provider_available(default_provider):
                    return default_provider
            except ValueError:
                pass
        
        # 사용 가능한 첫 번째 제공업체 반환
        available_providers = self.get_available_providers()
        return available_providers[0] if available_providers else None
    
    def get_provider_stats(self) -> Dict[str, any]:
        """제공업체 상태 및 통계 정보"""
        available_count = len(self.get_available_providers())
        total_count = len(LLMProvider)
        
        return {
            "total_providers": total_count,
            "available_providers": available_count,
            "availability_rate": f"{(available_count/total_count)*100:.1f}%",
            "providers_status": {
                provider.value: self.is_provider_available(provider) 
                for provider in LLMProvider
            },
            "default_provider": self.get_default_provider().value if self.get_default_provider() else None
        }


# 전역 LLM 서비스 인스턴스
llm_service = LLMService()