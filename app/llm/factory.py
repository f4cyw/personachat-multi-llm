"""
LLM 클라이언트 팩토리
프로바이더별 클라이언트 생성 및 관리
"""

from typing import Dict, Type, Optional
import importlib

from .base import LLMClient
from ..schemas.llm_schemas import LLMConfig, LLMProvider


class LLMClientFactory:
    """LLM 클라이언트 팩토리"""
    
    _clients: Dict[str, LLMClient] = {}
    
    # 프로바이더와 클래스 매핑
    _provider_map = {
        LLMProvider.OPENAI: 'openai.OpenAIClient',
        LLMProvider.ANTHROPIC: 'anthropic.AnthropicClient',
        LLMProvider.GEMINI: 'gemini.GeminiClient',
        LLMProvider.GROK: 'grok.GrokClient',
        LLMProvider.OPENROUTER: 'openrouter.OpenRouterClient',
        LLMProvider.DEEPSEEK: 'deepseek.DeepSeekClient',
    }
    
    @classmethod
    def create_client(cls, config: LLMConfig) -> LLMClient:
        """설정에 따라 적절한 LLM 클라이언트 생성"""
        
        client_key = f"{config.provider.value}_{config.model_name}"
        
        # 캐시된 클라이언트가 있으면 재사용
        if client_key in cls._clients:
            return cls._clients[client_key]
        
        # 새 클라이언트 생성
        try:
            provider_path = cls._provider_map.get(config.provider)
            
            if not provider_path:
                print(f"⚠️ 지원되지 않는 프로바이더: {config.provider.value}")
                return cls._create_mock_client(config)
            
            # 동적으로 프로바이더 모듈 임포트
            module_name, class_name = provider_path.rsplit('.', 1)
            module = importlib.import_module(f'.providers.{module_name}', package='app.llm')
            client_class = getattr(module, class_name)
            
            print(f"✅ {config.provider.value} 클라이언트 초기화 시도: {config.model_name}")
            client = client_class(config)
            cls._clients[client_key] = client
            print(f"✅ {config.provider.value} 클라이언트 초기화 성공")
            
            return client
            
        except ImportError as e:
            print(f"❌ {config.provider.value} 모듈 임포트 실패: {e}")
            return cls._create_mock_client(config)
        except ValueError as e:
            # API 키가 없는 경우
            print(f"❌ {config.provider.value} 초기화 실패: {e}")
            return cls._create_mock_client(config)
        except Exception as e:
            print(f"❌ {config.provider.value} 클라이언트 초기화 실패: {e}")
            return cls._create_mock_client(config)
    
    @classmethod
    def _create_mock_client(cls, config: LLMConfig) -> LLMClient:
        """Mock 클라이언트 생성 (폴백)"""
        print(f"🔄 Mock 클라이언트로 fallback")
        
        try:
            from .providers.mock import MockLLMClient
            client_key = f"mock_{config.model_name}"
            
            if client_key not in cls._clients:
                cls._clients[client_key] = MockLLMClient(config)
            
            return cls._clients[client_key]
        except Exception as e:
            print(f"❌ Mock 클라이언트도 생성 실패: {e}")
            raise
    
    @classmethod
    def clear_cache(cls):
        """클라이언트 캐시 초기화"""
        cls._clients.clear()
    
    @classmethod
    def get_cached_clients(cls) -> Dict[str, LLMClient]:
        """캐시된 클라이언트 목록 반환"""
        return cls._clients.copy()
    
    @classmethod
    def get_available_providers(cls) -> list:
        """사용 가능한 프로바이더 목록"""
        return [provider.value for provider in LLMProvider]