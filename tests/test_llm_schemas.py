"""
LLM 스키마 검증 및 파싱 테스트
"""

import pytest
import json
from datetime import datetime
from typing import Dict, Any

from app.schemas.llm_schemas import (
    # 기본 스키마
    ConversationAnalysisRequest,
    ConversationAnalysisResponse,
    ResponseGenerationRequest,
    ResponseGenerationResponse,
    FullConversationResponse,
    
    # 세부 모델들
    UserAnalysis,
    PersonaResponse,
    EmotionalExpression,
    DialogueAction,
    MemoryRelevance,
    
    # Enums
    EmotionType,
    IntentCategory,
    TopicCategory,
    ResponseTone,
    ResponseStyle,
    
    # 유틸리티
    validate_analysis_schema,
    validate_response_schema,
    get_full_schema_info
)


class TestLLMSchemaValidation:
    """LLM 스키마 검증 테스트"""
    
    def test_user_analysis_complete(self):
        """완전한 UserAnalysis 검증"""
        analysis_data = {
            "primary_emotion": "happy",
            "emotion_intensity": 0.8,
            "intent": "greeting",
            "topic": "personal_life",
            "intimacy_impact": 2.5,
            "trust_impact": 1.5,
            "affection_impact": 3.0,
            "respect_impact": 1.0,
            "attraction_impact": 2.0,
            "impact_reason": "친근하고 따뜻한 첫 인사로 긍정적인 인상을 주었습니다.",
            "keywords": ["안녕", "만나서 반가워", "인사"],
            "mentioned_topics": ["자기소개", "첫만남"],
            "relevant_memories": [
                {
                    "memory_id": "mem_001", 
                    "relevance_score": 0.7,
                    "reason": "비슷한 첫 만남 상황과 관련"
                }
            ],
            "requires_memory_storage": True,
            "is_important_moment": True,
            "triggers_event": "first_meeting"
        }
        
        analysis = UserAnalysis(**analysis_data)
        
        # 기본 필드 검증
        assert analysis.primary_emotion == EmotionType.HAPPY
        assert analysis.emotion_intensity == 0.8
        assert analysis.intent == IntentCategory.GREETING
        assert analysis.topic == TopicCategory.PERSONAL_LIFE
        
        # 관계 영향 검증
        assert -10.0 <= analysis.intimacy_impact <= 10.0
        assert -10.0 <= analysis.trust_impact <= 10.0
        assert len(analysis.impact_reason) >= 10
        
        # 키워드 검증
        assert len(analysis.keywords) >= 1
        assert all(isinstance(k, str) for k in analysis.keywords)
        
        # 메모리 검증
        assert len(analysis.relevant_memories) > 0
        memory = analysis.relevant_memories[0]
        assert 0.0 <= memory.relevance_score <= 1.0
        
        print(f"✅ UserAnalysis 완전 검증 성공: {len(analysis.keywords)}개 키워드")
    
    def test_user_analysis_minimal(self):
        """최소한의 UserAnalysis 검증"""
        minimal_data = {
            "primary_emotion": "neutral",
            "emotion_intensity": 0.5,
            "intent": "casual_talk", 
            "topic": "other",
            "intimacy_impact": 0.0,
            "trust_impact": 0.0,
            "affection_impact": 0.0,
            "respect_impact": 0.0,
            "attraction_impact": 0.0,
            "impact_reason": "평범한 일상 대화입니다",
            "keywords": ["일상"],
            "requires_memory_storage": False,
            "is_important_moment": False
        }
        
        analysis = UserAnalysis(**minimal_data)
        assert analysis.primary_emotion == EmotionType.NEUTRAL
        assert analysis.secondary_emotion is None
        assert len(analysis.relevant_memories) == 0
        
        print(f"✅ UserAnalysis 최소 검증 성공")
    
    def test_persona_response_complete(self):
        """완전한 PersonaResponse 검증"""
        response_data = {
            "main_response": "안녕하세요! 만나서 정말 반가워요. 오늘 날씨가 참 좋네요, 기분도 좋아지는 것 같아요.",
            "response_tone": "warm",
            "response_style": "conversational",
            "emotional_state": "happy",
            "emotional_expression": {
                "facial_expression": "밝고 따뜻한 미소",
                "body_language": "자연스럽게 앞으로 살짝 몸을 기울임",
                "voice_tone": "따뜻하고 친근한 목소리"
            },
            "dialogue_actions": [
                {
                    "action_type": "statement",
                    "content": "만나서 정말 반가워요",
                    "intensity": 0.8
                },
                {
                    "action_type": "question", 
                    "content": "오늘 어떻게 지내고 계신가요?",
                    "intensity": 0.6
                }
            ],
            "image_prompt": "A friendly young Korean woman with a warm smile, sitting in a cozy cafe, soft natural lighting, wearing casual but stylish clothes, large brown eyes, oval face shape, natural makeup",
            "conversation_hints": [
                "날씨에 대한 대화",
                "오늘의 기분이나 상태",
                "취미나 관심사"
            ],
            "inner_thoughts": "정말 좋은 사람 같아. 편안하게 대화할 수 있을 것 같아."
        }
        
        response = PersonaResponse(**response_data)
        
        # 기본 검증
        assert len(response.main_response) >= 10
        assert response.response_tone == ResponseTone.WARM
        assert response.emotional_state == EmotionType.HAPPY
        
        # 감정 표현 검증
        expr = response.emotional_expression
        assert len(expr.facial_expression) >= 1
        assert len(expr.body_language) >= 1
        assert len(expr.voice_tone) >= 1
        
        # 대화 액션 검증
        assert len(response.dialogue_actions) >= 1
        for action in response.dialogue_actions:
            assert 0.1 <= action.intensity <= 1.0
            assert len(action.content) >= 1
        
        # 이미지 프롬프트 검증
        assert len(response.image_prompt) >= 50
        
        print(f"✅ PersonaResponse 완전 검증 성공: {len(response.dialogue_actions)}개 액션")
    
    def test_conversation_analysis_request(self):
        """1차 LLM 요청 스키마 검증"""
        request_data = {
            "user_message": "안녕하세요! 처음 뵙겠습니다.",
            "persona_id": "yuna",
            "session_id": "session_test_001",
            "current_stage": "stranger",
            "conversation_history": [
                {"role": "user", "content": "이전 메시지"},
                {"role": "assistant", "content": "이전 응답"}
            ],
            "persona_traits": {
                "personality": "INFP",
                "age": 24,
                "interests": ["독서", "카페"]
            },
            "relationship_context": {
                "intimacy": 5.0,
                "trust": 10.0,
                "stage": "stranger"
            }
        }
        
        request = ConversationAnalysisRequest(**request_data)
        
        assert len(request.user_message) >= 1
        assert request.persona_id == "yuna"
        assert request.session_id == "session_test_001"
        assert len(request.conversation_history) <= 10
        
        print(f"✅ ConversationAnalysisRequest 검증 성공")
    
    def test_response_generation_request(self):
        """2차 LLM 요청 스키마 검증"""
        # 먼저 UserAnalysis 생성
        user_analysis = UserAnalysis(
            primary_emotion=EmotionType.HAPPY,
            emotion_intensity=0.7,
            intent=IntentCategory.GREETING,
            topic=TopicCategory.PERSONAL_LIFE,
            intimacy_impact=2.0,
            trust_impact=1.5,
            affection_impact=2.0,
            respect_impact=1.0,
            attraction_impact=1.5,
            impact_reason="친근한 첫 인사입니다",
            keywords=["안녕", "인사"],
            requires_memory_storage=True,
            is_important_moment=False
        )
        
        request_data = {
            "user_analysis": user_analysis,
            "original_message": "안녕하세요!",
            "persona_id": "yuna", 
            "session_id": "session_test_001",
            "current_stage": "stranger",
            "relationship_metrics": {
                "intimacy": 5.0,
                "trust": 10.0,
                "affection": 15.0,
                "respect": 20.0,
                "attraction": 10.0
            },
            "persona_profile": {
                "name": "유나",
                "age": 24,
                "personality": "INFP"
            },
            "conversation_history": [],
            "triggered_events": [],
            "available_dialogue_hints": ["첫 만남 대화", "자기소개"]
        }
        
        request = ResponseGenerationRequest(**request_data)
        
        assert request.user_analysis.primary_emotion == EmotionType.HAPPY
        assert request.original_message == "안녕하세요!"
        assert request.current_stage == "stranger"
        
        print(f"✅ ResponseGenerationRequest 검증 성공")
    
    def test_full_conversation_response(self):
        """전체 대화 응답 스키마 검증"""
        # 필요한 하위 객체들 생성
        user_analysis = UserAnalysis(
            primary_emotion=EmotionType.HAPPY,
            emotion_intensity=0.8,
            intent=IntentCategory.GREETING,
            topic=TopicCategory.PERSONAL_LIFE,
            intimacy_impact=2.5,
            trust_impact=2.0,
            affection_impact=2.0,
            respect_impact=1.5,
            attraction_impact=1.8,
            impact_reason="매우 긍정적인 첫 만남",
            keywords=["안녕", "반가워"],
            requires_memory_storage=True,
            is_important_moment=True
        )
        
        persona_response = PersonaResponse(
            main_response="안녕하세요! 만나서 정말 반가워요.",
            response_tone=ResponseTone.WARM,
            response_style=ResponseStyle.CONVERSATIONAL,
            emotional_state=EmotionType.HAPPY,
            emotional_expression=EmotionalExpression(
                facial_expression="밝은 미소",
                body_language="자연스러운 자세",
                voice_tone="따뜻한 목소리"
            ),
            dialogue_actions=[
                DialogueAction(
                    action_type="statement",
                    content="만나서 반가워요",
                    intensity=0.8
                )
            ],
            image_prompt="A friendly young woman with a warm smile in a cafe setting"
        )
        
        full_response = FullConversationResponse(
            session_id="session_test_001",
            persona_id="yuna",
            user_analysis=user_analysis,
            persona_response=persona_response,
            relationship_changes={
                "intimacy": 2.5,
                "trust": 2.0,
                "affection": 2.0,
                "respect": 1.5,
                "attraction": 1.8
            },
            new_relationship_stage="acquaintance",
            processing_time_ms=1500,
            total_tokens_used=350,
            cost_usd=0.0025
        )
        
        assert full_response.session_id == "session_test_001"
        assert full_response.persona_id == "yuna"
        assert full_response.new_relationship_stage == "acquaintance"
        assert full_response.processing_time_ms == 1500
        
        print(f"✅ FullConversationResponse 검증 성공")
    
    def test_schema_validation_errors(self):
        """스키마 검증 에러 테스트"""
        
        # 감정 강도 범위 초과
        with pytest.raises(Exception):
            UserAnalysis(
                primary_emotion=EmotionType.HAPPY,
                emotion_intensity=1.5,  # 1.0 초과
                intent=IntentCategory.GREETING,
                topic=TopicCategory.PERSONAL_LIFE,
                intimacy_impact=0.0,
                trust_impact=0.0,
                affection_impact=0.0,
                respect_impact=0.0,
                attraction_impact=0.0,
                impact_reason="테스트",
                keywords=["키워드"],
                requires_memory_storage=False,
                is_important_moment=False
            )
        
        # 관계 영향 범위 초과
        with pytest.raises(Exception):
            UserAnalysis(
                primary_emotion=EmotionType.HAPPY,
                emotion_intensity=0.5,
                intent=IntentCategory.GREETING,
                topic=TopicCategory.PERSONAL_LIFE,
                intimacy_impact=15.0,  # 10.0 초과
                trust_impact=0.0,
                affection_impact=0.0,
                respect_impact=0.0,
                attraction_impact=0.0,
                impact_reason="테스트",
                keywords=["키워드"],
                requires_memory_storage=False,
                is_important_moment=False
            )
        
        # 빈 키워드 리스트
        with pytest.raises(Exception):
            UserAnalysis(
                primary_emotion=EmotionType.HAPPY,
                emotion_intensity=0.5,
                intent=IntentCategory.GREETING,
                topic=TopicCategory.PERSONAL_LIFE,
                intimacy_impact=0.0,
                trust_impact=0.0,
                affection_impact=0.0,
                respect_impact=0.0,
                attraction_impact=0.0,
                impact_reason="테스트",
                keywords=[],  # 빈 리스트
                requires_memory_storage=False,
                is_important_moment=False
            )
        
        print(f"✅ 스키마 검증 에러 처리 테스트 성공")
    
    def test_json_schema_generation(self):
        """JSON 스키마 생성 테스트"""
        
        # 1차 분석 스키마
        analysis_schema = validate_analysis_schema()
        assert "properties" in analysis_schema
        assert "required" in analysis_schema
        assert "title" in analysis_schema
        
        # 2차 응답 스키마
        response_schema = validate_response_schema()
        assert "properties" in response_schema
        assert "required" in response_schema
        
        # 전체 스키마 정보
        full_schema = get_full_schema_info()
        assert "$defs" in full_schema
        assert "title" in full_schema
        
        # 스키마에 필요한 정보들이 있는지 확인
        analysis_props = analysis_schema["properties"]
        assert "analysis" in analysis_props
        assert "confidence_score" in analysis_props
        
        print(f"✅ JSON 스키마 생성 테스트 성공")
        print(f"   1차 분석 프로퍼티: {len(analysis_props)}")
        print(f"   전체 스키마 정의: {len(full_schema['$defs'])}")
    
    def test_enum_values(self):
        """Enum 값 테스트"""
        
        # EmotionType 테스트
        emotions = [e.value for e in EmotionType]
        assert "happy" in emotions
        assert "sad" in emotions
        assert "romantic" in emotions
        
        # IntentCategory 테스트
        intents = [i.value for i in IntentCategory]
        assert "greeting" in intents
        assert "confession" in intents
        assert "flirting" in intents
        
        # ResponseTone 테스트
        tones = [t.value for t in ResponseTone]
        assert "warm" in tones
        assert "romantic" in tones
        assert "playful" in tones
        
        print(f"✅ Enum 값 테스트 성공:")
        print(f"   감정 타입: {len(emotions)}개")
        print(f"   의도 카테고리: {len(intents)}개")
        print(f"   응답 톤: {len(tones)}개")
    
    def test_memory_relevance(self):
        """메모리 관련성 스키마 테스트"""
        
        memory_data = {
            "memory_id": "mem_first_meeting_001",
            "relevance_score": 0.85,
            "reason": "첫 만남 상황과 매우 유사한 맥락"
        }
        
        memory = MemoryRelevance(**memory_data)
        
        assert memory.memory_id == "mem_first_meeting_001"
        assert 0.0 <= memory.relevance_score <= 1.0
        assert len(memory.reason) >= 1
        
        # 관련성 점수 범위 검증
        with pytest.raises(Exception):
            MemoryRelevance(
                memory_id="test",
                relevance_score=1.5,  # 1.0 초과
                reason="테스트"
            )
        
        print(f"✅ MemoryRelevance 스키마 테스트 성공")


if __name__ == "__main__":
    test = TestLLMSchemaValidation()
    
    print("🚀 LLM 스키마 검증 테스트 시작\n")
    
    # 각 테스트 실행
    test.test_user_analysis_complete()
    test.test_user_analysis_minimal()
    test.test_persona_response_complete()
    test.test_conversation_analysis_request()
    test.test_response_generation_request()
    test.test_full_conversation_response()
    test.test_schema_validation_errors()
    test.test_json_schema_generation()
    test.test_enum_values()
    test.test_memory_relevance()
    
    print("\n🎉 모든 LLM 스키마 테스트 완료!")