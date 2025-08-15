"""
애플리케이션 설정 관리
"""

import os
from typing import Dict, Any
from dotenv import load_dotenv

from .schemas.llm_schemas import LLMProvider, LLMConfig

# .env 파일 로드
load_dotenv()


class Config:
    """애플리케이션 설정"""
    
    def __init__(self):
        # LLM 프로바이더 설정
        self.llm_provider = os.getenv('LLM_PROVIDER', 'openai').lower()
        
        # API 키 설정
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.gemini_api_key = os.getenv('GEMINI_API_KEY') 
        self.anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
        self.grok_api_key = os.getenv('GROK_API_KEY')
        self.deepseek_api_key = os.getenv('DEEPSEEK_API_KEY')
        self.openrouter_api_key = os.getenv('OPENROUTER_API_KEY')
        
        # 모델 설정
        self.openai_model = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
        self.gemini_model = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
        self.anthropic_model = os.getenv('ANTHROPIC_MODEL', 'claude-3-5-sonnet-20241022')
        self.grok_model = os.getenv('GROK_MODEL', 'grok-beta')
        self.deepseek_model = os.getenv('DEEPSEEK_MODEL', 'deepseek-chat')
        self.openrouter_model = os.getenv('OPENROUTER_MODEL', 'openai/gpt-4o-mini')
        
        # 쿼리 저장 설정
        self.save_queries = os.getenv('SAVE_QUERIES', 'true').lower() == 'true'
        self.query_storage_path = os.getenv('QUERY_STORAGE_PATH', 'queries/')
    
    def get_llm_configs(self) -> Dict[str, LLMConfig]:
        """LLM 설정 반환"""
        
        # 선택된 프로바이더에 따른 설정
        if self.llm_provider == 'openai':
            provider = LLMProvider.OPENAI
            model = self.openai_model
            cost_input = 0.00000015  # GPT-4o-mini
            cost_output = 0.0000006
            
        elif self.llm_provider == 'gemini':
            provider = LLMProvider.GEMINI
            model = self.gemini_model
            cost_input = 0.0000000375  # Gemini Flash
            cost_output = 0.00000015
            
        elif self.llm_provider == 'anthropic':
            provider = LLMProvider.ANTHROPIC
            model = self.anthropic_model
            cost_input = 0.000003  # Claude 3.5 Sonnet
            cost_output = 0.000015
            
        elif self.llm_provider == 'openrouter':
            provider = LLMProvider.OPENROUTER
            model = self.openrouter_model
            # OpenRouter 가격은 모델에 따라 다름 (평균값 사용)
            cost_input = 0.00000015  # 대부분 모델이 이 범위
            cost_output = 0.0000006
            
        elif self.llm_provider == 'grok':
            provider = LLMProvider.GROK
            model = self.grok_model
            cost_input = 0.000005  # Grok 가격
            cost_output = 0.000015
            
        elif self.llm_provider == 'deepseek':
            provider = LLMProvider.DEEPSEEK
            model = self.deepseek_model
            cost_input = 0.00000014  # DeepSeek 가격
            cost_output = 0.00000028
            
        else:
            # 기본값은 OpenAI
            provider = LLMProvider.OPENAI
            model = self.openai_model
            cost_input = 0.00000015
            cost_output = 0.0000006
        
        return {
            "analysis": LLMConfig(
                provider=provider,
                model_name=model,
                temperature=0.3,
                max_tokens=1000,
                cost_per_input_token=cost_input,
                cost_per_output_token=cost_output
            ),
            "generation": LLMConfig(
                provider=provider,
                model_name=model,
                temperature=0.7,
                max_tokens=8000 if provider == LLMProvider.GEMINI else 2000,  # Gemini는 더 많은 토큰 필요
                cost_per_input_token=cost_input,
                cost_per_output_token=cost_output
            )
        }
    
    def validate_api_keys(self) -> Dict[str, bool]:
        """API 키 유효성 검사"""
        return {
            'openai': bool(self.openai_api_key and self.openai_api_key.startswith('sk-')),
            'gemini': bool(self.gemini_api_key),
            'anthropic': bool(self.anthropic_api_key),
            'grok': bool(self.grok_api_key),
            'deepseek': bool(self.deepseek_api_key and self.deepseek_api_key.startswith('sk-')),
            'openrouter': bool(self.openrouter_api_key and self.openrouter_api_key.startswith('sk-'))
        }


# 전역 설정 인스턴스
config = Config()