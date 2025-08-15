"""
2차 LLM 응답 생성 서비스
페르소나 응답 생성 및 이미지 프롬프트 조합
"""

import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime

from .prompt_builder import PromptBuilder, create_generation_context
from .llm_client import LLMService
from ..schemas.llm_schemas import (
    ResponseGenerationRequest,
    ResponseGenerationResponse, 
    PersonaResponse,
    UserAnalysis,
    validate_response_schema,
    generate_image_prompt
)
from ..services.persona_service import PersonaService
from ..services.relationship_service import RelationshipService


class GenerationService:
    """2차 LLM 응답 생성 서비스"""
    
    def __init__(self,
                 prompt_builder: Optional[PromptBuilder] = None,
                 llm_service: Optional[LLMService] = None,
                 persona_service: Optional[PersonaService] = None,
                 relationship_service: Optional[RelationshipService] = None):
        """
        초기화
        
        Args:
            prompt_builder: 프롬프트 빌더
            llm_service: LLM 서비스
            persona_service: 페르소나 서비스
            relationship_service: 관계 서비스
        """
        self.prompt_builder = prompt_builder or PromptBuilder()
        self.llm_service = llm_service or LLMService()
        self.persona_service = persona_service or PersonaService()
        self.relationship_service = relationship_service or RelationshipService()
    
    async def generate_response(self, request: ResponseGenerationRequest) -> ResponseGenerationResponse:
        """
        페르소나 응답 생성
        
        Args:
            request: 응답 생성 요청
            
        Returns:
            생성된 응답
        """
        try:
            print(f"🔄 2차 생성 시작: {request.persona_id}")
            
            # 페르소나 정보 로드
            persona = self.persona_service.get_persona(request.persona_id)
            if not persona:
                raise ValueError(f"페르소나 '{request.persona_id}'를 찾을 수 없습니다")
            
            print(f"✅ 페르소나 로드 완료: {type(persona)}")
            
            # 프롬프트 생성 컨텍스트 구성
            print(f"🔄 컨텍스트 생성 시작")
            context = self._create_generation_context(request, persona)
            print(f"✅ 컨텍스트 생성 완료")
            
            # 관계 타입에 맞는 시스템 템플릿 선택
            system_template_type = self._get_system_template_type(persona.profile.relationship_type)
            print(f"🔄 시스템 템플릿 타입: {system_template_type}")
            
            # 프롬프트 생성
            prompt = self.prompt_builder.build_generation_prompt(context, system_template_type)
            print(f"✅ 프롬프트 생성 완료")
            
            # LLM 메시지 구성
            messages = [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ]
            
            # JSON 스키마 생성
            json_schema = validate_response_schema()
            print(f"✅ JSON 스키마 생성 완료")
            
            # LLM 호출
            print(f"🔄 LLM 호출 시작")
            llm_response = await self.llm_service.call_generation_llm(
                messages=messages,
                json_schema=json_schema
            )
            print(f"✅ LLM 호출 완료: {llm_response.success}")
            
            if not llm_response.success:
                raise ValueError(f"LLM 호출 실패: {llm_response.error.error_message}")
            
            # 응답 파싱 및 검증
            response_data = llm_response.data
            print(f"🔍 응답 데이터 타입: {type(response_data)}")
            
            if not isinstance(response_data, dict):
                raise ValueError(f"응답 데이터가 딕셔너리가 아닙니다: {type(response_data)}")
            
            # JSON 파싱 에러 확인
            if "parsing_error" in response_data:
                raise ValueError(f"JSON 파싱 실패: {response_data.get('parsing_error')}")
            
            # 기본 응답 형태가 아닌 경우 (fallback 텍스트 응답)
            if "content" in response_data and "response" not in response_data:
                raise ValueError(f"LLM이 구조화된 JSON 대신 텍스트를 반환: {response_data.get('content', '')[:200]}...")
            
            if "response" not in response_data:
                raise ValueError("응답 데이터에 'response' 필드가 없습니다")
            
            # PersonaResponse 파싱
            print(f"🔄 PersonaResponse 파싱 시작")
            persona_response = PersonaResponse(**response_data["response"])
            print(f"✅ PersonaResponse 파싱 완료: {type(persona_response)}")
            
            # 이미지 프롬프트 서버사이드 생성 (임시로 간단하게)
            try:
                image_prompt = self._generate_image_prompt(persona, persona_response)
            except Exception as img_error:
                print(f"🚨 이미지 프롬프트 생성 실패, 기본값 사용: {img_error}")
                image_prompt = f"A beautiful young Korean woman, {persona.profile.name}, photorealistic, high quality, 8K resolution"
            
            # 최종 응답 생성
            generation_result = ResponseGenerationResponse(
                response=persona_response,
                generation_confidence=response_data.get("generation_confidence", 0.8),
                used_events=response_data.get("used_events", []),
                reasoning_trace=response_data.get("reasoning_trace", "Generated response"),
                image_prompt=image_prompt
            )
            
            return generation_result
            
        except Exception as e:
            # 에러 시 기본 응답 생성
            print(f"🚨 2차 생성 서비스 에러: {str(e)}")
            import traceback
            traceback.print_exc()
            return self._create_fallback_response(request, str(e))
    
    def _create_generation_context(self, 
                                 request: ResponseGenerationRequest,
                                 persona) -> Dict[str, Any]:
        """
        응답 생성용 컨텍스트 생성
        
        Args:
            request: 응답 생성 요청
            persona: 페르소나 데이터
            
        Returns:
            프롬프트 컨텍스트
        """
        # 관계 여정 정보 생성
        relationship_journey = {
            "total_conversations": len(request.conversation_history),
            "current_metrics": request.relationship_metrics
        }
        
        # 주요 순간들 (간단한 예시)
        key_moments = []
        if request.conversation_history:
            key_moments.append({
                "conversation": "첫 대화",
                "impact": "긍정적 첫인상",
                "metrics_change": {"intimacy": "+1.5", "trust": "+1.0"}
            })
        
        relationship_journey["key_moments"] = key_moments
        
        # 현재 상황 정보
        current_situation = {
            "time_of_day": "afternoon",  # 기본값
            "location": "cozy cafe",     # 기본값 - 나중에 동적으로 설정
            "persona_mood": "편안하고 호기심 많음",
            "energy_level": 0.8
        }
        
        # 대화 흐름 포맷팅
        conversation_flow = []
        for i, conv in enumerate(request.conversation_history[-3:]):  # 최근 3개
            conversation_flow.append({
                "user": conv.get("user", conv.get("content", "")),
                "assistant": conv.get("assistant", conv.get("response", "")),
                "relationship_change": {"intimacy": f"+{0.5 + i * 0.2}"}  # 예시
            })
        
        return create_generation_context(
            original_message=request.original_message,
            analysis_result=request.user_analysis.model_dump(),
            persona=persona.model_dump(),
            current_stage=request.current_stage,
            relationship_journey=relationship_journey,
            retrieved_memories=request.relevant_memories,
            similar_conversations=request.similar_conversations,
            current_situation=current_situation,
            conversation_flow=conversation_flow,
            triggered_events=request.triggered_events,
            available_dialogue_hints=request.available_dialogue_hints
        )
    
    def _get_system_template_type(self, relationship_type: str) -> str:
        """관계 타입에 맞는 시스템 템플릿 타입 반환"""
        if relationship_type == "romantic":
            return "romantic"
        elif relationship_type == "friendship":
            return "friendship"
        else:
            return "base"
    
    def _generate_image_prompt(self, persona, persona_response: PersonaResponse) -> str:
        """
        서버사이드에서 이미지 프롬프트 생성
        
        Args:
            persona: 페르소나 데이터
            persona_response: LLM 생성된 응답
            
        Returns:
            완성된 이미지 프롬프트
        """
        try:
            # 페르소나 외형 정보 추출 (안전하게 처리)
            if hasattr(persona, 'appearance') and persona.appearance:
                if hasattr(persona.appearance, 'model_dump'):
                    persona_appearance = persona.appearance.model_dump()
                elif isinstance(persona.appearance, dict):
                    persona_appearance = persona.appearance
                else:
                    # Pydantic 모델인 경우 dict()로 변환
                    persona_appearance = dict(persona.appearance) if persona.appearance else {}
            else:
                persona_appearance = {}
            
            print(f"🎨 페르소나 외형 정보: {type(persona_appearance)} - {persona_appearance}")
            
            # LLM이 생성한 상황 정보들
            scene_context = persona_response.scene_context
            outfit_choice = persona_response.outfit_choice
            pose_and_gesture = persona_response.pose_and_gesture
            emotional_expression = persona_response.emotional_expression
            
            # 이미지 프롬프트 생성
            image_prompt = generate_image_prompt(
                persona_appearance=persona_appearance,
                scene_context=scene_context,
                outfit_choice=outfit_choice,
                pose_and_gesture=pose_and_gesture,
                emotional_expression=emotional_expression
            )
            
            print(f"🖼️ 생성된 이미지 프롬프트: {image_prompt}")
            return image_prompt
            
        except Exception as e:
            # 에러 시 기본 프롬프트 반환
            print(f"🚨 이미지 프롬프트 생성 에러: {str(e)}")
            print(f"🚨 persona 타입: {type(persona)}")
            print(f"🚨 persona.appearance 타입: {type(getattr(persona, 'appearance', None))}")
            print(f"🚨 persona_response 타입: {type(persona_response)}")
            import traceback
            traceback.print_exc()
            return f"A beautiful young Korean woman, {persona.profile.name}, sitting in a cafe, smiling warmly, high quality, photorealistic"
    
    def _create_fallback_response(self, 
                                request: ResponseGenerationRequest, 
                                error: str) -> ResponseGenerationResponse:
        """
        에러 시 기본 응답 생성
        
        Args:
            request: 원본 요청
            error: 에러 메시지
            
        Returns:
            기본 응답
        """
        # 페르소나 기본 정보
        persona = self.persona_service.get_persona(request.persona_id)
        persona_name = persona.profile.name if persona else "AI"
        
        # 기본 응답 생성
        fallback_response = PersonaResponse(
            main_response=f"죄송해요, 지금 잠시 생각이 정리가 안 되네요. '{request.original_message}'에 대해 다시 한 번 말씀해 주실 수 있나요?",
            response_tone="gentle",
            response_style="conversational",
            emotional_state="confused",
            emotional_expression={
                "facial_expression": "slightly puzzled but gentle smile",
                "body_language": "leaning back thoughtfully",
                "voice_tone": "soft and apologetic"
            },
            dialogue_actions=[
                {
                    "action_type": "question",
                    "content": "다시 한 번 말씀해 주실 수 있나요?",
                    "intensity": 0.5
                }
            ],
            scene_context={
                "location": "quiet indoor space",
                "time_of_day": "afternoon",
                "atmosphere": "calm and peaceful",
                "lighting": "soft natural light"
            },
            outfit_choice={
                "outfit_type": "casual",
                "top": "comfortable sweater",
                "bottom": "casual pants",
                "shoes": "comfortable flats",
                "accessories": [],
                "style_reason": "comfortable everyday wear"
            },
            pose_and_gesture={
                "main_pose": "sitting comfortably",
                "hand_position": "hands in lap",
                "body_orientation": "facing forward",
                "pose_reason": "relaxed and approachable"
            },
            conversation_hints=["clarification", "repeat question", "different topic"],
            inner_thoughts="I need to focus better and give a proper response."
        )
        
        error_message = str(error)[:900] if len(str(error)) > 900 else str(error)
        return ResponseGenerationResponse(
            response=fallback_response,
            generation_confidence=0.3,
            used_events=[],
            reasoning_trace=f"Fallback: {error_message}"
        )
    
    async def batch_generate_responses(self, 
                                     requests: List[ResponseGenerationRequest]) -> List[ResponseGenerationResponse]:
        """
        여러 응답 배치 생성
        
        Args:
            requests: 응답 생성 요청 목록
            
        Returns:
            생성된 응답 목록
        """
        # 병렬 처리
        tasks = [self.generate_response(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 예외 처리
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                # 예외 발생 시 기본 응답 생성
                processed_results.append(
                    self._create_fallback_response(requests[i], str(result))
                )
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_generation_statistics(self) -> Dict[str, Any]:
        """생성 통계 반환"""
        return self.llm_service.get_all_stats()


# 전역 응답 생성 서비스 인스턴스
generation_service = GenerationService()