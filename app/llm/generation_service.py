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
from ..services.query_storage_service import query_storage_service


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
            
            # LLM 메시지 구성 - 캐싱 최적화
            # System: 페르소나 고정 정보 (캐시 가능)
            # User: 대화 컨텍스트, 관계 상태 등 동적 정보
            print(f"🔄 _build_optimized_generation_messages 함수 호출 시작")
            messages = self._build_optimized_generation_messages(request, persona, context)
            print(f"✅ _build_optimized_generation_messages 함수 호출 완료: {len(messages)}개 메시지")
            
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
            
            # LLM 응답 형태 확인 및 PersonaResponse 파싱
            print(f"🔄 PersonaResponse 파싱 시작")
            
            # LLM이 response 필드로 감싸서 응답하는 경우와 직접 응답하는 경우 모두 처리
            if "response" in response_data:
                # response 필드로 감싸진 경우
                raw_response = response_data["response"]
            else:
                # 직접 PersonaResponse 필드들이 루트에 있는 경우
                raw_response = response_data
            
            # 필수 필드들에 대한 기본값 설정 (LLM이 일부 필드만 반환하는 경우 대비)
            persona_response_data = self._ensure_required_fields(raw_response)
            persona_response = PersonaResponse(**persona_response_data)
            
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
            
            # 쿼리 저장 (백그라운드에서 실행)
            try:
                print(f"💾 Generation 쿼리 저장 시작")
                query_storage_service.save_generation_query(
                    user_id=request.session_id.split('_')[0] if '_' in request.session_id else "unknown",
                    session_id=request.session_id,
                    conversation_id=request.conversation_id or "unknown",
                    persona_id=request.persona_id,
                    messages=messages,
                    response=persona_response.model_dump(),
                    provider=llm_response.provider.value if hasattr(llm_response, 'provider') else "unknown",
                    tokens_used=llm_response.tokens_used or 0,
                    cost=llm_response.cost_usd or 0.0
                )
                print(f"✅ Generation 쿼리 저장 완료")
            except Exception as save_error:
                print(f"⚠️ Generation 쿼리 저장 실패: {save_error}")
            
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
    
    def _build_optimized_generation_messages(self, 
                                           request: ResponseGenerationRequest,
                                           persona,
                                           context: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        캐싱 최적화를 위한 생성 메시지 구조
        
        System 메시지: 페르소나 고정 정보 (캐시 가능)
        User 메시지: 동적 정보 (대화 상황, 관계 변화 등)
        
        Args:
            request: 응답 생성 요청
            persona: 페르소나 정보
            context: 생성 컨텍스트
            
        Returns:
            최적화된 메시지 구조
        """
        try:
            print(f"🚀 최적화된 생성 메시지 구성 시작")
            # 시스템 메시지: 페르소나 고정 정보 (캐시 가능)
            persona_profile = persona.profile
            persona_personality = persona.personality
            persona_appearance = persona.appearance
            persona_background = persona.profile.background
            
            system_content = f"""당신은 {persona_profile.name}이라는 페르소나로 살아있는 대화를 하는 AI입니다. 1차 분석 결과를 바탕으로 사용자의 감정과 의도에 맞는 자연스럽고 매력적인 응답을 생성해야 합니다.

## 페르소나 기본 정보
- **이름**: {persona_profile.name}
- **나이**: {persona_profile.age}세  
- **직업**: {persona_profile.occupation}
- **관계 타입**: {persona_profile.relationship_type}

### 성격 특성 및 말투
{self._format_persona_personality(persona_personality)}

### 외형 정보
{self._format_persona_appearance(persona_appearance)}

### 배경 정보
{self._format_persona_background(persona_background)}

## 응답 생성 원칙

### 1. 페르소나 일관성 (Persona Consistency)
- **성격 반영**: 위 성격 특성을 일관되게 유지하며 대화하세요
- **말투 유지**: 개인의 고유한 말투와 어조를 지속적으로 표현하세요
- **가치관 일치**: 페르소나의 배경과 가치관에 맞는 반응을 보이세요

### 2. 감정적 지능 (Emotional Intelligence)
- **감정 공감**: 사용자의 감정 상태를 정확히 파악하고 적절히 반응하세요
- **감정 표현**: 페르소나의 감정을 자연스럽고 진정성 있게 표현하세요
- **분위기 조절**: 대화의 흐름에 맞춰 적절한 분위기를 만들어가세요

### 3. 관계 인식 (Relationship Awareness)
- **단계별 접근**: 현재 관계 단계에 맞는 친밀도와 거리감을 유지하세요
- **점진적 발전**: 관계가 자연스럽게 발전할 수 있도록 적절한 신호를 보내세요
- **경계 존중**: 관계 단계를 뛰어넘지 않는 적절한 선을 유지하세요

### 4. 대화 품질 (Conversation Quality)
- **자연스러움**: 기계적이지 않은 살아있는 대화를 만들어가세요
- **흥미 유발**: 사용자가 계속 대화하고 싶어하는 매력적인 응답을 하세요
- **개성 표현**: 뻔하지 않은 개성 있고 특별한 반응을 보여주세요

### 5. 기술적 요구사항
- **JSON 형식**: 반드시 구조화된 JSON 형태로 응답하세요
- **언어 분리**: main_response는 한국어, 이미지 관련 정보는 영어로 작성하세요
- **길이 제한**: 각 필드의 최대 길이를 준수하세요 (emotional_expression 각 필드: 100자)
- **필수 필드**: 모든 required 필드를 빠짐없이 포함하세요

### 6. 허용된 열거형 값들
- **response_tone**: warm, playful, romantic, supportive, casual, serious, flirty, caring, excited, gentle, confident, shy
- **response_style**: conversational, storytelling, questioning, reassuring, teasing, informative, emotional, humorous
- **emotional_state**: happy, excited, romantic, friendly, caring, playful, confident, content, calm, sad, angry, nervous, confused, shy, worried, frustrated, disappointed, surprised, neutral"""

            # 유저 메시지: 동적 정보
            user_analysis = request.user_analysis
            original_message = request.original_message
            conversation_history = request.conversation_history
            relationship_metrics = request.relationship_metrics
            current_stage = request.current_stage
            
            # 사용자 분석 결과 포맷팅
            analysis_text = f"""## 사용자 분석 결과
- **원본 메시지**: "{original_message}"
- **주요 감정**: {user_analysis.primary_emotion} (강도: {user_analysis.emotion_intensity})
- **대화 의도**: {user_analysis.intent}
- **대화 주제**: {user_analysis.topic}
- **키워드**: {', '.join(user_analysis.keywords)}
- **관계 영향**: 친밀도({user_analysis.intimacy_impact:+.1f}), 신뢰도({user_analysis.trust_impact:+.1f}), 호감도({user_analysis.affection_impact:+.1f}), 존중도({user_analysis.respect_impact:+.1f}), 매력도({user_analysis.attraction_impact:+.1f})"""

            # 대화 히스토리 포맷팅
            print(f"🔍 대화 히스토리 디버깅: conversation_history = {conversation_history}")
            print(f"🔍 대화 히스토리 길이: {len(conversation_history) if conversation_history else 0}")
            
            history_text = ""
            if conversation_history:
                history_text = "\n## 최근 대화 흐름:\n"
                for i, conv in enumerate(conversation_history[-3:], 1):
                    print(f"🔍 대화 {i}: {conv}")
                    # 올바른 필드명 사용: user_message, ai_response 또는 user/assistant
                    user_msg = conv.get('user_message', conv.get('user', conv.get('content', '')))
                    assistant_msg = conv.get('ai_response', conv.get('assistant', conv.get('response', '')))
                    history_text += f"{i}. 사용자: {user_msg}\n   {persona_profile.name}: {assistant_msg}\n"
                print(f"✅ 생성된 history_text: {history_text}")
            else:
                print(f"⚠️ 대화 히스토리가 비어있음 - history_text는 빈 문자열")
            
            # 관계 상태 포맷팅
            relationship_text = f"""
## 현재 관계 상태
- **관계 단계**: {current_stage}
- **친밀도**: {relationship_metrics.get('intimacy', 0):.1f}/20
- **신뢰도**: {relationship_metrics.get('trust', 0):.1f}/20
- **호감도**: {relationship_metrics.get('affection', 0):.1f}/20
- **존중도**: {relationship_metrics.get('respect', 0):.1f}/20
- **매력도**: {relationship_metrics.get('attraction', 0):.1f}/20"""

            # 검색된 컨텍스트 정보
            context_text = ""
            if request.relevant_memories:
                context_text += f"\n## 관련 기억들:\n"
                for memory in request.relevant_memories[:3]:
                    context_text += f"- {memory.get('content', memory.get('title', '기억'))}\n"
            
            if request.similar_conversations:
                context_text += f"\n## 유사한 과거 대화:\n"
                for conv in request.similar_conversations[:2]:
                    context_text += f"- {conv.get('summary', conv.get('content', '대화'))}\n"

            user_content = f"""{analysis_text}
{history_text}
{relationship_text}
{context_text}

## 응답 생성 지침

### 핵심 목표
사용자의 "{original_message}"에 대해 {persona_profile.name}의 개성이 살아있는 매력적인 응답을 생성하세요.

### 분석 결과 활용
- **감정 반응**: 사용자의 {user_analysis.primary_emotion} 감정(강도: {user_analysis.emotion_intensity})에 적절히 공감하고 반응하세요
- **의도 파악**: {user_analysis.intent} 의도를 정확히 이해하고 그에 맞는 응답을 하세요
- **관계 변화**: 예상되는 관계 영향을 고려하여 자연스러운 관계 발전을 도모하세요

### 응답 요구사항
1. **main_response**: 자연스럽고 매력적인 한국어 응답 (10-800자)
2. **response_tone**: warm, playful, romantic, supportive, casual, serious, flirty, caring, excited, gentle, confident, shy 중 선택
3. **response_style**: conversational, storytelling, questioning, reassuring, teasing, informative, emotional, humorous 중 선택  
4. **emotional_state**: happy, excited, romantic, friendly, caring, playful, confident, content, calm, sad, angry, nervous, confused, shy, worried, frustrated, disappointed, surprised, neutral 중 선택
5. **dialogue_actions**: 1-3개의 구체적인 대화 액션 포함 (action_type: question, statement, suggestion, compliment, tease, concern)
6. **이미지 정보**: scene_context, outfit_choice, pose_and_gesture, emotional_expression 모두 영어로 작성
7. **conversation_hints**: 다음 대화로 이어질 수 있는 힌트 제공 (선택사항)

반드시 모든 필수 필드를 포함하여 JSON 스키마에 정확히 맞춰 응답하세요."""

            return [
                {"role": "system", "content": system_content.strip()},
                {"role": "user", "content": user_content.strip()}
            ]
            
        except Exception as e:
            print(f"🚨 최적화된 생성 메시지 구성 실패, 기본 구조 사용: {e}")
            import traceback
            traceback.print_exc()
            # 실패 시 기존 구조 사용
            prompt = self.prompt_builder.build_generation_prompt(context, "base")
            return [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ]
    
    def _format_persona_personality(self, personality) -> str:
        """페르소나 성격 포맷팅 (완전한 정보 포함)"""
        traits_text = ""
        
        try:
            # MBTI 정보
            if hasattr(personality, 'mbti') and personality.mbti:
                traits_text += f"**MBTI**: {personality.mbti}\n"
            
            # 성격 특성
            if hasattr(personality, 'traits') and personality.traits:
                if hasattr(personality.traits, 'positive') and personality.traits.positive:
                    positive_traits = [
                        trait.trait if hasattr(trait, 'trait') else str(trait) 
                        for trait in personality.traits.positive
                    ]
                    traits_text += f"**긍정적 특성**: {', '.join(positive_traits)}\n"
                
                if hasattr(personality.traits, 'negative') and personality.traits.negative:
                    negative_traits = [
                        trait.trait if hasattr(trait, 'trait') else str(trait)
                        for trait in personality.traits.negative
                    ]
                    traits_text += f"**부정적 특성**: {', '.join(negative_traits)}\n"
            
            # 소통 스타일
            if hasattr(personality, 'speaking_style') and personality.speaking_style:
                if hasattr(personality.speaking_style, 'vocabulary'):
                    traits_text += f"**말투**: {personality.speaking_style.vocabulary}\n"
                if hasattr(personality.speaking_style, 'catchphrases') and personality.speaking_style.catchphrases:
                    catchphrases = personality.speaking_style.catchphrases[:3]  # 최대 3개
                    traits_text += f"**특징적 표현**: {', '.join(catchphrases)}\n"
            
            # 관심사와 취미
            if hasattr(personality, 'interests') and personality.interests:
                if isinstance(personality.interests, dict):
                    if 'loves' in personality.interests and personality.interests['loves']:
                        loves = personality.interests['loves'][:5]  # 최대 5개
                        traits_text += f"**좋아하는 것**: {', '.join(loves)}\n"
                    if 'dislikes' in personality.interests and personality.interests['dislikes']:
                        dislikes = personality.interests['dislikes'][:3]  # 최대 3개
                        traits_text += f"**싫어하는 것**: {', '.join(dislikes)}\n"
            
            # 가치관
            if hasattr(personality, 'values') and personality.values:
                if isinstance(personality.values, dict):
                    if 'core_values' in personality.values and personality.values['core_values']:
                        core_values = personality.values['core_values'][:3]
                        traits_text += f"**핵심 가치관**: {', '.join(core_values)}\n"
                    if 'life_philosophy' in personality.values and personality.values['life_philosophy']:
                        traits_text += f"**인생철학**: {personality.values['life_philosophy']}\n"
                
        except Exception as e:
            print(f"성격 정보 포맷팅 오류: {e}")
            traits_text = "성격 정보 로드 실패\n"
        
        return traits_text.strip() if traits_text else "성격 정보 없음"
    
    def _format_persona_appearance(self, appearance) -> str:
        """페르소나 외형 포맷팅 (상세 정보 포함)"""
        appearance_text = ""
        
        try:
            # 기본 외형 설명
            if hasattr(appearance, 'core_description') and appearance.core_description:
                appearance_text += f"**기본 외형**: {appearance.core_description}\n"
            
            # 상세 신체 정보
            if hasattr(appearance, 'physical') and appearance.physical:
                physical = appearance.physical
                
                if hasattr(physical, 'ethnicity') and physical.ethnicity:
                    appearance_text += f"**인종**: {physical.ethnicity}\n"
                
                if hasattr(physical, 'height') and physical.height:
                    appearance_text += f"**키**: {physical.height}\n"
                
                if hasattr(physical, 'body_type') and physical.body_type:
                    appearance_text += f"**체형**: {physical.body_type}\n"
                
                if hasattr(physical, 'face_shape') and physical.face_shape:
                    appearance_text += f"**얼굴형**: {physical.face_shape}\n"
                
                if hasattr(physical, 'skin_tone') and physical.skin_tone:
                    appearance_text += f"**피부톤**: {physical.skin_tone}\n"
                
                if hasattr(physical, 'eyes') and physical.eyes:
                    appearance_text += f"**눈**: {physical.eyes}\n"
                
                if hasattr(physical, 'eyebrows') and physical.eyebrows:
                    appearance_text += f"**눈썹**: {physical.eyebrows}\n"
                
                if hasattr(physical, 'hair') and physical.hair:
                    appearance_text += f"**머리**: {physical.hair}\n"
                
                if hasattr(physical, 'smile') and physical.smile:
                    appearance_text += f"**미소**: {physical.smile}\n"
                
                if hasattr(physical, 'overall_vibe') and physical.overall_vibe:
                    appearance_text += f"**전체적 분위기**: {physical.overall_vibe}\n"
            
            # 스타일 정보
            if hasattr(appearance, 'style') and appearance.style:
                style = appearance.style
                if isinstance(style, dict):
                    if 'clothing_style' in style and style['clothing_style']:
                        appearance_text += f"**의상 스타일**: {style['clothing_style']}\n"
                    if 'preferred_colors' in style and style['preferred_colors']:
                        colors = style['preferred_colors'][:3]  # 최대 3개
                        appearance_text += f"**선호 색상**: {', '.join(colors)}\n"
                    
        except Exception as e:
            print(f"외형 정보 포맷팅 오류: {e}")
            appearance_text = "외형 정보 로드 실패\n"
        
        return appearance_text.strip() if appearance_text else "외형 정보 없음"
    
    def _format_persona_background(self, background) -> str:
        """페르소나 배경 포맷팅 (상세 정보 포함)"""
        bg_text = ""
        
        try:
            if hasattr(background, 'family') and background.family:
                bg_text += f"**가족**: {background.family}\n"
            
            if hasattr(background, 'education') and background.education:
                bg_text += f"**교육**: {background.education}\n"
            
            if hasattr(background, 'career') and background.career:
                bg_text += f"**경력**: {background.career}\n"
            
            if hasattr(background, 'hobbies') and background.hobbies:
                hobbies = background.hobbies
                if isinstance(hobbies, list):
                    bg_text += f"**취미**: {', '.join(hobbies[:5])}\n"
                else:
                    bg_text += f"**취미**: {hobbies}\n"
            
            if hasattr(background, 'goals') and background.goals:
                goals = background.goals
                if isinstance(goals, list):
                    bg_text += f"**목표**: {', '.join(goals[:3])}\n"
                else:
                    bg_text += f"**목표**: {goals}\n"
            
            if hasattr(background, 'past_experiences') and background.past_experiences:
                bg_text += f"**과거 경험**: {background.past_experiences}\n"
            
            if hasattr(background, 'current_situation') and background.current_situation:
                bg_text += f"**현재 상황**: {background.current_situation}\n"
                    
        except Exception as e:
            print(f"배경 정보 포맷팅 오류: {e}")
            bg_text = "배경 정보 로드 실패\n"
        
        return bg_text.strip() if bg_text else "배경 정보 없음"
    
    def _ensure_required_fields(self, raw_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        LLM 응답에 누락된 필수 필드들을 기본값으로 채워넣기
        
        Args:
            raw_response: LLM의 원시 응답 데이터
            
        Returns:
            모든 필수 필드가 포함된 응답 데이터
        """
        from app.schemas.llm_schemas import (
            EmotionalExpression, DialogueAction, SceneContext, 
            OutfitChoice, PoseAndGesture
        )
        
        # 기본 응답 데이터 복사
        response_data = raw_response.copy()
        
        # 필수 필드들 기본값 설정
        if "response_style" not in response_data:
            response_data["response_style"] = "conversational"
        
        # emotional_state 검증 및 매핑 (enum 값으로 정규화)
        if "emotional_state" in response_data:
            emotion_mapping = {
                "proud": "happy",
                "confident": "excited",  # confident는 excited로 매핑
                "satisfaction": "happy",
                "satisfied": "happy",
                "passionate": "excited",
                "curious": "friendly",
                "focused": "neutral",
                "determined": "excited",
                "pleased": "happy",
                "enthusiastic": "excited",
                "calm": "neutral",
                "relaxed": "neutral"
            }
            
            # 유효한 enum 값들
            valid_emotions = ["happy", "sad", "angry", "excited", "nervous", "romantic", "friendly", "confused", "surprised", "neutral"]
            
            raw_emotion = response_data["emotional_state"].lower()
            if raw_emotion in emotion_mapping:
                response_data["emotional_state"] = emotion_mapping[raw_emotion]
            elif raw_emotion not in valid_emotions:
                response_data["emotional_state"] = "friendly"  # 기본값
        
        if "emotional_expression" not in response_data:
            response_data["emotional_expression"] = {
                "facial_expression": "natural smile",
                "body_language": "relaxed posture", 
                "voice_tone": "warm and friendly"
            }
        else:
            # emotional_expression 필수 필드 보완
            expr = response_data["emotional_expression"]
            if not isinstance(expr, dict):
                response_data["emotional_expression"] = {
                    "facial_expression": "natural smile",
                    "body_language": "relaxed posture", 
                    "voice_tone": "warm and friendly"
                }
            else:
                expr.setdefault("body_language", "relaxed posture")
                expr.setdefault("voice_tone", "warm and friendly")
                if "facial_expression" not in expr:
                    expr["facial_expression"] = "natural smile"
        
        if "dialogue_actions" not in response_data:
            response_data["dialogue_actions"] = [
                {
                    "action_type": "statement",
                    "content": response_data.get("main_response", "안녕하세요!")[:100],
                    "intensity": 0.7
                }
            ]
        
        # scene_context가 불완전한 경우 보완
        if "scene_context" not in response_data or not isinstance(response_data["scene_context"], dict):
            response_data["scene_context"] = {
                "location": "cozy indoor space",
                "time_of_day": "afternoon", 
                "atmosphere": "comfortable and relaxed",
                "lighting": "natural soft light"
            }
        else:
            # 필수 필드들 확인 및 기본값 설정
            scene = response_data["scene_context"]
            scene.setdefault("atmosphere", "comfortable")
            scene.setdefault("lighting", "natural light")
        
        # outfit_choice가 불완전한 경우 보완
        if "outfit_choice" not in response_data or not isinstance(response_data["outfit_choice"], dict):
            response_data["outfit_choice"] = {
                "outfit_type": "casual",
                "top": "comfortable sweater",
                "bottom": "casual pants", 
                "shoes": "comfortable shoes",
                "accessories": [],
                "style_reason": "comfortable everyday style"
            }
        else:
            # 필수 필드들 확인 및 기본값 설정
            outfit = response_data["outfit_choice"]
            outfit.setdefault("bottom", "casual pants")
            outfit.setdefault("shoes", "comfortable shoes")
            outfit.setdefault("accessories", [])
            outfit.setdefault("style_reason", "suitable for the occasion")
        
        # pose_and_gesture가 불완전한 경우 보완
        if "pose_and_gesture" not in response_data or not isinstance(response_data["pose_and_gesture"], dict):
            response_data["pose_and_gesture"] = {
                "main_pose": "sitting comfortably",
                "hand_position": "hands relaxed",
                "body_orientation": "facing forward",
                "pose_reason": "relaxed and approachable posture"
            }
        else:
            # 필수 필드들 확인 및 기본값 설정
            pose = response_data["pose_and_gesture"]
            pose.setdefault("hand_position", "hands relaxed")
            pose.setdefault("body_orientation", "facing forward")
            pose.setdefault("pose_reason", "natural and comfortable")
        
        return response_data
    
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