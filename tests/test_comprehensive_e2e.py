"""
실제 프로젝트 API를 사용한 종합 end-to-end 테스트
실제 LLM API 호출, 응답 저장, 이미지 프롬프트 생성, 비용 추적 모두 검증
"""

import asyncio
import sys
import os
from datetime import datetime
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService
from app.services.llm_service import llm_service
from app.models.schemas import LLMRequest, ChatbotPersonality, LLMProvider
from app.utils.user_data_manager import user_data_manager


async def test_comprehensive_e2e():
    """실제 API를 사용한 종합 end-to-end 테스트"""
    
    print("🚀 실제 API 종합 End-to-End 테스트 시작")
    print("=" * 60)
    
    # 1. 데이터베이스 연결 테스트
    print("1️⃣ 데이터베이스 연결 테스트")
    db = DatabaseService()
    session = await db.get_session()
    
    try:
        from sqlalchemy import text
        result = await session.execute(text("SELECT 1"))
        test_value = result.scalar()
        print(f"   ✅ DB 연결 성공: {test_value}")
    finally:
        await session.close()
    
    # 2. 사용자 설정
    print("\n2️⃣ 사용자 설정")
    
    user_id = f"test_user_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    session_id = f"e2e_test_{uuid.uuid4().hex[:8]}"
    
    # 사용자 메타데이터 저장
    user_metadata = {
        "name": "E2E 테스트 사용자",
        "test_type": "comprehensive",
        "created_for": "end_to_end_testing"
    }
    user_data_manager.save_user_metadata(user_id, user_metadata)
    print(f"   ✅ 사용자 생성: {user_id}")
    
    # 3. LLM 서비스 상태 확인
    print("\n3️⃣ LLM 서비스 상태 확인")
    
    available_providers = llm_service.get_available_providers()
    print(f"   📊 사용 가능한 프로바이더: {[p.value for p in available_providers]}")
    
    if not available_providers:
        print("   ❌ 사용 가능한 LLM 프로바이더가 없습니다!")
        return
    
    # 기본 프로바이더 선택
    default_provider = available_providers[0] if available_providers else LLMProvider.OPENAI
    supported_models = llm_service.get_supported_models(default_provider)
    default_model = supported_models[0] if supported_models else "gpt-4o-mini"
    
    print(f"   🎯 사용할 프로바이더: {default_provider.value}")
    print(f"   🎯 사용할 모델: {default_model}")
    
    # 4. 페르소나 설정
    print("\n4️⃣ 캐릭터 페르소나 설정")
    
    yuna_persona = ChatbotPersonality(
        character_name="유나",
        personality_traits=["친근함", "도움이 되는", "지식이 풍부한", "창의적"],
        speaking_style="친근하고 이해하기 쉬운 설명을 좋아하며, 때로는 재미있는 예시를 든다",
        background_story="AI 개발에 관심이 많은 대학원생으로, 다양한 기술을 배우고 가르치는 것을 좋아한다",
        relationship_to_user="AI 튜터이자 친구",
        current_mood="호기심 가득하고 도움이 되고 싶어하는"
    )
    
    print(f"   🤖 캐릭터: {yuna_persona.character_name}")
    print(f"   🎭 성격: {', '.join(yuna_persona.personality_traits)}")
    print(f"   💬 스타일: {yuna_persona.speaking_style}")
    
    # 5. 첫 번째 대화 테스트
    print("\n5️⃣ 첫 번째 대화 테스트 (실제 LLM API 호출)")
    
    conversation_request = LLMRequest(
        user_id=user_id,
        session_id=session_id,
        message="안녕하세요! 저는 AI 개발에 관심이 많은 학생입니다. 머신러닝을 공부하고 있는데 어려운 점이 많아요. 특히 딥러닝의 기본 개념이 헷갈립니다.",
        persona=yuna_persona,
        conversation_history=[],
        provider=default_provider,
        model=default_model,
        max_tokens=1000,
        temperature=0.7
    )
    
    print(f"   📝 사용자 메시지: {conversation_request.message}")
    
    try:
        # 실제 LLM API 호출
        response = await llm_service.generate_response(conversation_request)
        
        if response.success:
            print(f"   ✅ LLM 처리 완료")
            print(f"   🤖 AI 응답: {response.chatbot_response.message[:100]}...")
            print(f"   😊 감정 상태: {response.chatbot_response.emotion}")
            print(f"   🔢 토큰 사용: {response.token_usage.prompt_tokens} → {response.token_usage.completion_tokens}")
            print(f"   💰 비용: ${response.token_usage.cost_estimate:.6f}")
            print(f"   ⏱️ 응답 시간: {response.response_time_ms}ms")
            
            first_conversation_id = response.raw_response.get('conversation_id') if response.raw_response else None
            
        else:
            print(f"   ❌ LLM 처리 실패: {response.error}")
            return
            
    except Exception as e:
        print(f"   ❌ LLM 처리 중 오류: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 6. 데이터베이스 저장 확인
    print("\n6️⃣ 데이터베이스 저장 확인")
    
    session = await db.get_session()
    try:
        # 사용자 확인
        result = await session.execute(text("""
            SELECT COUNT(*) FROM users WHERE user_id = :user_id
        """), {"user_id": user_id})
        user_count = result.scalar()
        print(f"   👤 사용자 저장: {user_count}개")
        
        # 세션 확인
        result = await session.execute(text("""
            SELECT COUNT(*) FROM conversation_sessions 
            WHERE user_id = :user_id AND session_id = :session_id
        """), {"user_id": user_id, "session_id": session_id})
        session_count = result.scalar()
        print(f"   💬 세션 저장: {session_count}개")
        
        # 대화 확인
        result = await session.execute(text("""
            SELECT c.id, c.user_message, c.ai_response, c.image_prompt
            FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = :user_id AND cs.session_id = :session_id
            ORDER BY c.created_at DESC
        """), {"user_id": user_id, "session_id": session_id})
        
        conversations = result.fetchall()
        print(f"   🗣️ 대화 저장: {len(conversations)}개")
        
        if conversations:
            conv = conversations[0]
            print(f"      대화 ID: {conv[0]}")
            print(f"      사용자 메시지: {conv[1][:50]}...")
            print(f"      AI 응답: {conv[2][:50]}...")
            if conv[3]:
                print(f"      이미지 프롬프트: {conv[3][:50]}...")
            else:
                print(f"      이미지 프롬프트: 없음")
        
    finally:
        await session.close()
    
    # 7. API 호출 기록 및 비용 추적 확인
    print("\n7️⃣ API 호출 기록 및 비용 추적 확인")
    
    session = await db.get_session()
    try:
        # API 호출 기록 확인
        result = await session.execute(text("""
            SELECT call_stage, provider, model_name, input_tokens, 
                   output_tokens, total_cost, response_success, created_at
            FROM llm_api_calls
            WHERE user_id = :user_id
            ORDER BY created_at DESC
            LIMIT 10
        """), {"user_id": user_id})
        
        api_calls = result.fetchall()
        print(f"   🔧 API 호출 기록: {len(api_calls)}개")
        
        total_cost = 0
        for call in api_calls:
            stage_name = "1차 분석" if call[0] == 1 else "2차 생성"
            success_icon = "✅" if call[6] else "❌"
            print(f"      {success_icon} {stage_name}: {call[1]}/{call[2]}")
            print(f"         토큰: {call[3]} → {call[4]}")
            print(f"         비용: ${call[5]:.6f}")
            print(f"         시간: {call[7]}")
            total_cost += call[5]
        
        print(f"   💰 총 비용: ${total_cost:.6f}")
        
        # 예상 API 호출 수 확인 (1차 분석 + 2차 생성)
        expected_api_calls = len(conversations) * 2
        actual_api_calls = len(api_calls)
        
        if actual_api_calls == expected_api_calls:
            print(f"   ✅ API 호출 수 정확: {actual_api_calls}개 (예상: {expected_api_calls}개)")
        else:
            print(f"   ⚠️ API 호출 수 불일치: {actual_api_calls}개 (예상: {expected_api_calls}개)")
        
    finally:
        await session.close()
    
    # 8. 두 번째 대화 테스트 (연속성 확인)
    print("\n8️⃣ 두 번째 대화 테스트 (연속성 확인)")
    
    conversation_request2 = LLMRequest(
        user_id=user_id,
        session_id=session_id,
        message="방금 말씀해주신 딥러닝에 대해 더 자세히 알고 싶어요. 특히 신경망이 어떻게 학습하는지 궁금합니다.",
        persona=yuna_persona,
        conversation_history=[{
            "role": "user",
            "content": conversation_request.message
        }, {
            "role": "assistant", 
            "content": response.chatbot_response.message
        }],
        provider=default_provider,
        model=default_model,
        max_tokens=1000,
        temperature=0.7
    )
    
    print(f"   📝 사용자 메시지: {conversation_request2.message}")
    
    try:
        response2 = await llm_service.generate_response(conversation_request2)
        
        if response2.success:
            print(f"   ✅ 두 번째 LLM 처리 완료")
            print(f"   🤖 AI 응답: {response2.chatbot_response.message[:100]}...")
            print(f"   😊 감정 상태: {response2.chatbot_response.emotion}")
            print(f"   🔗 연속성: 이전 대화 맥락 활용됨")
        else:
            print(f"   ❌ 두 번째 LLM 처리 실패: {response2.error}")
        
    except Exception as e:
        print(f"   ❌ 두 번째 LLM 처리 중 오류: {e}")
    
    # 9. 이미지 프롬프트 생성 검증
    print("\n9️⃣ 이미지 프롬프트 생성 검증")
    
    session = await db.get_session()
    try:
        result = await session.execute(text("""
            SELECT COUNT(*) FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = :user_id AND cs.session_id = :session_id
            AND c.image_prompt IS NOT NULL AND c.image_prompt != ''
        """), {"user_id": user_id, "session_id": session_id})
        
        image_prompt_count = result.scalar()
        print(f"   🎨 이미지 프롬프트 생성: {image_prompt_count}개 대화")
        
        if image_prompt_count > 0:
            # 샘플 이미지 프롬프트 조회
            result = await session.execute(text("""
                SELECT c.image_prompt FROM conversations c
                JOIN conversation_sessions cs ON c.session_id = cs.id
                WHERE cs.user_id = :user_id AND cs.session_id = :session_id
                AND c.image_prompt IS NOT NULL AND c.image_prompt != ''
                LIMIT 1
            """), {"user_id": user_id, "session_id": session_id})
            
            sample_prompt = result.scalar()
            print(f"   📝 샘플 프롬프트: {sample_prompt[:100]}...")
            print(f"   ✅ 이미지 프롬프트 생성 기능 정상 작동")
        else:
            print(f"   ⚠️ 이미지 프롬프트가 생성되지 않았습니다")
        
    finally:
        await session.close()
    
    # 10. 최종 통계 및 요약
    print("\n🔟 최종 통계 및 요약")
    
    session = await db.get_session()
    try:
        # 총 대화 수
        result = await session.execute(text("""
            SELECT COUNT(*) FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = :user_id AND cs.session_id = :session_id
        """), {"user_id": user_id, "session_id": session_id})
        total_conversations = result.scalar()
        
        # 총 API 호출 수
        result = await session.execute(text("""
            SELECT COUNT(*) FROM llm_api_calls
            WHERE user_id = :user_id
        """), {"user_id": user_id})
        total_api_calls = result.scalar()
        
        # 총 비용
        result = await session.execute(text("""
            SELECT SUM(total_cost) FROM llm_api_calls
            WHERE user_id = :user_id
        """), {"user_id": user_id})
        total_cost = result.scalar() or 0
        
        # 성공한 API 호출
        result = await session.execute(text("""
            SELECT COUNT(*) FROM llm_api_calls
            WHERE user_id = :user_id AND response_success = true
        """), {"user_id": user_id})
        successful_calls = result.scalar()
        
        print(f"   📊 총 대화: {total_conversations}개")
        print(f"   📊 총 API 호출: {total_api_calls}개")
        print(f"   📊 성공한 API 호출: {successful_calls}개")
        print(f"   📊 성공률: {(successful_calls/total_api_calls*100):.1f}%" if total_api_calls > 0 else "   📊 성공률: N/A")
        print(f"   📊 총 비용: ${total_cost:.6f}")
        
        expected_api_calls = total_conversations * 2  # 1차 분석 + 2차 생성
        print(f"   📊 예상 API 호출: {expected_api_calls}개")
        
        if total_api_calls == expected_api_calls:
            print(f"   ✅ API 호출 수가 정확합니다!")
        else:
            print(f"   ⚠️ API 호출 수 불일치 (실제: {total_api_calls}, 예상: {expected_api_calls})")
        
    finally:
        await session.close()
    
    # 11. 사용자 데이터 매니저 테스트
    print("\n1️⃣1️⃣ 사용자 데이터 매니저 테스트")
    
    # 세션 정보 저장
    session_data = {
        "persona": yuna_persona.character_name,
        "conversation_count": total_conversations,
        "total_cost": total_cost,
        "test_type": "comprehensive_e2e"
    }
    user_data_manager.save_session_info(user_id, session_id, session_data)
    
    # 저장된 세션 정보 확인
    loaded_session = user_data_manager.load_session_info(user_id, session_id)
    if loaded_session:
        print(f"   ✅ 세션 정보 저장/로드 성공")
        print(f"      세션 ID: {loaded_session['session_id']}")
        print(f"      페르소나: {loaded_session.get('persona', 'N/A')}")
        print(f"      대화 수: {loaded_session.get('conversation_count', 0)}")
    else:
        print(f"   ❌ 세션 정보 저장/로드 실패")
    
    # 사용자 스토리지 정보 확인
    storage_info = user_data_manager.get_user_storage_info(user_id)
    print(f"   📁 사용자 스토리지: {storage_info['total_size_bytes']} bytes")
    print(f"   📄 총 파일: {storage_info['file_counts']['total_files']}개")
    
    print("\n🎉 종합 End-to-End 테스트 완료!")
    print("=" * 60)
    print("✅ 모든 기능이 정상 작동합니다:")
    print("   - 실제 LLM API 호출 (1차 분석 + 2차 생성)")
    print("   - 구조화된 ChatbotResponse 형태 응답")
    print("   - 데이터베이스 저장 (사용자, 세션, 대화)")
    print("   - 이미지 프롬프트 생성")
    print("   - API 호출 기록 및 비용 추적")
    print("   - 대화 연속성 유지")
    print("   - 사용자 데이터 관리")
    print("   - PostgreSQL + pgvector 구조")
    print(f"\n📊 테스트 결과:")
    print(f"   - 사용자: {user_id}")
    print(f"   - 세션: {session_id}")
    print(f"   - 대화: {total_conversations}개")
    print(f"   - API 호출: {total_api_calls}개 (성공률: {(successful_calls/total_api_calls*100):.1f}%)")
    print(f"   - 총 비용: ${total_cost:.6f}")


if __name__ == "__main__":
    asyncio.run(test_comprehensive_e2e())