"""
Google Gemini 프로바이더 구현 (최신 Gen AI SDK 사용)
"""

import os
import time
import json
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from ..base import LLMClient
from ...schemas.llm_schemas import LLMConfig

load_dotenv()


class GeminiClient(LLMClient):
    """Google Gemini API 클라이언트 (최신 Gen AI SDK)"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY가 설정되지 않았습니다")
        
        try:
            # 최신 Google Gen AI SDK 사용
            from google import genai
            from google.genai import types
            
            self.client = genai.Client(api_key=api_key)
            self.types = types
        except ImportError:
            raise ImportError("google-genai 패키지가 설치되지 않았습니다. pip install google-genai")
    
    def _convert_messages_to_contents(self, messages: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """메시지를 Gemini 최신 SDK 형식으로 변환"""
        contents = []
        
        # 시스템 메시지 분리
        system_instruction = None
        for msg in messages:
            if msg["role"] == "system":
                system_instruction = msg["content"]
                break
        
        # 사용자/어시스턴트 메시지만 contents에 추가
        for msg in messages:
            if msg["role"] in ["user", "assistant"]:
                contents.append({
                    "role": msg["role"],
                    "parts": [{"text": msg["content"]}]
                })
        
        return contents, system_instruction
    
    async def call_llm(self, 
                      messages: List[Dict[str, str]], 
                      json_schema: Optional[Dict[str, Any]] = None,
                      **kwargs) -> Dict[str, Any]:
        """Google Gemini API 호출 (최신 SDK)"""
        
        start_time = time.time()
        try:
            contents, system_instruction = self._convert_messages_to_contents(messages)
            
            # 요청 파라미터 구성
            request_params = {
                "model": self.config.model_name,
                "contents": contents
            }
            
            # Generation config 설정 (작동하는 파일 설정 적용)
            # ⭐ PersonaResponse 스키마에 적정한 토큰 수 (실사용량 + 여유분)
            adjusted_max_tokens = max(self.config.max_tokens, 8000)  # 최소 8K 토큰 보장 (충분한 여유분)
            
            generation_config = {
                "temperature": self.config.temperature,
                "maxOutputTokens": adjusted_max_tokens,  # ⭐ 대폭 증가된 토큰 (16K 이상)
                "topP": 0.95,  # 더 다양한 응답 허용
                "topK": 40     # 더 창의적인 응답 허용
            }
            
            print(f"🚀 Gemini 토큰 설정: config={self.config.max_tokens}, adjusted={adjusted_max_tokens}")
            
            # ⭐ Gemini 단순화된 JSON 모드 (작동하는 파일 참고)
            if json_schema:
                # responseMimeType 사용 (작동하는 파일 참고)
                generation_config["responseMimeType"] = "application/json"
                
                print(f"🎯 Gemini JSON 모드 설정 완료 (스키마 없이)")
                
                # PersonaResponse 구조에 맞는 간단한 지침 추가
                if contents:
                    if "UserAnalysis" in str(json_schema):
                        # 1차 분석용 올바른 ConversationAnalysisResponse 스키마 지침
                        schema_instruction = """\n\nRespond with valid JSON containing exactly this structure:
{
  "analysis": {
    "primary_emotion": "happy",
    "emotion_intensity": 0.8,
    "intent": "sharing",
    "topic": "personal_life",
    "intimacy_impact": 0.3,
    "trust_impact": 0.2,
    "affection_impact": 0.4,
    "respect_impact": 0.0,
    "attraction_impact": 0.0,
    "impact_reason": "사용자가 긍정적인 감정을 공유하여 친밀도와 호감도가 점진적으로 증가함",
    "keywords": ["기분", "좋다"],
    "mentioned_topics": [],
    "requires_memory_storage": false,
    "is_important_moment": false,
    "triggers_event": null
  },
  "confidence_score": 0.95,
  "processing_notes": null
}

Use enum values: primary_emotion (happy/sad/angry/excited/nervous/romantic/friendly/confused/surprised/neutral), intent (greeting/question/confession/compliment/complaint/advice_seeking/sharing/invitation/goodbye/flirting/casual_talk/emotional_support), topic (personal_life/work_career/hobbies/relationships/dreams_goals/daily_routine/entertainment/food/travel/fashion_style/health_fitness/family/friends/memories/future_plans/other). Note: For casual conversations, use topic 'other'.

IMPACT GUIDELINES (realistic relationship development):
- Normal conversations: 0.1-0.5 impact (slow, gradual changes)
- Meaningful sharing: 0.5-1.5 impact (moderate development)
- Significant moments: 1.0-2.5 impact (important milestones only)
- Life-changing events: 2.0-3.0 impact (rare, major events only)
- NEVER exceed 3.0 impact in a single conversation
- Most conversations should be 0.1-1.0 range for realistic development"""
                    else:
                        # 2차 생성용 정확한 enum 지침
                        schema_instruction = """\n\nRespond with valid JSON containing exactly this structure:
{
  "main_response": "자연스러운 한국어 응답",
  "response_tone": "warm",
  "emotional_state": "happy",
  "scene_context": {"location": "카페", "time_of_day": "오후"},
  "outfit_choice": {"outfit_type": "캐주얼", "top": "스웨터", "bottom": "청바지", "shoes": "운동화", "accessories": []},
  "pose_and_gesture": {"main_pose": "앉아있기", "hand_position": "테이블 위", "body_orientation": "정면", "special_gesture": null},
  "emotional_expression": {"facial_expression": "미소"}
}

IMPORTANT ENUM VALUES:
- response_tone: exactly one of: "warm", "playful", "romantic", "supportive", "casual", "serious", "flirty", "caring", "excited", "gentle", "confident", "shy"
- emotional_state: exactly one of: "happy", "excited", "romantic", "friendly", "caring", "playful", "confident", "content", "calm", "sad", "angry", "nervous", "confused", "shy", "worried", "frustrated", "disappointed", "surprised", "neutral"
- accessories: MUST be an array/list, even if empty: []"""
                    contents[-1]["parts"][0]["text"] += schema_instruction
            
            request_params["config"] = self.types.GenerateContentConfig(**generation_config)
            
            # 시스템 명령어는 첫 번째 메시지에 추가 (최신 SDK 호환성)
            if system_instruction and contents:
                contents[0]["parts"][0]["text"] = system_instruction + "\n\n" + contents[0]["parts"][0]["text"]
            
            # ⭐ 작동하는 파일 방식: REST API 직접 호출
            import aiohttp
            api_key = os.getenv('GEMINI_API_KEY')
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.config.model_name}:generateContent?key={api_key}"
            
            # ⭐ 작동하는 파일 구조 적용
            payload = {
                "contents": contents,
                "generationConfig": generation_config
            }
            
            # 시스템 명령어는 systemInstruction 필드로 추가
            if system_instruction:
                payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response_raw:
                    response_data = await response_raw.json()
                    
            print(f"🔍 Gemini REST API 응답: {response_data}")
            
            # 응답에서 content 추출
            if 'candidates' in response_data and response_data['candidates']:
                candidate = response_data['candidates'][0]
                if 'content' in candidate and 'parts' in candidate['content']:
                    content = candidate['content']['parts'][0].get('text', '')
                else:
                    content = None
            else:
                content = None
            
            if not content:
                print(f"❌ Gemini REST API에서 빈 응답")
                print(f"📄 Raw response: {response_data}")
                raise Exception("Gemini API에서 빈 응답을 받았습니다")
            
            print(f"✅ 응답 내용 추출 성공: {len(content)}자")
            print(f"📝 응답 내용 미리보기: {content[:200]}...")
            
            # ⭐ finishReason 체크 - MAX_TOKENS으로 잘렸는지 확인
            finish_reason = None
            if 'candidates' in response_data and response_data['candidates']:
                finish_reason = response_data['candidates'][0].get('finishReason')
                print(f"🔍 Gemini finishReason: {finish_reason}")
                
                if finish_reason == 'MAX_TOKENS':
                    print(f"⚠️ 토큰 한계로 응답이 잘렸습니다! 토큰 수를 더 늘려야 합니다.")
                    print(f"📊 현재 설정: {adjusted_max_tokens} 토큰")
            
            # ⭐ JSON 응답 길이 체크 - 잘렸는지 확인
            if len(content) < 100:
                print(f"⚠️ 응답이 너무 짧음 ({len(content)}자) - 잘렸을 가능성")
            
            # JSON 유효성 사전 체크
            if json_schema and content:
                if not content.strip().endswith('}'):
                    print(f"⚠️ JSON이 완전하지 않음 - '}}'로 끝나지 않음")
                    print(f"📄 응답 끝부분: ...{content[-50:]}")
                if content.count('{') != content.count('}'):
                    print(f"⚠️ JSON 괄호 불일치 - 열기: {content.count('{')}, 닫기: {content.count('}')}")
                    
                # PersonaResponse 필수 필드 체크
                required_fields = ['main_response', 'emotional_state', 'scene_context']
                for field in required_fields:
                    if f'"{field}"' not in content:
                        print(f"⚠️ 필수 필드 누락: {field}")
                        
                print(f"📏 응답 길이: {len(content)}자, 토큰 제한: {adjusted_max_tokens}")
            
            # ⭐ REST API 응답에서 토큰 사용량 계산
            input_tokens = 0
            output_tokens = 0
            total_tokens = 0
            
            if 'usageMetadata' in response_data:
                usage_meta = response_data['usageMetadata']
                input_tokens = usage_meta.get('promptTokenCount', 0)
                output_tokens = usage_meta.get('candidatesTokenCount', 0)
                total_tokens = usage_meta.get('totalTokenCount', 0)
                
                # total이 없으면 합계 계산
                if total_tokens == 0:
                    total_tokens = input_tokens + output_tokens
                    
                print(f"📊 제미니 토큰 사용량: input={input_tokens}, output={output_tokens}, total={total_tokens}")
            else:
                # 토큰 정보가 없는 경우 추정
                prompt_text = str(contents)
                input_tokens = len(prompt_text) // 4
                output_tokens = len(content) // 4
                total_tokens = input_tokens + output_tokens
                print(f"⚠️ 제미니 토큰 추정값 사용: input={input_tokens}, output={output_tokens}")
            
            # 최소값 보장 (0이면 추정)
            if total_tokens == 0:
                input_tokens = max(input_tokens, len(str(contents)) // 4)
                output_tokens = max(output_tokens, len(content) // 4)
                total_tokens = input_tokens + output_tokens
            
            cost = self.calculate_cost(input_tokens, output_tokens)
            processing_time = int((time.time() - start_time) * 1000)
            
            # 통계 업데이트
            request_id = f"gemini_{int(time.time() * 1000)}_{self.config.model_name.replace('/', '_')}"
            self.update_stats(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost=cost,
                request_id=request_id,
                processing_time_ms=processing_time,
                response_success=True,
                **kwargs  # call_stage, user_id 등 메타데이터 전달
            )
            
            # ⭐ Gemini structured output 처리
            if json_schema and content:
                try:
                    # Gemini는 response_schema 사용 시 더 정확한 JSON을 반환
                    parsed_content = self.robust_json_parse(content)
                    
                    print(f"✅ Gemini JSON 파싱 성공: {list(parsed_content.keys())}")
                    
                    return {
                        **parsed_content,
                        "tokens_used": total_tokens,
                        "cost": cost
                    }
                except (json.JSONDecodeError, TypeError) as e:
                    print(f"❌ Gemini JSON 파싱 실패: {e}")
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
                    "cost": cost
                }
                
        except Exception as e:
            # 실패 통계 업데이트
            request_id = f"gemini_{int(time.time() * 1000)}_{self.config.model_name.replace('/', '_')}_failed"
            self.update_stats(
                input_tokens=0,
                output_tokens=0,
                cost=0,
                request_id=request_id,
                processing_time_ms=int((time.time() - start_time) * 1000),
                response_success=False,
                **kwargs
            )
            raise Exception(f"Gemini API 호출 실패: {str(e)}")