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
            # 프롬프트 생성
            context = self._create_analysis_context(request)
            prompt = self.prompt_builder.build_analysis_prompt(context)
            
            # LLM 메시지 구성
            messages = [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ]
            
            # JSON 스키마 생성
            json_schema = validate_analysis_schema()
            
            # LLM 호출
            llm_response = await self.llm_service.call_analysis_llm(
                messages=messages,
                json_schema=json_schema
            )
            
            if not llm_response.success:
                raise ValueError(f"LLM 호출 실패: {llm_response.error.error_message}")
            
            # 응답 파싱 및 검증
            response_data = llm_response.data
            analysis_result = ConversationAnalysisResponse(**response_data)
            
            return analysis_result
            
        except Exception as e:
            # 에러 시 기본 분석 결과 반환
            return self._create_fallback_analysis(request, str(e))
    
    def _create_analysis_context(self, request: ConversationAnalysisRequest) -> Dict[str, Any]:
        """
        분석용 컨텍스트 생성
        
        Args:
            request: 분석 요청
            
        Returns:
            프롬프트 컨텍스트
        """
        # 페르소나 기본 정보
        persona = self.persona_service.get_persona(request.persona_id)
        if not persona:
            raise ValueError(f"페르소나 '{request.persona_id}'를 찾을 수 없습니다")
        
        # 관계 상태 정보
        relationship = self.relationship_service.get_relationship(
            request.persona_id, request.persona_id, request.session_id
        )
        
        if relationship:
            metrics = relationship.metrics
        else:
            # 관계가 없으면 초기값 사용
            metrics = self.relationship_service.get_initial_metrics(persona)
        
        # 성격 요약 생성
        personality_summary = self._create_personality_summary(persona)
        
        # 최근 대화 히스토리 변환
        recent_conversations = self._format_conversation_history(request.conversation_history)
        
        # 세션 정보
        session_info = {
            "session_id": request.session_id,
            "time_of_day": "afternoon",  # 기본값, 나중에 동적으로 설정
            "conversation_turn": len(request.conversation_history) + 1
        }
        
        return create_analysis_context(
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
    
    def _create_personality_summary(self, persona) -> str:
        """페르소나 성격 요약 생성"""
        traits = []
        
        # MBTI 정보
        if persona.profile.mbti:
            traits.append(f"MBTI {persona.profile.mbti}")
        
        # 주요 성격 특성
        if persona.personality.traits:
            for category, trait_list in persona.personality.traits.items():
                if trait_list:
                    traits.extend(trait_list[:2])  # 각 카테고리에서 최대 2개
        
        # 직업 정보
        if persona.profile.occupation:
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