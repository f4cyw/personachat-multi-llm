"""
OpenAI 프로바이더 구현
"""

import os
import time
import json
from typing import List, Dict, Any, Optional
import openai
from dotenv import load_dotenv

from ..base import LLMClient
from ...schemas.llm_schemas import LLMConfig

load_dotenv()


class OpenAIClient(LLMClient):
    """OpenAI API 클라이언트"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY가 설정되지 않았습니다")
        
        self.client = openai.AsyncOpenAI(api_key=api_key)
    
    async def call_llm(self, 
                      messages: List[Dict[str, str]], 
                      json_schema: Optional[Dict[str, Any]] = None,
                      **kwargs) -> Dict[str, Any]:
        """OpenAI API 호출"""
        
        start_time = time.time()
        try:
            # 메시지 복사 (원본 수정 방지)
            request_messages = messages.copy()
            
            # JSON 모드 설정
            if json_schema:
                # 구조화된 출력을 위한 스키마 지시사항 추가
                schema_instruction = f"\n\nPlease respond with valid JSON that follows this structure: {json.dumps(json_schema)}"
                
                # 마지막 메시지(사용자 메시지)에 스키마 지시사항 추가
                if request_messages and request_messages[-1]['role'] == 'user':
                    request_messages[-1]['content'] += schema_instruction
                else:
                    # 사용자 메시지가 없는 경우 추가
                    request_messages.append({
                        "role": "user",
                        "content": f"Please respond in JSON format according to the schema: {json.dumps(json_schema)}"
                    })
                
                response = await self.client.chat.completions.create(
                    model=self.config.model_name,
                    messages=request_messages,
                    temperature=self.config.temperature,
                    max_tokens=self.config.max_tokens,
                    response_format={"type": "json_object"}
                )
            else:
                response = await self.client.chat.completions.create(
                    model=self.config.model_name,
                    messages=request_messages,
                    temperature=self.config.temperature,
                    max_tokens=self.config.max_tokens
                )
            
            # 토큰 및 비용 계산
            usage = response.usage
            input_tokens = usage.prompt_tokens if usage else 0
            output_tokens = usage.completion_tokens if usage else 0
            total_tokens = usage.total_tokens if usage else input_tokens + output_tokens
            
            cost = self.calculate_cost(input_tokens, output_tokens)
            processing_time = int((time.time() - start_time) * 1000)
            
            # 통계 업데이트 (DB 저장 포함)
            request_id = f"openai_{int(time.time() * 1000)}_{self.config.model_name}"
            call_stage = kwargs.get('call_stage', 1)  # 기본값 1 (분석)
            user_id = kwargs.get('user_id')
            session_id = kwargs.get('session_id')
            conversation_id = kwargs.get('conversation_id')
            
            self.update_stats(
                input_tokens=input_tokens,
                output_tokens=output_tokens, 
                cost=cost,
                request_id=request_id,
                call_stage=call_stage,
                user_id=user_id,
                session_id=session_id,
                conversation_id=conversation_id,
                processing_time_ms=processing_time,
                response_success=True
            )
            
            # 응답 내용 추출
            content = response.choices[0].message.content
            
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
                    print(f"🚨 JSON 파싱 실패: {e}")
                    print(f"📄 원본 컨텐츠: {content[:500]}...")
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
            raise Exception(f"OpenAI API 호출 실패: {str(e)}")