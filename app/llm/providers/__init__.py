"""
LLM 프로바이더 모듈
각 프로바이더별 구현을 포함
"""

from typing import Dict, Type
from ..base import LLMClient

# 프로바이더 클래스 레지스트리
PROVIDER_REGISTRY: Dict[str, Type[LLMClient]] = {}

def register_provider(name: str):
    """프로바이더 등록 데코레이터"""
    def decorator(cls):
        PROVIDER_REGISTRY[name] = cls
        return cls
    return decorator

# 프로바이더 모듈 임포트 (각 모듈이 추가될 때마다 업데이트)
try:
    from .openai import OpenAIClient
    PROVIDER_REGISTRY['openai'] = OpenAIClient
except ImportError:
    pass

try:
    from .anthropic import AnthropicClient
    PROVIDER_REGISTRY['anthropic'] = AnthropicClient
except ImportError:
    pass

try:
    from .gemini import GeminiClient
    PROVIDER_REGISTRY['gemini'] = GeminiClient
except ImportError:
    pass

try:
    from .mock import MockLLMClient
    PROVIDER_REGISTRY['mock'] = MockLLMClient
except ImportError:
    pass

__all__ = ['PROVIDER_REGISTRY']