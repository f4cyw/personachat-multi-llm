"""
실제 LLM API 테스트
"""

import asyncio
import sys
import os

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.llm.analysis_service import AnalysisService
from app.llm.generation_service import GenerationService
from app.llm.llm_client import LLMClientFactory
from app.schemas.llm_schemas import ConversationAnalysisRequest, ResponseGenerationRequest


async def test_real_llm():
    """실제 LLM API 호출 테스트"""
    
    print("🚀 실제 LLM API 호출 테스트 시작")
    
    # 클라이언트 캐시 초기화
    print("🔄 기존 클라이언트 캐시 초기화...")
    LLMClientFactory._clients.clear()
    
    # 분석 서비스 및 생성 서비스 초기화
    analysis_service = AnalysisService()
    generation_service = GenerationService()
    
    # 설정 확인
    print(f"📋 LLM 설정 확인:")
    configs = analysis_service.llm_service.default_configs
    for key, config in configs.items():
        print(f"  {key}: {config.provider.value}/{config.model_name}")
        print(f"    💰 비용: 입력 ${config.cost_per_input_token:.9f}/토큰, 출력 ${config.cost_per_output_token:.9f}/토큰")
    
    # 간단한 분석 요청
    request = ConversationAnalysisRequest(
        user_message="안녕하세요! 처음 뵙겠습니다.",
        persona_id="yuna",
        session_id="test_session",
        current_stage="stranger",
        conversation_history=[],
        persona_traits={
            "personality": "INFP",
            "age": 24,
            "occupation": "카페 바리스타"
        },
        relationship_context={
            "intimacy": 5.0,
            "trust": 10.0,
            "affection": 15.0,
            "respect": 20.0,
            "attraction": 10.0
        }
    )
    
    print(f"💬 분석 요청: {request.user_message}")
    print(f"🔍 실제 API 호출 시작...")
    
    try:
        # 1차 분석 실행
        analysis_result = await analysis_service.analyze_conversation(request)
        
        print(f"✅ 1차 분석 API 호출 성공!")
        print(f"📊 분석 결과:")
        print(f"  - 주요 감정: {analysis_result.analysis.primary_emotion}")
        print(f"  - 감정 강도: {analysis_result.analysis.emotion_intensity}")
        print(f"  - 의도: {analysis_result.analysis.intent}")
        print(f"  - 주제: {analysis_result.analysis.topic}")
        print(f"  - 키워드: {analysis_result.analysis.keywords}")
        print(f"  - 친밀도 영향: {analysis_result.analysis.intimacy_impact}")
        print(f"  - 신뢰도: {analysis_result.confidence_score}")
        print(f"  - 중요한 순간: {analysis_result.analysis.is_important_moment}")
        
        # 2차 생성 요청 생성
        print(f"\n💬 2차 생성 API 호출 시작...")
        
        generation_request = ResponseGenerationRequest(
            user_analysis=analysis_result.analysis,
            original_message=request.user_message,
            persona_id=request.persona_id,
            session_id=request.session_id,
            current_stage=request.current_stage,
            relationship_metrics=request.relationship_context,
            persona_profile={
                "name": "유나",
                "age": 24,
                "relationship_type": "romantic"
            },
            conversation_history=[],
            relevant_memories=[],
            similar_conversations=[],
            triggered_events=[],
            available_dialogue_hints=["첫 만남", "인사"]
        )
        
        # 2차 생성 실행
        generation_result = await generation_service.generate_response(generation_request)
        
        print(f"✅ 2차 생성 API 호출 성공!")
        print(f"🎭 완전한 생성 결과:")
        print(f"  📝 메인 응답: {generation_result.response.main_response}")
        print(f"  🎵 응답 톤: {generation_result.response.response_tone}")
        print(f"  📖 응답 스타일: {generation_result.response.response_style}")
        print(f"  😊 감정 상태: {generation_result.response.emotional_state}")
        
        print(f"\n  🎭 감정 표현:")
        print(f"    - 표정: {generation_result.response.emotional_expression.facial_expression}")
        print(f"    - 몸짓: {generation_result.response.emotional_expression.body_language}")
        print(f"    - 목소리 톤: {generation_result.response.emotional_expression.voice_tone}")
        
        print(f"\n  🎬 대화 액션들:")
        for i, action in enumerate(generation_result.response.dialogue_actions):
            print(f"    {i+1}. {action.action_type}: {action.content} (강도: {action.intensity})")
        
        print(f"\n  🏠 장면 정보:")
        print(f"    - 장소: {generation_result.response.scene_context.location}")
        print(f"    - 시간대: {generation_result.response.scene_context.time_of_day}")
        print(f"    - 분위기: {generation_result.response.scene_context.atmosphere}")
        print(f"    - 조명: {generation_result.response.scene_context.lighting}")
        if hasattr(generation_result.response.scene_context, 'weather') and generation_result.response.scene_context.weather:
            print(f"    - 날씨: {generation_result.response.scene_context.weather}")
        
        print(f"\n  👗 의상 선택:")
        print(f"    - 타입: {generation_result.response.outfit_choice.outfit_type}")
        print(f"    - 상의: {generation_result.response.outfit_choice.top}")
        print(f"    - 하의: {generation_result.response.outfit_choice.bottom}")
        print(f"    - 신발: {generation_result.response.outfit_choice.shoes}")
        print(f"    - 악세서리: {generation_result.response.outfit_choice.accessories}")
        print(f"    - 선택 이유: {generation_result.response.outfit_choice.style_reason}")
        
        print(f"\n  🤸 포즈와 제스처:")
        print(f"    - 메인 포즈: {generation_result.response.pose_and_gesture.main_pose}")
        print(f"    - 손 위치: {generation_result.response.pose_and_gesture.hand_position}")
        print(f"    - 몸 방향: {generation_result.response.pose_and_gesture.body_orientation}")
        if generation_result.response.pose_and_gesture.special_gesture:
            print(f"    - 특별 제스처: {generation_result.response.pose_and_gesture.special_gesture}")
        print(f"    - 포즈 이유: {generation_result.response.pose_and_gesture.pose_reason}")
        
        print(f"\n  💭 대화 힌트: {generation_result.response.conversation_hints}")
        print(f"  🧠 내적 생각: {generation_result.response.inner_thoughts}")
        
        print(f"\n  📊 생성 메타 정보:")
        print(f"    - 생성 신뢰도: {generation_result.generation_confidence}")
        print(f"    - 사용된 이벤트: {generation_result.used_events}")
        print(f"    - 추론 과정: {generation_result.reasoning_trace}")
        
        # 이미지 프롬프트 생성 테스트
        print(f"\n🖼️ 이미지 프롬프트 생성 테스트:")
        if generation_result.image_prompt:
            print(f"  ✅ 서버에서 생성된 이미지 프롬프트:")
            print(f"  {generation_result.image_prompt}")
        else:
            print(f"  ⚠️ 이미지 프롬프트가 생성되지 않음")
        
        # 통계 확인 - 1차와 2차 모두 확인
        print(f"\n📈 완전한 API 통계:")
        
        # 1차 분석 서비스 통계
        analysis_stats = analysis_service.llm_service.get_all_stats()
        print(f"  🔍 1차 분석 호출:")
        analysis_total_requests = 0
        analysis_total_tokens = 0
        analysis_total_cost = 0.0
        
        for client_key, stat in analysis_stats.items():
            if stat['request_count'] > 0:
                print(f"    - 🤖 모델: {stat['provider']}/{stat['model']}")
                print(f"      📞 호출: {stat['request_count']}회")
                print(f"      📥 입력 토큰: {stat['total_input_tokens']}개 (${stat['input_cost']:.6f})")
                print(f"      📤 출력 토큰: {stat['total_output_tokens']}개 (${stat['output_cost']:.6f})")
                print(f"      🔢 총 토큰: {stat['total_tokens_used']}개, 총 비용: ${stat['total_cost']:.6f}")
                print(f"      📊 평균 토큰/호출: {stat['average_tokens_per_request']:.1f}개")
                analysis_total_requests += stat['request_count']
                analysis_total_tokens += stat['total_tokens_used']
                analysis_total_cost += stat['total_cost']
        
        # 2차 생성 서비스 통계  
        generation_stats = generation_service.llm_service.get_all_stats()
        print(f"  🎭 2차 생성 호출:")
        generation_total_requests = 0
        generation_total_tokens = 0
        generation_total_cost = 0.0
        
        for client_key, stat in generation_stats.items():
            if stat['request_count'] > 0:
                print(f"    - 🤖 모델: {stat['provider']}/{stat['model']}")
                print(f"      📞 호출: {stat['request_count']}회")
                print(f"      📥 입력 토큰: {stat['total_input_tokens']}개 (${stat['input_cost']:.6f})")
                print(f"      📤 출력 토큰: {stat['total_output_tokens']}개 (${stat['output_cost']:.6f})")
                print(f"      🔢 총 토큰: {stat['total_tokens_used']}개, 총 비용: ${stat['total_cost']:.6f}")
                print(f"      📊 평균 토큰/호출: {stat['average_tokens_per_request']:.1f}개")
                generation_total_requests += stat['request_count']
                generation_total_tokens += stat['total_tokens_used']
                generation_total_cost += stat['total_cost']
        
        # 전체 통계 요약
        total_requests = analysis_total_requests + generation_total_requests
        total_tokens = analysis_total_tokens + generation_total_tokens
        total_cost = analysis_total_cost + generation_total_cost
        
        print(f"\n  📊 전체 요약:")
        print(f"    - 총 API 호출: {total_requests}회")
        print(f"    - 총 토큰 사용: {total_tokens}개")
        print(f"    - 총 비용: ${total_cost:.6f}")
        print(f"    - 평균 토큰/호출: {total_tokens/max(1, total_requests):.1f}개")
        
    except Exception as e:
        print(f"❌ API 호출 실패: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_real_llm())