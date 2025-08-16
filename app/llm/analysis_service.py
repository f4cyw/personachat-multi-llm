"""
1차 LLM 분석 서비스
사용자 메시지 감정/의도 분석 및 관계 영향 예측
"""

import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime

from .prompt_builder import PromptBuilder, create_analysis_context
from .llm_client import LLMService
from ..schemas.llm_schemas import (
    ConversationAnalysisRequest, 
    ConversationAnalysisResponse,
    UserAnalysis,
    validate_analysis_schema
)
from ..services.persona_service import PersonaService
from ..services.relationship_service import RelationshipService
from ..services.query_storage_service import query_storage_service


class AnalysisService:
    """1차 LLM 분석 서비스"""
    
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
    
    async def analyze_conversation(self, request: ConversationAnalysisRequest) -> ConversationAnalysisResponse:
        """
        대화 분석 실행
        
        Args:
            request: 분석 요청
            
        Returns:
            분석 결과
        """
        try:
            print(f"🚀 Analysis Service - analyze_conversation 시작")
            print(f"  - user_message: {request.user_message[:50]}...")
            print(f"  - persona_id: {request.persona_id}")
            print(f"  - session_id: {request.session_id}")
            
            # 프롬프트 생성
            print(f"🔄 Analysis Service - 컨텍스트 생성 중...")
            context = self._create_analysis_context(request)
            print(f"✅ Analysis Service - 컨텍스트 생성 완료")
            
            print(f"🔄 Analysis Service - 프롬프트 빌드 중...")
            prompt = self.prompt_builder.build_analysis_prompt(context)
            print(f"✅ Analysis Service - 프롬프트 빌드 완료")
            
            # LLM 메시지 구성 - 캐싱 최적화
            # System: 페르소나 고정 정보 (캐시 가능)
            # User: 대화 히스토리, 관계 상태 등 동적 정보
            print(f"🔄 _build_optimized_messages 함수 호출 시작")
            messages = self._build_optimized_messages(context, prompt)
            print(f"✅ _build_optimized_messages 함수 호출 완료: {len(messages)}개 메시지")
            
            # JSON 스키마 생성
            json_schema = validate_analysis_schema()
            
            # LLM 호출
            print(f"🔄 Analysis Service - LLM 호출 시작")
            llm_response = await self.llm_service.call_analysis_llm(
                messages=messages,
                json_schema=json_schema
            )
            print(f"✅ Analysis Service - LLM 호출 완료: success={llm_response.success}")
            
            if not llm_response.success:
                print(f"❌ Analysis Service - LLM 호출 실패: {llm_response.error.error_message}")
                raise ValueError(f"LLM 호출 실패: {llm_response.error.error_message}")
            
            # 응답 파싱 및 검증
            print(f"🔄 Analysis Service - 응답 파싱 시작")
            response_data = llm_response.data
            analysis_result = ConversationAnalysisResponse(**response_data)
            print(f"✅ Analysis Service - 응답 파싱 완료")
            
            # 쿼리 저장 (백그라운드에서 실행)
            try:
                print(f"💾 Analysis 쿼리 저장 시작")
                print(f"  - user_id: {request.session_id.split('_')[0] if '_' in request.session_id else 'unknown'}")
                print(f"  - session_id: {request.session_id}")
                print(f"  - persona_id: {request.persona_id}")
                print(f"  - messages 개수: {len(messages)}")
                print(f"  - provider: {llm_response.provider.value if hasattr(llm_response, 'provider') else 'unknown'}")
                print(f"  - tokens_used: {llm_response.tokens_used or 0}")
                print(f"  - cost: {llm_response.cost_usd or 0.0}")
                
                saved_path = query_storage_service.save_analysis_query(
                    user_id=request.session_id.split('_')[0] if '_' in request.session_id else "unknown",
                    session_id=request.session_id,
                    conversation_id="unknown",  # Analysis에는 conversation_id가 없음
                    persona_id=request.persona_id,
                    messages=messages,
                    response=analysis_result.analysis.model_dump(),
                    provider=llm_response.provider.value if hasattr(llm_response, 'provider') else "unknown",
                    tokens_used=llm_response.tokens_used or 0,
                    cost=llm_response.cost_usd or 0.0
                )
                print(f"✅ Analysis 쿼리 저장 완료: {saved_path}")
            except Exception as save_error:
                print(f"⚠️ Analysis 쿼리 저장 실패: {save_error}")
                import traceback
                traceback.print_exc()
            
            return analysis_result
            
        except Exception as e:
            print(f"❌ Analysis Service - 전체 분석 프로세스 실패: {e}")
            import traceback
            traceback.print_exc()
            # 에러 시 기본 분석 결과 반환
            return self._create_fallback_analysis(request, str(e))
    
    def _build_optimized_messages(self, context: Dict[str, Any], prompt: Dict[str, str]) -> List[Dict[str, str]]:
        """
        캐싱 최적화를 위한 메시지 구조 생성
        
        System 메시지: 페르소나 고정 정보 (캐시 가능)
        User 메시지: 동적 정보 (대화 히스토리, 관계 상태 등)
        
        Args:
            context: 분석 컨텍스트
            prompt: 기존 프롬프트 (참고용)
            
        Returns:
            최적화된 메시지 구조
        """
        try:
            print(f"🚀 최적화된 분석 메시지 구성 시작")
            # 페르소나 고정 정보 (캐시 가능 - 시스템 메시지)
            persona = context.get('persona', {})
            persona_profile = persona.get('profile', {})
            persona_personality = persona.get('personality', {})
            persona_background = persona.get('background', {})
            
            system_content = f"""당신은 인간 관계와 감정 분석의 전문가입니다. 사용자의 대화를 다층적으로 분석하여 페르소나와의 관계 변화를 정확히 예측해야 합니다.

## 페르소나 정보 (분석 대상)
- **이름**: {persona_profile.get('name', 'Unknown')}
- **나이**: {persona_profile.get('age', 'Unknown')}
- **직업**: {persona_profile.get('occupation', 'Unknown')}
- **관계 타입**: {persona_profile.get('relationship_type', 'Unknown')}

### 성격 특성
{self._format_personality_traits(persona_personality)}

### 배경 정보
{self._format_background_info(persona_background)}

## 분석 프레임워크

### 1. 감정 분석 (Emotion Analysis)
- **주요 감정**: 표면적으로 드러나는 명확한 감정
- **부차 감정**: 내재된 미묘한 감정이나 복합 감정
- **감정 강도**: 0.0(매우 약함) ~ 1.0(매우 강함)
- **감정 맥락**: 현재 관계 단계와 과거 대화를 고려한 감정 해석

### 2. 의도 및 주제 분석 (Intent & Topic Analysis)
- **의도 파악**: 사용자가 달성하고자 하는 목표나 기대
  * 허용된 의도 값: greeting, question, confession, compliment, complaint, advice_seeking, sharing, invitation, goodbye, flirting, casual_talk, emotional_support
- **주제 분류**: 대화의 핵심 내용과 관심사
- **숨겨진 의미**: 직접적으로 표현되지 않은 진정한 의도

### 3. 관계 영향 평가 (Relationship Impact Assessment)
페르소나의 성격 특성과 관계 타입을 반드시 고려하여 평가하세요:

#### 평가 기준 (-10.0 ~ +10.0)
- **친밀도 (Intimacy)**: 개인적 정보 공유, 감정적 유대감
  * +5~+10: 깊은 개인 정보 공유, 강한 감정적 연결
  * +1~+4: 적당한 개인적 대화, 관심 표현
  * 0: 중립적, 표면적 대화
  * -1~-4: 거리감, 형식적 대화
  * -5~-10: 개인적 경계 침범, 불편함 표현

- **신뢰도 (Trust)**: 믿음, 의존성, 일관성
  * +5~+10: 완전한 신뢰, 중요한 비밀 공유
  * +1~+4: 신뢰감 증가, 약속 이행
  * 0: 중립적 신뢰 상태
  * -1~-4: 의심, 약속 파기
  * -5~-10: 배신, 거짓말 발각

- **호감도 (Affection)**: 애정, 따뜻함, 관심
  * +5~+10: 강한 애정 표현, 특별한 관심
  * +1~+4: 긍정적 감정, 우호적 태도
  * 0: 중립적 감정
  * -1~-4: 실망, 차가운 태도
  * -5~-10: 강한 부정적 감정, 거부감

- **존중도 (Respect)**: 인정, 가치 인식, 경의
  * +5~+10: 깊은 존경, 능력 인정
  * +1~+4: 긍정적 평가, 의견 존중
  * 0: 중립적 인식
  * -1~-4: 실망, 능력 의심
  * -5~-10: 경멸, 무시

- **매력도 (Attraction)**: 로맨틱 관계에서만 적용
  * +5~+10: 강한 로맨틱 끌림, 육체적 매력
  * +1~+4: 로맨틱한 관심, 설렘
  * 0: 중립적 매력도
  * -1~-4: 로맨틱 관심 감소
  * -5~-10: 로맨틱 거부감, 매력 상실

### 4. 맥락적 일관성 (Contextual Consistency)
- 현재 관계 단계의 특성을 반영
- 과거 대화 히스토리와의 연관성 고려
- 페르소나의 성격 특성에 맞는 반응 예측
- 관계 발전의 자연스러운 흐름 유지

### 5. 중요도 판단 (Significance Assessment)
- **메모리 저장 필요성**: 향후 대화에서 참조할 가치
- **중요한 순간**: 관계의 전환점이 되는 대화
- **이벤트 발생**: 특별한 반응이나 행동을 유발하는 상황

## 분석 지침
1. 메시지의 표면적 의미와 함축적 의미를 모두 분석하세요
2. 페르소나의 성격 특성과 관계 타입을 반드시 고려하세요
3. 현재 관계 단계와 과거 대화의 맥락을 충분히 반영하세요
4. 관계 영향 점수는 현실적이고 일관성 있게 평가하세요
5. 응답은 반드시 JSON 스키마에 정확히 맞춰 구조화하세요"""

            # 동적 정보 (유저 메시지)
            user_message = context.get('user_message', '')
            conversation_history = context.get('conversation_history', [])
            current_stage = context.get('current_stage', '')
            relationship_context = context.get('relationship_context', {})
            
            # 대화 히스토리 포맷팅
            history_text = ""
            if conversation_history:
                history_text = "\n## 최근 대화 히스토리:\n"
                for i, conv in enumerate(conversation_history[-5:], 1):
                    user_msg = conv.get('user', conv.get('content', ''))
                    assistant_msg = conv.get('assistant', conv.get('response', ''))
                    history_text += f"{i}. 사용자: {user_msg}\n   페르소나: {assistant_msg}\n"
            
            # 관계 상태 포맷팅
            relationship_text = ""
            if relationship_context:
                relationship_text = f"\n## 현재 관계 상태:\n"
                relationship_text += f"- 관계 단계: {current_stage}\n"
                for key, value in relationship_context.items():
                    relationship_text += f"- {key}: {value}\n"
            
            user_content = f"""## 분석할 사용자 메시지:
"{user_message}"
{history_text}
{relationship_text}

위 정보를 바탕으로 사용자의 메시지를 종합적으로 분석해주세요."""

            return [
                {"role": "system", "content": system_content.strip()},
                {"role": "user", "content": user_content.strip()}
            ]
            
        except Exception as e:
            print(f"🚨 최적화된 메시지 구성 실패, 기본 구조 사용: {e}")
            import traceback
            traceback.print_exc()
            # 실패 시 기존 구조 사용
            return [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ]
    
    def _format_personality_traits(self, personality: Dict[str, Any]) -> str:
        """성격 특성 포맷팅"""
        traits_text = ""
        
        if personality.get('traits', {}).get('positive'):
            positive_traits = personality['traits']['positive']
            traits_text += "**긍정적 특성**: " + ", ".join([
                trait.get('trait', trait) if isinstance(trait, dict) else str(trait) 
                for trait in positive_traits[:5]
            ]) + "\n"
        
        if personality.get('traits', {}).get('negative'):
            negative_traits = personality['traits']['negative']
            traits_text += "**부정적 특성**: " + ", ".join([
                trait.get('trait', trait) if isinstance(trait, dict) else str(trait)
                for trait in negative_traits[:3]
            ]) + "\n"
        
        if personality.get('communication_style'):
            traits_text += f"**소통 스타일**: {personality['communication_style']}\n"
        
        return traits_text.strip() if traits_text else "정보 없음"
    
    def _format_background_info(self, background: Dict[str, Any]) -> str:
        """배경 정보 포맷팅"""
        bg_text = ""
        
        if background.get('family'):
            bg_text += f"**가족**: {background['family']}\n"
        
        if background.get('education'):
            bg_text += f"**교육**: {background['education']}\n"
        
        if background.get('interests'):
            interests = background['interests']
            if isinstance(interests, list):
                bg_text += f"**관심사**: {', '.join(interests[:5])}\n"
            else:
                bg_text += f"**관심사**: {interests}\n"
        
        return bg_text.strip() if bg_text else "정보 없음"
    
    def _create_analysis_context(self, request: ConversationAnalysisRequest) -> Dict[str, Any]:
        """
        분석용 컨텍스트 생성
        
        Args:
            request: 분석 요청
            
        Returns:
            프롬프트 컨텍스트
        """
        try:
            print(f"🔄 Analysis Service - _create_analysis_context 시작")
            
            # 페르소나 기본 정보
            print(f"🔄 Analysis Service - 페르소나 로드 시작: {request.persona_id}")
            persona = self.persona_service.get_persona(request.persona_id)
            if not persona:
                raise ValueError(f"페르소나 '{request.persona_id}'를 찾을 수 없습니다")
            print(f"✅ Analysis Service - 페르소나 로드 완료")
            
            # 관계 상태 정보
            print(f"🔄 Analysis Service - 관계 정보 조회 시작")
            relationship = self.relationship_service.get_relationship(
                request.persona_id, request.persona_id, request.session_id
            )
            
            if relationship:
                metrics = relationship.metrics
                print(f"✅ Analysis Service - 기존 관계 정보 사용")
            else:
                # 관계가 없으면 초기값 사용
                metrics = self.relationship_service.get_initial_metrics(persona)
                print(f"✅ Analysis Service - 초기 관계 정보 사용")
            
            # 성격 요약 생성
            print(f"🔄 Analysis Service - 성격 요약 생성 시작")
            personality_summary = self._create_personality_summary(persona)
            print(f"✅ Analysis Service - 성격 요약 생성 완료")
            
            # 최근 대화 히스토리 변환
            print(f"🔄 Analysis Service - 대화 히스토리 포맷팅 시작")
            recent_conversations = self._format_conversation_history(request.conversation_history)
            print(f"✅ Analysis Service - 대화 히스토리 포맷팅 완료: {len(recent_conversations)}개")
            
            # 세션 정보
            print(f"🔄 Analysis Service - 세션 정보 생성 시작")
            session_info = {
                "session_id": request.session_id,
                "time_of_day": "afternoon",  # 기본값, 나중에 동적으로 설정
                "conversation_turn": len(request.conversation_history) + 1
            }
            print(f"✅ Analysis Service - 세션 정보 생성 완료")
            
            print(f"🔄 Analysis Service - create_analysis_context 호출 시작")
            result = create_analysis_context(
                user_message=request.user_message,
                persona_name=persona.profile.name,
                relationship_type=persona.profile.relationship_type,
                current_stage=request.current_stage,
                personality_summary=personality_summary,
                intimacy=metrics.intimacy,
                trust=metrics.trust,
                affection=metrics.affection,
                respect=metrics.respect,
                attraction=metrics.attraction if persona.profile.relationship_type == "romantic" else None,
                conversation_count=relationship.conversation_count if relationship else 0,
                days_at_stage=relationship.days_at_stage if relationship else 0,
                recent_conversations=recent_conversations,
                session_info=session_info
            )
            print(f"✅ Analysis Service - create_analysis_context 호출 완료")
            return result
            
        except Exception as e:
            print(f"❌ Analysis Service - _create_analysis_context 실패: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def _create_personality_summary(self, persona) -> str:
        """페르소나 성격 요약 생성"""
        traits = []
        
        # MBTI 정보 (personality에 있음)
        if hasattr(persona, 'personality') and hasattr(persona.personality, 'mbti') and persona.personality.mbti:
            traits.append(f"MBTI {persona.personality.mbti}")
        
        # 주요 성격 특성
        if hasattr(persona, 'personality') and hasattr(persona.personality, 'traits') and persona.personality.traits:
            # positive traits
            if hasattr(persona.personality.traits, 'positive') and persona.personality.traits.positive:
                for trait in persona.personality.traits.positive[:2]:
                    if hasattr(trait, 'trait'):
                        traits.append(trait.trait)
                    else:
                        traits.append(str(trait))
            
            # negative traits (1개만)
            if hasattr(persona.personality.traits, 'negative') and persona.personality.traits.negative:
                for trait in persona.personality.traits.negative[:1]:
                    if hasattr(trait, 'trait'):
                        traits.append(trait.trait)
                    else:
                        traits.append(str(trait))
        
        # 직업 정보
        if hasattr(persona, 'profile') and hasattr(persona.profile, 'occupation') and persona.profile.occupation:
            traits.append(persona.profile.occupation)
        
        return ", ".join(traits[:5])  # 최대 5개 특성
    
    def _format_conversation_history(self, history: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """대화 히스토리 포맷팅"""
        formatted = []
        
        for i, conv in enumerate(history[-5:]):  # 최근 5개만
            formatted.append({
                "user": conv.get("user", conv.get("content", "")),
                "assistant": conv.get("assistant", conv.get("response", "")),
                "timestamp": conv.get("timestamp", f"2024-01-15T{14+i}:30:00Z"),
                "mood": conv.get("mood", "neutral")
            })
        
        return formatted
    
    def _create_fallback_analysis(self, request: ConversationAnalysisRequest, error: str) -> ConversationAnalysisResponse:
        """
        에러 시 기본 분석 결과 생성
        
        Args:
            request: 원본 요청
            error: 에러 메시지
            
        Returns:
            기본 분석 결과
        """
        # 간단한 키워드 추출 (메시지에서 명사 추출)
        keywords = [word for word in request.user_message.split() if len(word) > 2][:3]
        if not keywords:
            keywords = ["대화", "소통"]
        
        fallback_analysis = UserAnalysis(
            primary_emotion="neutral",
            emotion_intensity=0.5,
            intent="casual_talk",
            topic="other",
            intimacy_impact=0.5,
            trust_impact=0.3,
            affection_impact=0.2,
            respect_impact=0.1,
            attraction_impact=0.0,
            impact_reason=f"시스템 에러로 인한 기본 분석 (에러: {error[:50]}...)",
            keywords=keywords,
            mentioned_topics=[],
            requires_memory_storage=False,
            is_important_moment=False,
            triggers_event=None
        )
        
        return ConversationAnalysisResponse(
            analysis=fallback_analysis,
            confidence_score=0.3,
            processing_notes=f"Fallback analysis due to error: {error}"
        )
    
    async def batch_analyze_conversations(self, 
                                        requests: List[ConversationAnalysisRequest]) -> List[ConversationAnalysisResponse]:
        """
        여러 대화 배치 분석
        
        Args:
            requests: 분석 요청 목록
            
        Returns:
            분석 결과 목록
        """
        # 병렬 처리
        tasks = [self.analyze_conversation(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 예외 처리
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                # 예외 발생 시 기본 분석 결과 생성
                processed_results.append(
                    self._create_fallback_analysis(requests[i], str(result))
                )
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_analysis_statistics(self) -> Dict[str, Any]:
        """분석 통계 반환"""
        return self.llm_service.get_all_stats()


# 전역 분석 서비스 인스턴스
analysis_service = AnalysisService()