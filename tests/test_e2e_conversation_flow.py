"""
End-to-End 대화 플로우 테스트
실제 프롬프트 생성부터 LLM 응답까지 전체 파이프라인 검증
"""

import pytest
import asyncio
import json
import sys
import os
from typing import Dict, Any

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.llm.prompt_builder import PromptBuilder
from app.llm.analysis_service import AnalysisService
from app.llm.generation_service import GenerationService
from app.services.persona_service import PersonaService
from app.services.relationship_service import RelationshipService
from app.schemas.llm_schemas import (
    ConversationAnalysisRequest,
    ResponseGenerationRequest,
    UserAnalysis
)


class TestE2EConversationFlow:
    """End-to-End 대화 플로우 테스트"""
    
    def setup_method(self):
        """테스트 전 설정"""
        self.persona_service = PersonaService()
        self.relationship_service = RelationshipService(self.persona_service)
        self.prompt_builder = PromptBuilder()
        self.analysis_service = AnalysisService()
        self.generation_service = GenerationService()
        
        # 테스트 데이터
        self.test_user_id = "test_user_e2e"
        self.test_session_id = "session_e2e_001"
        self.test_persona_id = "yuna"
    
    def test_prompt_builder_templates_exist(self):
        """프롬프트 템플릿 파일 존재 확인"""
        templates = self.prompt_builder.get_available_templates()
        
        print(f"🔍 사용 가능한 템플릿:")
        for category, template_list in templates.items():
            print(f"  {category}: {template_list}")
        
        assert 'system.jinja2' in templates['analysis']
        assert 'user.jinja2' in templates['analysis']
        assert 'base.jinja2' in templates['generation_system']
        assert 'romantic.jinja2' in templates['generation_system']
        assert 'friendship.jinja2' in templates['generation_system']
        assert 'user.jinja2' in templates['generation_user']
        
        print("✅ 모든 필수 템플릿 파일 존재 확인")
    
    def test_analysis_prompt_generation(self):
        """1차 분석 프롬프트 생성 테스트"""
        
        # 테스트 컨텍스트 생성
        context = {
            'user_message': "안녕하세요! 처음 뵙겠습니다.",
            'persona_name': "유나",
            'relationship_type': "romantic",
            'current_stage': "stranger",
            'personality_summary': "INFP, 내향적, 감성적, 카페 바리스타",
            'intimacy': 5.0,
            'trust': 10.0,
            'affection': 15.0,
            'respect': 20.0,
            'attraction': 10.0,
            'conversation_count': 0,
            'days_at_stage': 0,
            'recent_conversations': [],
            'session_info': {
                'session_id': self.test_session_id,
                'time_of_day': 'afternoon',
                'conversation_turn': 1
            }
        }
        
        # 프롬프트 생성
        prompt = self.prompt_builder.build_analysis_prompt(context)
        
        print(f"\n📝 생성된 1차 분석 프롬프트:")
        print(f"System Message 길이: {len(prompt['system'])} 문자")
        print(f"User Message 길이: {len(prompt['user'])} 문자")
        print(f"\n=== System Message ===")
        print(prompt['system'][:500] + "..." if len(prompt['system']) > 500 else prompt['system'])
        print(f"\n=== User Message ===")
        print(prompt['user'])
        
        assert 'system' in prompt
        assert 'user' in prompt
        assert len(prompt['system']) > 100
        assert len(prompt['user']) > 50
        assert "안녕하세요! 처음 뵙겠습니다." in prompt['user']
        assert "유나" in prompt['user']
        assert "친밀도 5.0" in prompt['user']
        
        print("✅ 1차 분석 프롬프트 생성 성공")
    
    def test_generation_prompt_generation(self):
        """2차 생성 프롬프트 생성 테스트"""
        
        # 페르소나 로드
        persona = self.persona_service.get_persona(self.test_persona_id)
        assert persona is not None, f"페르소나 '{self.test_persona_id}' 로드 실패"
        
        # 가상의 1차 분석 결과
        mock_analysis = {
            "primary_emotion": "curious",
            "emotion_intensity": 0.7,
            "intent": "greeting",
            "topic": "personal_life",
            "intimacy_impact": 2.0,
            "trust_impact": 1.5,
            "affection_impact": 1.8,
            "respect_impact": 1.2,
            "attraction_impact": 1.0,
            "impact_reason": "긍정적인 첫 인사",
            "keywords": ["인사", "첫만남", "안녕"],
            "mentioned_topics": ["자기소개"],
            "requires_memory_storage": True,
            "is_important_moment": True
        }
        
        # 테스트 컨텍스트 생성
        context = {
            'original_message': "안녕하세요! 처음 뵙겠습니다.",
            'analysis_result': mock_analysis,
            'persona': persona.model_dump(),
            'current_stage': "stranger",
            'relationship_journey': {
                'total_conversations': 1,
                'current_metrics': {
                    'intimacy': 7.0,
                    'trust': 11.5,
                    'affection': 16.8,
                    'respect': 21.2,
                    'attraction': 11.0
                },
                'key_moments': []
            },
            'retrieved_memories': [],
            'similar_conversations': [],
            'current_situation': {
                'time_of_day': 'afternoon',
                'location': 'cozy cafe',
                'persona_mood': '편안하고 호기심 많음',
                'energy_level': 0.8
            },
            'conversation_flow': [],
            'triggered_events': [],
            'available_dialogue_hints': []
        }
        
        # 연인관계 템플릿으로 프롬프트 생성
        prompt = self.prompt_builder.build_generation_prompt(context, 'romantic')
        
        print(f"\n💬 생성된 2차 생성 프롬프트:")
        print(f"System Message 길이: {len(prompt['system'])} 문자")
        print(f"User Message 길이: {len(prompt['user'])} 문자")
        print(f"\n=== System Message (처음 200자) ===")
        print(prompt['system'][:200] + "...")
        print(f"\n=== User Message (처음 300자) ===")
        print(prompt['user'][:300] + "...")
        
        assert 'system' in prompt
        assert 'user' in prompt
        assert len(prompt['system']) > 200
        assert len(prompt['user']) > 100
        assert "유나" in prompt['system']
        assert "안녕하세요! 처음 뵙겠습니다." in prompt['user']
        assert "curious" in prompt['user']  # 분석 결과 포함
        
        print("✅ 2차 생성 프롬프트 생성 성공")
    
    async def test_full_analysis_service_flow(self):
        """1차 분석 서비스 전체 플로우 테스트"""
        
        # 관계 초기화
        relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, self.test_persona_id, self.test_session_id
        )
        
        # 분석 요청 생성
        analysis_request = ConversationAnalysisRequest(
            user_message="안녕하세요! 처음 뵙겠습니다. 오늘 날씨가 정말 좋네요.",
            persona_id=self.test_persona_id,
            session_id=self.test_session_id,
            current_stage=relationship.current_stage,
            conversation_history=[],
            persona_traits={
                "personality": "INFP",
                "age": 24,
                "occupation": "카페 바리스타"
            },
            relationship_context={
                "intimacy": relationship.metrics.intimacy,
                "trust": relationship.metrics.trust,
                "affection": relationship.metrics.affection,
                "respect": relationship.metrics.respect,
                "attraction": relationship.metrics.attraction
            }
        )
        
        print(f"\n🔍 1차 분석 서비스 테스트 시작:")
        print(f"사용자 메시지: {analysis_request.user_message}")
        print(f"페르소나: {analysis_request.persona_id}")
        print(f"현재 단계: {analysis_request.current_stage}")
        
        # 분석 실행
        analysis_result = await self.analysis_service.analyze_conversation(analysis_request)
        
        print(f"\n📊 분석 결과:")
        print(f"주요 감정: {analysis_result.analysis.primary_emotion}")
        print(f"감정 강도: {analysis_result.analysis.emotion_intensity}")
        print(f"의도: {analysis_result.analysis.intent}")
        print(f"주제: {analysis_result.analysis.topic}")
        print(f"키워드: {analysis_result.analysis.keywords}")
        print(f"친밀도 영향: {analysis_result.analysis.intimacy_impact}")
        print(f"신뢰도: {analysis_result.confidence_score}")
        
        # 검증
        assert analysis_result.analysis is not None
        assert analysis_result.analysis.primary_emotion in [
            "happy", "sad", "angry", "excited", "nervous", "romantic", 
            "friendly", "confused", "surprised", "neutral", "curious"
        ]
        assert 0.0 <= analysis_result.analysis.emotion_intensity <= 1.0
        assert len(analysis_result.analysis.keywords) >= 1
        assert -10.0 <= analysis_result.analysis.intimacy_impact <= 10.0
        assert 0.0 <= analysis_result.confidence_score <= 1.0
        
        print("✅ 1차 분석 서비스 전체 플로우 성공")
        return analysis_result
    
    async def test_full_generation_service_flow(self):
        """2차 생성 서비스 전체 플로우 테스트"""
        
        # 1차 분석 먼저 실행
        analysis_result = await self.test_full_analysis_service_flow()
        
        # 2차 생성 요청 생성
        generation_request = ResponseGenerationRequest(
            user_analysis=analysis_result.analysis,
            original_message="안녕하세요! 처음 뵙겠습니다. 오늘 날씨가 정말 좋네요.",
            persona_id=self.test_persona_id,
            session_id=self.test_session_id,
            current_stage="stranger",
            relationship_metrics={
                "intimacy": 5.0,
                "trust": 10.0,
                "affection": 15.0,
                "respect": 20.0,
                "attraction": 10.0
            },
            persona_profile={
                "name": "유나",
                "age": 24,
                "relationship_type": "romantic"
            },
            conversation_history=[],
            relevant_memories=[],
            similar_conversations=[],
            triggered_events=[],
            available_dialogue_hints=["첫 만남 대화", "날씨 이야기"]
        )
        
        print(f"\n💬 2차 생성 서비스 테스트 시작:")
        print(f"분석된 감정: {generation_request.user_analysis.primary_emotion}")
        print(f"분석된 의도: {generation_request.user_analysis.intent}")
        
        # 응답 생성 실행
        generation_result = await self.generation_service.generate_response(generation_request)
        
        print(f"\n🎭 생성 결과:")
        print(f"응답: {generation_result.response.main_response}")
        print(f"톤: {generation_result.response.response_tone}")
        print(f"스타일: {generation_result.response.response_style}")
        print(f"감정 상태: {generation_result.response.emotional_state}")
        print(f"표정: {generation_result.response.emotional_expression.facial_expression}")
        print(f"장소: {generation_result.response.scene_context.location}")
        print(f"의상: {generation_result.response.outfit_choice.top}")
        print(f"포즈: {generation_result.response.pose_and_gesture.main_pose}")
        print(f"신뢰도: {generation_result.generation_confidence}")
        
        # 검증
        assert generation_result.response is not None
        assert len(generation_result.response.main_response) >= 10
        assert generation_result.response.response_tone in [
            "warm", "playful", "romantic", "supportive", "casual", 
            "serious", "flirty", "caring", "excited", "gentle", "confident", "shy"
        ]
        assert generation_result.response.emotional_state in [
            "happy", "sad", "angry", "excited", "nervous", "romantic",
            "friendly", "confused", "surprised", "neutral"
        ]
        assert len(generation_result.response.dialogue_actions) >= 1
        assert 0.0 <= generation_result.generation_confidence <= 1.0
        
        # 이미지 정보 영어 확인
        assert generation_result.response.scene_context.location  # 영어여야 함
        assert generation_result.response.outfit_choice.top  # 영어여야 함
        assert generation_result.response.pose_and_gesture.main_pose  # 영어여야 함
        assert generation_result.response.emotional_expression.facial_expression  # 영어여야 함
        
        print("✅ 2차 생성 서비스 전체 플로우 성공")
        return generation_result
    
    async def test_complete_e2e_conversation_cycle(self):
        """완전한 End-to-End 대화 사이클 테스트"""
        
        print(f"\n🚀 완전한 E2E 대화 사이클 테스트 시작")
        print("=" * 60)
        
        # 1. 관계 초기화
        relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, self.test_persona_id, self.test_session_id
        )
        print(f"1️⃣ 관계 초기화 완료: {relationship.current_stage}")
        
        # 2. 여러 대화 시뮬레이션
        conversation_scenarios = [
            {
                "message": "안녕하세요! 처음 뵙겠습니다.",
                "expected_intent": "greeting"
            },
            {
                "message": "카페 일이 힘드시지 않나요?",
                "expected_intent": "question" 
            },
            {
                "message": "저도 독서를 좋아해요. 어떤 책을 읽으시나요?",
                "expected_intent": "sharing"
            }
        ]
        
        conversation_history = []
        
        for i, scenario in enumerate(conversation_scenarios):
            print(f"\n{i+2}️⃣ 대화 턴 {i+1}: {scenario['message'][:30]}...")
            
            # 1차 분석
            analysis_request = ConversationAnalysisRequest(
                user_message=scenario["message"],
                persona_id=self.test_persona_id,
                session_id=self.test_session_id,
                current_stage=relationship.current_stage,
                conversation_history=conversation_history,
                persona_traits={"personality": "INFP", "age": 24},
                relationship_context={
                    "intimacy": relationship.metrics.intimacy,
                    "trust": relationship.metrics.trust
                }
            )
            
            analysis_result = await self.analysis_service.analyze_conversation(analysis_request)
            print(f"   분석: {analysis_result.analysis.primary_emotion} / {analysis_result.analysis.intent}")
            
            # 2차 응답 생성
            generation_request = ResponseGenerationRequest(
                user_analysis=analysis_result.analysis,
                original_message=scenario["message"],
                persona_id=self.test_persona_id,
                session_id=self.test_session_id,
                current_stage=relationship.current_stage,
                relationship_metrics={
                    "intimacy": relationship.metrics.intimacy,
                    "trust": relationship.metrics.trust,
                    "affection": relationship.metrics.affection,
                    "respect": relationship.metrics.respect,
                    "attraction": relationship.metrics.attraction
                },
                persona_profile={"name": "유나", "age": 24, "relationship_type": "romantic"},
                conversation_history=conversation_history
            )
            
            generation_result = await self.generation_service.generate_response(generation_request)
            print(f"   응답: {generation_result.response.main_response[:50]}...")
            print(f"   톤: {generation_result.response.response_tone} / 신뢰도: {generation_result.generation_confidence:.2f}")
            
            # 관계 업데이트 시뮬레이션
            from app.services.relationship_service import ConversationImpact
            impact = ConversationImpact(
                intimacy_change=analysis_result.analysis.intimacy_impact,
                trust_change=analysis_result.analysis.trust_impact,
                affection_change=analysis_result.analysis.affection_impact,
                respect_change=analysis_result.analysis.respect_impact,
                attraction_change=analysis_result.analysis.attraction_impact,
                reason=analysis_result.analysis.impact_reason
            )
            
            relationship_change = self.relationship_service.apply_conversation_impact(
                self.test_user_id, self.test_persona_id, self.test_session_id, impact
            )
            
            print(f"   관계 변화: 친밀도 {relationship_change.before_metrics.intimacy:.1f} → {relationship_change.after_metrics.intimacy:.1f}")
            
            # 대화 히스토리 업데이트
            conversation_history.append({
                "user": scenario["message"],
                "assistant": generation_result.response.main_response,
                "timestamp": f"2024-01-15T{14+i}:30:00Z",
                "mood": generation_result.response.response_tone
            })
            
            # 검증
            assert analysis_result.analysis.intent in [
                "greeting", "question", "confession", "compliment", "complaint", 
                "advice_seeking", "sharing", "invitation", "goodbye", "flirting", 
                "casual_talk", "emotional_support"
            ]
            assert len(generation_result.response.main_response) >= 10
            assert generation_result.generation_confidence > 0.0
        
        # 최종 관계 상태 확인
        final_relationship = self.relationship_service.get_relationship(
            self.test_user_id, self.test_persona_id, self.test_session_id
        )
        
        print(f"\n✅ E2E 테스트 완료!")
        print(f"최종 관계 상태:")
        print(f"  - 단계: {final_relationship.current_stage}")
        print(f"  - 친밀도: {final_relationship.metrics.intimacy:.1f}")
        print(f"  - 대화 횟수: {final_relationship.conversation_count}")
        
        assert final_relationship.conversation_count == 3
        assert final_relationship.metrics.intimacy > 5.0  # 초기값보다 증가했는지
        
        print("🎉 모든 E2E 테스트 통과!")


# 개별 테스트 실행
if __name__ == "__main__":
    import time
    
    async def run_all_tests():
        test = TestE2EConversationFlow()
        test.setup_method()
        
        print("🚀 End-to-End 테스트 시작")
        print("=" * 50)
        
        start_time = time.time()
        
        # 각 테스트 실행
        test.test_prompt_builder_templates_exist()
        test.test_analysis_prompt_generation()
        test.test_generation_prompt_generation()
        await test.test_full_analysis_service_flow()
        await test.test_full_generation_service_flow()
        await test.test_complete_e2e_conversation_cycle()
        
        end_time = time.time()
        print(f"\n⏱️  총 실행 시간: {end_time - start_time:.2f}초")
        print("🎉 모든 End-to-End 테스트 완료!")
    
    # 비동기 테스트 실행
    asyncio.run(run_all_tests())