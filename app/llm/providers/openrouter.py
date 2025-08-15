"""
OpenRouter 프로바이더 구현
다양한 모델을 통합 API로 제공하는 게이트웨이
"""

import os
import time
import json
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from ..base import LLMClient
from ...schemas.llm_schemas import LLMConfig

load_dotenv()


class OpenRouterClient(LLMClient):
    """OpenRouter API 클라이언트"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        api_key = os.getenv('OPENROUTER_API_KEY')
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY가 설정되지 않았습니다")
        
        # OpenRouter는 OpenAI 호환 API 사용
        import openai
        self.client = openai.AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            default_headers={
                "HTTP-Referer": "https://personachat.app",  # 선택사항
                "X-Title": "PersonaChat"  # 선택사항
            }
        )
    
    async def call_llm(self, 
                      messages: List[Dict[str, str]], 
                      json_schema: Optional[Dict[str, Any]] = None,
                      **kwargs) -> Dict[str, Any]:
        """OpenRouter API 호출 (최신 JSON Schema 지원)"""
        
        start_time = time.time()
        try:
            # OpenRouter는 OpenAI와 동일한 형식 사용
            request_params = {
                "model": self.config.model_name,  # 예: "openai/gpt-4", "anthropic/claude-3-opus"
                "messages": messages,
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens
            }
            
            # ⭐ OpenRouter 단순화된 JSON 모드 (작동하는 파일 참고)
            if json_schema:
                # 복잡한 스키마 대신 단순한 json_object 모드 사용
                request_params["response_format"] = {"type": "json_object"}
                
                print(f"🎯 OpenRouter 단순 JSON 모드 설정 완료")
            
            response = await self.client.chat.completions.create(**request_params)
            
            # 토큰 및 비용 계산
            usage = response.usage
            input_tokens = usage.prompt_tokens if usage else 0
            output_tokens = usage.completion_tokens if usage else 0
            total_tokens = usage.total_tokens if usage else input_tokens + output_tokens
            
            # OpenRouter는 자체 비용 정보 제공
            cost = self.calculate_cost(input_tokens, output_tokens)
            processing_time = int((time.time() - start_time) * 1000)
            
            # 통계 업데이트
            request_id = f"openrouter_{int(time.time() * 1000)}_{self.config.model_name.replace('/', '_')}"
            self.update_stats(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost=cost,
                request_id=request_id,
                processing_time_ms=processing_time,
                response_success=True,
                **kwargs  # call_stage, user_id 등 메타데이터 전달
            )
            
            # 응답 내용 추출
            content = response.choices[0].message.content
            
            # ⭐ OpenRouter structured output 처리
            if json_schema and content:
                try:
                    # OpenRouter는 response_format을 사용하면 자동으로 JSON을 반환
                    if isinstance(content, dict):
                        # 이미 파싱된 딕셔너리
                        parsed_content = content
                    else:
                        # 문자열인 경우 JSON 파싱
                        parsed_content = self.robust_json_parse(content)
                    
                    print(f"✅ OpenRouter JSON 파싱 성공: {list(parsed_content.keys())}")
                    
                    return {
                        **parsed_content,
                        "tokens_used": total_tokens,
                        "cost": cost,
                        "model_used": response.model  # 실제 사용된 모델
                    }
                except (json.JSONDecodeError, TypeError) as e:
                    print(f"❌ OpenRouter JSON 파싱 실패: {e}")
                    print(f"📄 원본 응답: {content}")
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
                    "cost": cost,
                    "model_used": response.model
                }
                
        except Exception as e:
            # 실패 통계 업데이트
            request_id = f"openrouter_{int(time.time() * 1000)}_{self.config.model_name.replace('/', '_')}_failed"
            self.update_stats(
                input_tokens=0,
                output_tokens=0,
                cost=0,
                request_id=request_id,
                processing_time_ms=int((time.time() - start_time) * 1000),
                response_success=False,
                **kwargs
            )
            raise Exception(f"OpenRouter API 호출 실패: {str(e)}")