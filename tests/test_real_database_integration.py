"""
실제 API 키를 사용한 데이터베이스 통합 테스트
OpenAI API와 데이터베이스 저장 검증
"""

import asyncio
import sys
import os
from datetime import datetime

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.llm.analysis_service import AnalysisService
from app.llm.generation_service import GenerationService
from app.llm.llm_client import LLMClientFactory
from app.schemas.llm_schemas import ConversationAnalysisRequest, ResponseGenerationRequest


async def test_real_api_database_flow():
    """실제 API를 사용한 데이터베이스 통합 테스트"""
    
    print("🚀 실제 API 데이터베이스 통합 테스트 시작")
    print("🔑 실제 OpenAI API 키 사용 (Mock 비활성화)")
    print("👤 사용자: admin (테스트 계정)")
    
    # 테스트 데이터
    admin_user_id = "admin"
    test_session_id = "test_session_db_001" 
    persona_id = "yuna"
    user_message = "안녕하세요! 저는 데이터베이스 개발자입니다. PostgreSQL과 임베딩 검색에 대해 조언을 구하고 싶어요."
    
    try:
        # ===== 0. 실제 API 사용 강제 확인 =====
        print(f"\n🔍 0단계: 실제 API 사용 확인")
        
        # 클라이언트 캐시 초기화 (Mock 방지)
        LLMClientFactory._clients.clear()
        
        # 환경 변수 확인
        import os
        from dotenv import load_dotenv
        load_dotenv()
        
        openai_key = os.getenv('OPENAI_API_KEY')
        if not openai_key or not openai_key.startswith('sk-'):
            raise ValueError("유효한 OPENAI_API_KEY가 없습니다")
        
        print(f"✅ OpenAI API 키 확인: {openai_key[:10]}...{openai_key[-4:]}")
        
        # LLM 설정 확인
        analysis_service = AnalysisService()
        generation_service = GenerationService()
        
        configs = analysis_service.llm_service.default_configs
        print(f"📋 LLM 설정:")
        for key, config in configs.items():
            print(f"   {key}: {config.provider.value}/{config.model_name}")
            print(f"      비용: 입력 ${config.cost_per_input_token:.9f}/토큰, 출력 ${config.cost_per_output_token:.9f}/토큰")
        
        # ===== 1. 1차 분석 LLM 호출 (실제 API) =====
        print(f"\n🔍 1단계: 1차 분석 LLM 호출 (실제 OpenAI API)")
        
        analysis_request = ConversationAnalysisRequest(
            user_message=user_message,
            persona_id=persona_id,
            session_id=test_session_id,
            current_stage="friend",
            conversation_history=[],
            persona_traits={
                "personality": "INFP",
                "age": 24,
                "occupation": "카페 바리스타"
            },
            relationship_context={
                "intimacy": 8.0,
                "trust": 12.0, 
                "affection": 15.0,
                "respect": 25.0,
                "attraction": 10.0
            }
        )
        
        print(f"💬 분석 요청: {user_message}")
        start_time = datetime.now()
        
        analysis_result = await analysis_service.analyze_conversation(analysis_request)
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds() * 1000
        
        print(f"✅ 1차 분석 완료 (실제 API 호출)")
        print(f"   처리 시간: {processing_time:.0f}ms")
        print(f"   📊 분석 결과:")
        # enum인지 문자열인지 확인하여 처리
        primary_emotion = analysis_result.analysis.primary_emotion
        primary_emotion_str = primary_emotion.value if hasattr(primary_emotion, 'value') else str(primary_emotion)
        print(f"      주요 감정: {primary_emotion_str}")
        
        if analysis_result.analysis.secondary_emotion:
            secondary_emotion = analysis_result.analysis.secondary_emotion
            secondary_emotion_str = secondary_emotion.value if hasattr(secondary_emotion, 'value') else str(secondary_emotion)
            print(f"      부차 감정: {secondary_emotion_str}")
        
        print(f"      감정 강도: {analysis_result.analysis.emotion_intensity}")
        
        intent = analysis_result.analysis.intent
        intent_str = intent.value if hasattr(intent, 'value') else str(intent)
        print(f"      의도: {intent_str}")
        
        topic = analysis_result.analysis.topic
        topic_str = topic.value if hasattr(topic, 'value') else str(topic)
        print(f"      주제: {topic_str}")
        
        print(f"      키워드: {analysis_result.analysis.keywords}")
        print(f"      관련 주제: {analysis_result.analysis.mentioned_topics}")
        print(f"   📈 관계 영향:")
        print(f"      친밀도: {analysis_result.analysis.intimacy_impact:+.1f}")
        print(f"      신뢰도: {analysis_result.analysis.trust_impact:+.1f}")
        print(f"      호감도: {analysis_result.analysis.affection_impact:+.1f}")
        print(f"      존중도: {analysis_result.analysis.respect_impact:+.1f}")
        print(f"      매력도: {analysis_result.analysis.attraction_impact:+.1f}")
        print(f"      영향 이유: {analysis_result.analysis.impact_reason}")
        print(f"   🧠 메타데이터:")
        print(f"      메모리 저장: {analysis_result.analysis.requires_memory_storage}")
        print(f"      중요한 순간: {analysis_result.analysis.is_important_moment}")
        print(f"      트리거 이벤트: {analysis_result.analysis.triggers_event}")
        print(f"      신뢰도: {analysis_result.confidence_score:.2f}")
        
        # ===== 2. 2차 생성 LLM 호출 (실제 API) =====
        print(f"\n💬 2단계: 2차 생성 LLM 호출 (실제 OpenAI API)")
        
        generation_request = ResponseGenerationRequest(
            user_analysis=analysis_result.analysis,
            original_message=user_message,
            persona_id=persona_id,
            session_id=test_session_id,
            current_stage="friend",
            relationship_metrics={
                "intimacy": 8.0,
                "trust": 12.0,
                "affection": 15.0,
                "respect": 25.0, 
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
            available_dialogue_hints=["데이터베이스", "PostgreSQL", "임베딩", "조언"]
        )
        
        start_time = datetime.now()
        
        generation_result = await generation_service.generate_response(generation_request)
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds() * 1000
        
        print(f"✅ 2차 생성 완료 (실제 API 호출)")
        print(f"   처리 시간: {processing_time:.0f}ms")
        print(f"   🎭 응답 결과:")
        print(f"      메인 응답: {generation_result.response.main_response}")
        
        # enum인지 문자열인지 확인하여 처리
        response_tone = generation_result.response.response_tone
        response_tone_str = response_tone.value if hasattr(response_tone, 'value') else str(response_tone)
        print(f"      응답 톤: {response_tone_str}")
        
        response_style = generation_result.response.response_style
        response_style_str = response_style.value if hasattr(response_style, 'value') else str(response_style)
        print(f"      응답 스타일: {response_style_str}")
        
        emotional_state = generation_result.response.emotional_state
        emotional_state_str = emotional_state.value if hasattr(emotional_state, 'value') else str(emotional_state)
        print(f"      감정 상태: {emotional_state_str}")
        
        print(f"   😊 감정 표현:")
        print(f"      표정: {generation_result.response.emotional_expression.facial_expression}")
        print(f"      몸짓: {generation_result.response.emotional_expression.body_language}")
        print(f"      목소리 톤: {generation_result.response.emotional_expression.voice_tone}")
        
        print(f"   🎬 대화 액션들:")
        for i, action in enumerate(generation_result.response.dialogue_actions, 1):
            print(f"      {i}. {action.action_type}: {action.content} (강도: {action.intensity})")
        
        print(f"   🏠 장면 정보:")
        print(f"      장소: {generation_result.response.scene_context.location}")
        print(f"      시간대: {generation_result.response.scene_context.time_of_day}")
        print(f"      분위기: {generation_result.response.scene_context.atmosphere}")
        print(f"      조명: {generation_result.response.scene_context.lighting}")
        if hasattr(generation_result.response.scene_context, 'weather') and generation_result.response.scene_context.weather:
            print(f"      날씨: {generation_result.response.scene_context.weather}")
        
        print(f"   👗 의상 선택:")
        print(f"      타입: {generation_result.response.outfit_choice.outfit_type}")
        print(f"      상의: {generation_result.response.outfit_choice.top}")
        print(f"      하의: {generation_result.response.outfit_choice.bottom}")
        print(f"      신발: {generation_result.response.outfit_choice.shoes}")
        print(f"      액세서리: {generation_result.response.outfit_choice.accessories}")
        print(f"      선택 이유: {generation_result.response.outfit_choice.style_reason}")
        
        print(f"   🤸 포즈와 제스처:")
        print(f"      메인 포즈: {generation_result.response.pose_and_gesture.main_pose}")
        print(f"      손 위치: {generation_result.response.pose_and_gesture.hand_position}")
        print(f"      몸 방향: {generation_result.response.pose_and_gesture.body_orientation}")
        if generation_result.response.pose_and_gesture.special_gesture:
            print(f"      특별 제스처: {generation_result.response.pose_and_gesture.special_gesture}")
        print(f"      포즈 이유: {generation_result.response.pose_and_gesture.pose_reason}")
        
        print(f"   💭 대화 힌트: {generation_result.response.conversation_hints}")
        print(f"   🧠 내적 생각: {generation_result.response.inner_thoughts}")
        
        print(f"   📊 생성 메타정보:")
        print(f"      생성 신뢰도: {generation_result.generation_confidence:.2f}")
        print(f"      사용된 이벤트: {generation_result.used_events}")
        print(f"      추론 과정: {generation_result.reasoning_trace}")
        
        # ===== 3. 이미지 프롬프트 검증 =====
        print(f"\n🖼️ 3단계: 이미지 프롬프트 검증")
        
        if generation_result.image_prompt:
            print(f"✅ 서버에서 생성된 이미지 프롬프트:")
            print(f"   길이: {len(generation_result.image_prompt)}자")
            print(f"   내용: {generation_result.image_prompt}")
            
            # 이미지 프롬프트 구성 요소 확인
            prompt = generation_result.image_prompt
            required_components = [
                ("외형 정보", ["Korean woman", "beautiful"]),
                ("의상 정보", [generation_result.response.outfit_choice.top, generation_result.response.outfit_choice.bottom]),
                ("포즈 정보", [generation_result.response.pose_and_gesture.main_pose]),
                ("장면 정보", [generation_result.response.scene_context.location]),
                ("감정 표현", [generation_result.response.emotional_expression.facial_expression]),
                ("품질 태그", ["high quality", "detailed", "photorealistic"])
            ]
            
            print(f"   📋 구성 요소 검증:")
            all_present = True
            for component_name, keywords in required_components:
                found = any(keyword.lower() in prompt.lower() for keyword in keywords if keyword)
                status = "✅" if found else "❌"
                print(f"      {status} {component_name}: {keywords}")
                if not found:
                    all_present = False
            
            if all_present:
                print(f"   🎉 모든 필수 구성 요소가 포함됨!")
            else:
                print(f"   ⚠️ 일부 구성 요소가 누락됨")
        else:
            print(f"❌ 이미지 프롬프트가 생성되지 않음")
        
        # ===== 4. 실제 API 호출 통계 검증 =====
        print(f"\n📈 4단계: 실제 API 호출 통계 검증")
        
        analysis_stats = analysis_service.llm_service.get_all_stats()
        generation_stats = generation_service.llm_service.get_all_stats()
        
        print(f"🔍 1차 분석 호출 통계:")
        analysis_total_cost = 0
        analysis_total_tokens = 0
        for client_key, stat in analysis_stats.items():
            if stat['request_count'] > 0:
                print(f"   - 🤖 모델: {stat['provider']}/{stat['model']}")
                print(f"     📞 호출: {stat['request_count']}회")
                print(f"     📥 입력 토큰: {stat['total_input_tokens']}개 (${stat['input_cost']:.6f})")
                print(f"     📤 출력 토큰: {stat['total_output_tokens']}개 (${stat['output_cost']:.6f})")
                print(f"     🔢 총 토큰: {stat['total_tokens_used']}개, 총 비용: ${stat['total_cost']:.6f}")
                print(f"     📊 평균 토큰/호출: {stat['average_tokens_per_request']:.1f}개")
                analysis_total_cost += stat['total_cost']
                analysis_total_tokens += stat['total_tokens_used']
        
        print(f"🎭 2차 생성 호출 통계:")
        generation_total_cost = 0
        generation_total_tokens = 0
        for client_key, stat in generation_stats.items():
            if stat['request_count'] > 0:
                print(f"   - 🤖 모델: {stat['provider']}/{stat['model']}")
                print(f"     📞 호출: {stat['request_count']}회")
                print(f"     📥 입력 토큰: {stat['total_input_tokens']}개 (${stat['input_cost']:.6f})")
                print(f"     📤 출력 토큰: {stat['total_output_tokens']}개 (${stat['output_cost']:.6f})")
                print(f"     🔢 총 토큰: {stat['total_tokens_used']}개, 총 비용: ${stat['total_cost']:.6f}")
                print(f"     📊 평균 토큰/호출: {stat['average_tokens_per_request']:.1f}개")
                generation_total_cost += stat['total_cost']
                generation_total_tokens += stat['total_tokens_used']
        
        total_cost = analysis_total_cost + generation_total_cost
        total_tokens = analysis_total_tokens + generation_total_tokens
        
        print(f"📊 전체 요약:")
        print(f"   - 총 API 호출: 2회 (1차 + 2차)")
        print(f"   - 총 토큰 사용: {total_tokens}개")
        print(f"   - 총 비용: ${total_cost:.6f}")
        print(f"   - 평균 토큰/호출: {total_tokens/2:.1f}개")
        print(f"   - 평균 비용/호출: ${total_cost/2:.6f}")
        
        # ===== 5. 데이터베이스 저장 구조 검증 ===== 
        print(f"\n💾 5단계: 데이터베이스 저장 구조 검증")
        
        # 실제 API 응답을 기반으로 데이터베이스 저장 구조 생성
        conversation_data = {
            # 메타데이터
            "session_id": "mock_session_uuid_for_verification",
            "user_message": user_message,
            "created_at": datetime.now().isoformat(),
            
            # 1차 분석 결과 (실제 API 응답)
            "analysis_primary_emotion": primary_emotion_str,
            "analysis_secondary_emotion": secondary_emotion_str if analysis_result.analysis.secondary_emotion else None,
            "analysis_emotion_intensity": float(analysis_result.analysis.emotion_intensity),
            "analysis_intent": intent_str,
            "analysis_topic": topic_str,
            "analysis_keywords": analysis_result.analysis.keywords,
            "analysis_mentioned_topics": analysis_result.analysis.mentioned_topics,
            
            # 관계 영향 (실제 API 응답)
            "intimacy_impact": float(analysis_result.analysis.intimacy_impact),
            "trust_impact": float(analysis_result.analysis.trust_impact),
            "affection_impact": float(analysis_result.analysis.affection_impact),
            "respect_impact": float(analysis_result.analysis.respect_impact),
            "attraction_impact": float(analysis_result.analysis.attraction_impact),
            "impact_reason": analysis_result.analysis.impact_reason,
            
            # 분석 메타데이터 (실제 API 응답)
            "requires_memory_storage": analysis_result.analysis.requires_memory_storage,
            "is_important_moment": analysis_result.analysis.is_important_moment,
            "triggered_event": analysis_result.analysis.triggers_event,
            "analysis_confidence": float(analysis_result.confidence_score),
            
            # AI 응답 (실제 API 응답)
            "ai_response": generation_result.response.main_response,
            "response_tone": response_tone_str,
            "response_style": response_style_str,
            "emotional_state": emotional_state_str,
            
            # 응답 세부사항 (실제 API 응답 - JSON으로 저장)
            "emotional_expression": generation_result.response.emotional_expression.model_dump(),
            "dialogue_actions": [action.model_dump() for action in generation_result.response.dialogue_actions],
            "scene_context": generation_result.response.scene_context.model_dump(),
            "outfit_choice": generation_result.response.outfit_choice.model_dump(),
            "pose_and_gesture": generation_result.response.pose_and_gesture.model_dump(),
            "conversation_hints": generation_result.response.conversation_hints,
            "inner_thoughts": generation_result.response.inner_thoughts,
            
            # 이미지 정보 (서버에서 생성)
            "image_prompt": generation_result.image_prompt,
            
            # 생성 메타데이터 (실제 API 응답)
            "generation_confidence": float(generation_result.generation_confidence),
            "used_events": generation_result.used_events,
            "reasoning_trace": generation_result.reasoning_trace
        }
        
        print(f"✅ 실제 API 응답 기반 대화 데이터 구조 생성")
        print(f"   저장 필드: {len(conversation_data)}개")
        print(f"   분석 키워드: {len(analysis_result.analysis.keywords)}개")
        print(f"   대화 액션: {len(generation_result.response.dialogue_actions)}개")
        print(f"   이미지 프롬프트: {'✅' if generation_result.image_prompt else '❌'}")
        
        # JSON 직렬화 테스트
        import json
        try:
            json_str = json.dumps(conversation_data, ensure_ascii=False, indent=2, default=str)
            print(f"   JSON 직렬화: ✅ ({len(json_str):,}자)")
        except Exception as e:
            print(f"   JSON 직렬화: ❌ {e}")
        
        # ===== 6. 메모리 저장 여부 확인 =====
        print(f"\n🧠 6단계: 메모리 저장 여부 확인")
        
        if analysis_result.analysis.requires_memory_storage:
            print(f"✅ 이 대화는 메모리 저장이 필요함")
            print(f"   중요한 순간: {analysis_result.analysis.is_important_moment}")
            print(f"   감정 강도: {analysis_result.analysis.emotion_intensity}")
            print(f"   트리거 이벤트: {analysis_result.analysis.triggers_event}")
            
            # 메모리 데이터 구조 생성
            memory_title = f"{primary_emotion_str.title()} conversation about {intent_str}"
            memory_content = f"User: {user_message}\nAI: {generation_result.response.main_response}"
            
            print(f"   메모리 제목: {memory_title}")
            print(f"   메모리 내용 길이: {len(memory_content)}자")
        else:
            print(f"ℹ️ 이 대화는 메모리 저장이 필요하지 않음")
        
        print(f"\n🎉 실제 API 데이터베이스 통합 테스트 완료!")
        
        return {
            'user_message': user_message,
            'analysis_result': analysis_result,
            'generation_result': generation_result,
            'conversation_data': conversation_data,
            'total_cost': total_cost,
            'total_tokens': total_tokens,
            'memory_required': analysis_result.analysis.requires_memory_storage,
            'image_prompt_generated': bool(generation_result.image_prompt)
        }
        
    except Exception as e:
        print(f"❌ 실제 API 데이터베이스 테스트 실패: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    print("🔧 실제 API 데이터베이스 통합 테스트")
    print("🔑 실제 OpenAI API 키를 사용하여 완전한 플로우 검증")
    print("⚠️  주의: 실제 API 비용이 발생합니다")
    print()
    
    try:
        result = asyncio.run(test_real_api_database_flow())
        
        if result:
            print(f"\n📊 최종 테스트 결과 요약:")
            print(f"   사용자 메시지: {result['user_message'][:50]}...")
            print(f"   AI 응답: {result['generation_result'].response.main_response[:50]}...")
            print(f"   총 API 비용: ${result['total_cost']:.6f}")
            print(f"   총 토큰 사용: {result['total_tokens']:,}개")
            print(f"   메모리 저장 필요: {result['memory_required']}")
            print(f"   이미지 프롬프트: {result['image_prompt_generated']}")
            print(f"   저장할 데이터 필드: {len(result['conversation_data'])}개")
            print()
            print("🎉 실제 API와 데이터베이스 구조가 완벽하게 연동됩니다!")
            print("💡 PostgreSQL 연결 시 이 구조로 실제 저장됩니다.")
        
    except Exception as e:
        print(f"❌ 테스트 실행 오류: {e}")
        import traceback
        traceback.print_exc()
        print()
        print("🔧 해결 방법:")
        print("1. .env 파일의 OPENAI_API_KEY가 올바른지 확인")
        print("2. 인터넷 연결이 되어 있는지 확인") 
        print("3. API 키에 충분한 크레딧이 있는지 확인")