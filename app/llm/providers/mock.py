"""
테스트용 Mock LLM 클라이언트
"""

import asyncio
from typing import List, Dict, Any, Optional

from ..base import LLMClient
from ...schemas.llm_schemas import LLMConfig


class MockLLMClient(LLMClient):
    """테스트용 Mock LLM 클라이언트"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.delay = 0.1  # 100ms 지연 시뮬레이션
    
    async def call_llm(self, 
                      messages: List[Dict[str, str]], 
                      json_schema: Optional[Dict[str, Any]] = None,
                      **kwargs) -> Dict[str, Any]:
        """Mock LLM 호출"""
        
        await asyncio.sleep(self.delay)  # 네트워크 지연 시뮬레이션
        
        # 메시지에서 요청 타입 추론
        system_message = messages[0]["content"] if messages else ""
        user_message = messages[-1]["content"] if len(messages) > 1 else ""
        
        # 대략적 토큰 계산
        total_tokens = len(system_message) // 4 + len(user_message) // 4 + 100
        input_tokens = int(total_tokens * 0.7)  # 입력 토큰 (70%)
        output_tokens = int(total_tokens * 0.3)  # 출력 토큰 (30%)
        
        cost = self.calculate_cost(input_tokens, output_tokens)
        self.update_stats(input_tokens, output_tokens, cost)
        
        # 1차 분석 요청인지 2차 생성 요청인지 판단
        if "대화 심리 분석 전문가" in system_message:
            # 1차 분석 응답 Mock
            return {
                "analysis": {
                    "primary_emotion": "curious",
                    "secondary_emotion": "hopeful",
                    "emotion_intensity": 0.7,
                    "intent": "getting_to_know",
                    "topic": "personal_life",
                    "intimacy_impact": 2.0,
                    "trust_impact": 1.5,
                    "affection_impact": 1.8,
                    "respect_impact": 1.2,
                    "attraction_impact": 1.0,
                    "impact_reason": f"사용자 메시지 '{user_message[:30]}...'에 대한 긍정적 반응 예상",
                    "keywords": ["대화", "관심", "친근함"],
                    "mentioned_topics": ["개인적 이야기"],
                    "requires_memory_storage": True,
                    "is_important_moment": False,
                    "triggers_event": None
                },
                "confidence_score": 0.85,
                "processing_notes": "Mock 분석 결과",
                "tokens_used": total_tokens,
                "cost": cost
            }
        else:
            # 2차 생성 응답 Mock
            return {
                "response": {
                    "main_response": f"안녕하세요! '{user_message[:20]}...'라고 말씀해주셨네요. 정말 흥미로운 이야기예요!",
                    "response_tone": "warm",
                    "response_style": "conversational",
                    "emotional_state": "happy",
                    "emotional_expression": {
                        "facial_expression": "bright warm smile",
                        "body_language": "leaning forward with interest",
                        "voice_tone": "gentle and enthusiastic"
                    },
                    "dialogue_actions": [
                        {
                            "action_type": "statement",
                            "content": "흥미로운 이야기네요",
                            "intensity": 0.7
                        }
                    ],
                    "scene_context": {
                        "location": "cozy coffee shop",
                        "time_of_day": "afternoon",
                        "atmosphere": "warm and welcoming",
                        "lighting": "soft natural sunlight",
                        "weather": "pleasant spring day"
                    },
                    "outfit_choice": {
                        "outfit_type": "casual",
                        "top": "cream knit sweater",
                        "bottom": "beige wide pants",
                        "shoes": "white sneakers",
                        "accessories": ["simple necklace"],
                        "style_reason": "comfortable casual style for friendly conversation"
                    },
                    "pose_and_gesture": {
                        "main_pose": "sitting at cafe table",
                        "hand_position": "hands on table",
                        "body_orientation": "facing forward",
                        "special_gesture": "gentle nod",
                        "pose_reason": "showing interest and engagement"
                    },
                    "conversation_hints": [
                        "more about personal interests",
                        "shared experiences",
                        "future plans"
                    ],
                    "inner_thoughts": "This person seems really interesting to talk to."
                },
                "generation_confidence": 0.90,
                "used_events": [],
                "reasoning_trace": "Mock 생성 과정 추적",
                "tokens_used": total_tokens,
                "cost": cost
            }