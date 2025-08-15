"""
Anthropic (Claude) 프로바이더 구현
"""

import os
import time
import json
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from ..base import LLMClient
from ...schemas.llm_schemas import LLMConfig

load_dotenv()


class AnthropicClient(LLMClient):
    """Anthropic Claude API 클라이언트"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY가 설정되지 않았습니다")
        
        try:
            import anthropic
            self.client = anthropic.AsyncAnthropic(api_key=api_key)
        except ImportError:
            raise ImportError("anthropic 패키지가 설치되지 않았습니다. pip install anthropic")
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> tuple:
        """OpenAI 형식을 Anthropic 형식으로 변환"""
        system_prompt = ""
        conversation = []
        
        for msg in messages:
            if msg["role"] == "system":
                system_prompt = msg["content"]
            else:
                # Anthropic은 user/assistant 역할만 지원
                conversation.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        return system_prompt, conversation
    
    async def call_llm(self, 
                      messages: List[Dict[str, str]], 
                      json_schema: Optional[Dict[str, Any]] = None,
                      **kwargs) -> Dict[str, Any]:
        """Anthropic Claude API 호출"""
        
        start_time = time.time()
        try:
            system_prompt, conversation = self._convert_messages(messages)
            
            # JSON 스키마가 있으면 시스템 프롬프트에 추가
            if json_schema:
                system_prompt += "\n\nYou must respond with valid JSON only."
            
            response = await self.client.messages.create(
                model=self.config.model_name,
                system=system_prompt if system_prompt else None,
                messages=conversation,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens
            )
            
            # 토큰 계산 (Claude의 usage 정보 사용)
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            total_tokens = input_tokens + output_tokens
            
            cost = self.calculate_cost(input_tokens, output_tokens)
            processing_time = int((time.time() - start_time) * 1000)
            
            # 통계 업데이트
            request_id = f"anthropic_{int(time.time() * 1000)}_{self.config.model_name}"
            self.update_stats(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost=cost,
                request_id=request_id,
                processing_time_ms=processing_time,
                response_success=True
            )
            
            # 응답 내용 추출 (Claude는 content 배열 반환)
            content = response.content[0].text if response.content else ""
            
            # JSON 응답인 경우 파싱
            if json_schema and content:
                try:
                    parsed_content = self.robust_json_parse(content)
                    return {
                        **parsed_content,
                        "tokens_used": total_tokens,
                        "cost": cost
                    }
                except json.JSONDecodeError as e:
                    return {
                        "parsing_error": str(e),
                        "content": content,
                        "tokens_used": total_tokens,
                        "cost": cost
                    }
            else:
                return {
                    "content": content,
                    "tokens_used": total_tokens,
                    "cost": cost
                }
                
        except Exception as e:
            raise Exception(f"Anthropic API 호출 실패: {str(e)}")