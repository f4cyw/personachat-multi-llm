"""
LLM 클라이언트 베이스 클래스
모든 프로바이더가 상속받는 추상 클래스
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import time

from ..schemas.llm_schemas import LLMConfig
# database_service는 필요할 때 지연 임포트


class LLMClient(ABC):
    """LLM 클라이언트 추상 베이스 클래스"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.request_count = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_tokens_used = 0
        self.total_cost = 0.0
    
    @abstractmethod
    async def call_llm(self, 
                      messages: List[Dict[str, str]], 
                      json_schema: Optional[Dict[str, Any]] = None,
                      **kwargs) -> Dict[str, Any]:
        """
        LLM API 호출 (각 프로바이더별로 구현)
        
        Args:
            messages: 메시지 리스트 [{"role": "system", "content": "..."}, ...]
            json_schema: JSON 스키마 (structured output용)
            **kwargs: 추가 파라미터
            
        Returns:
            LLM 응답 딕셔너리
        """
        pass
    
    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """비용 계산"""
        input_cost = input_tokens * (self.config.cost_per_input_token or 0.0)
        output_cost = output_tokens * (self.config.cost_per_output_token or 0.0)
        return input_cost + output_cost
    
    def update_stats(self, input_tokens: int, output_tokens: int, cost: float, 
                   request_id: str = None, call_stage: int = None, 
                   user_id: str = None, session_id: str = None, conversation_id = None,
                   processing_time_ms: int = None, response_success: bool = True, 
                   error_message: str = None):
        """통계 업데이트 및 데이터베이스 저장"""
        self.request_count += 1
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_tokens_used += input_tokens + output_tokens
        self.total_cost += cost
        
        # 데이터베이스에 API 호출 기록 저장
        if request_id and call_stage:
            try:
                from ..services.database_service import database_service
                
                # conversation_id가 문자열이면 UUID로 변환 시도, 실패하면 None
                conv_id = None
                if conversation_id:
                    try:
                        from uuid import UUID
                        if isinstance(conversation_id, str):
                            conv_id = UUID(conversation_id)
                        else:
                            conv_id = conversation_id
                    except (ValueError, TypeError):
                        conv_id = None  # 유효하지 않은 UUID면 None
                
                database_service.save_llm_api_call(
                    request_id=request_id,
                    call_stage=call_stage,
                    provider=self.config.provider.value,
                    model_name=self.config.model_name,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost_per_input_token=float(self.config.cost_per_input_token or 0.0),
                    cost_per_output_token=float(self.config.cost_per_output_token or 0.0),
                    processing_time_ms=processing_time_ms,
                    user_id=user_id,
                    session_id=session_id,
                    conversation_id=conv_id,
                    response_success=response_success,
                    error_message=error_message
                )
            except Exception as e:
                print(f"⚠️ 데이터베이스 저장 실패: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """통계 반환"""
        return {
            "provider": self.config.provider.value,
            "model": self.config.model_name,
            "request_count": self.request_count,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_tokens_used": self.total_tokens_used,
            "total_cost": self.total_cost,
            "average_tokens_per_request": self.total_tokens_used / max(1, self.request_count),
            "input_cost": self.total_input_tokens * (self.config.cost_per_input_token or 0.0),
            "output_cost": self.total_output_tokens * (self.config.cost_per_output_token or 0.0)
        }
    
    def extract_json_from_markdown(self, content: str) -> str:
        """
        마크다운 코드 블록이나 기타 형식에서 JSON 추출
        공통 유틸리티 메서드
        """
        import re
        
        cleaned = content.strip()
        
        # Case 1: ```json { ... } ``` 형태
        json_block_pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
        match = re.search(json_block_pattern, cleaned, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        # Case 2: 백틱으로 감싼 경우 `{ ... }`
        backtick_pattern = r'`([^`]*?{.*?}[^`]*?)`'
        match = re.search(backtick_pattern, cleaned, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # Case 3: "JSON:" 라벨 이후의 내용
        json_label_pattern = r'(?:JSON|json):\s*(.+?)(?:\n|$)'
        match = re.search(json_label_pattern, cleaned, re.DOTALL | re.IGNORECASE)
        if match:
            potential_json = match.group(1).strip()
            if potential_json.startswith('{') and potential_json.endswith('}'):
                return potential_json
        
        # Case 4: 첫 번째로 발견되는 { ... } 블록 추출
        brace_pattern = r'(\{.*\})'
        match = re.search(brace_pattern, cleaned, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # Case 5: 원본이 이미 JSON 형태인 경우
        if cleaned.startswith('{') and cleaned.endswith('}'):
            return cleaned
        
        # Case 6: [ ... ] 배열 형태
        if cleaned.startswith('[') and cleaned.endswith(']'):
            return cleaned
        
        return cleaned
    
    def robust_json_parse(self, content: str) -> Dict[str, Any]:
        """
        견고한 JSON 파싱 - 여러 방법으로 시도
        공통 유틸리티 메서드
        """
        import json
        import re
        
        # 방법 1: 일반적인 JSON 파싱
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # 방법 2: 마크다운에서 JSON 추출 후 파싱
        try:
            extracted = self.extract_json_from_markdown(content)
            return json.loads(extracted)
        except json.JSONDecodeError:
            pass
        
        # 방법 3: 일반적인 문제들 수정 후 재시도
        try:
            # 트레일링 콤마 제거
            fixed_content = re.sub(r',\s*}', '}', content)
            fixed_content = re.sub(r',\s*]', ']', fixed_content)
            
            # 싱글 쿼트를 더블 쿼트로 변경
            fixed_content = re.sub(r"'([^']*)':", r'"\1":', fixed_content)
            fixed_content = re.sub(r":\s*'([^']*)'", r': "\1"', fixed_content)
            
            return json.loads(fixed_content)
        except json.JSONDecodeError:
            pass
        
        # 모든 시도가 실패한 경우
        raise json.JSONDecodeError(f"Unable to parse JSON from content: {content[:200]}...", content, 0)