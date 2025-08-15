"""
데이터베이스 통합 테스트
admin 사용자 계정으로 완전한 대화 플로우 테스트
"""

import asyncio
import sys
import os
from datetime import datetime

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.llm.analysis_service import AnalysisService
from app.llm.generation_service import GenerationService
from app.services.database_service import database_service
from app.schemas.llm_schemas import ConversationAnalysisRequest, ResponseGenerationRequest


async def test_complete_database_flow():
    """완전한 데이터베이스 통합 테스트"""
    
    print("🚀 데이터베이스 통합 테스트 시작")
    print("👤 사용자: admin (테스트 계정)")
    
    # 테스트 데이터
    admin_user_id = "admin"
    test_session_id = "test_session_001" 
    persona_id = "yuna"
    user_message = "안녕하세요! 저는 개발자입니다. 새로운 프로젝트를 시작하는데 조언을 구하고 싶어요."
    
    try:
        # ===== 1. 사용자 및 세션 설정 =====
        print(f"\n📋 1단계: 사용자 및 세션 설정")
        
        # 사용자 생성/조회
        user = database_service.get_or_create_user(
            user_id=admin_user_id,
            metadata={
                "name": "Admin User",
                "email": "admin@example.com",
                "role": "developer"
            }
        )
        print(f"✅ 사용자 설정: {user.user_id}")
        
        # 세션 생성/조회 
        session = database_service.get_or_create_session(
            user_id=admin_user_id,
            session_id=test_session_id,
            persona_id=persona_id,
            initial_relationships={
                'intimacy': 8.0,
                'trust': 12.0, 
                'affection': 15.0,
                'respect': 25.0,
                'attraction': 10.0
            }
        )
        print(f"✅ 세션 설정: {session.id}")
        print(f"   현재 관계: 친밀도={session.intimacy_level}, 신뢰도={session.trust_level}")
        
        # ===== 2. 1차 분석 LLM 호출 =====
        print(f"\n🔍 2단계: 1차 분석 LLM 호출")
        
        analysis_service = AnalysisService()
        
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
                "intimacy": float(session.intimacy_level),
                "trust": float(session.trust_level), 
                "affection": float(session.affection_level),
                "respect": float(session.respect_level),
                "attraction": float(session.attraction_level)
            }
        )
        
        analysis_result = await analysis_service.analyze_conversation(analysis_request)
        print(f"✅ 1차 분석 완료")
        print(f"   주요 감정: {analysis_result.analysis.primary_emotion}")
        print(f"   의도: {analysis_result.analysis.intent}")
        print(f"   키워드: {analysis_result.analysis.keywords}")
        print(f"   친밀도 영향: {analysis_result.analysis.intimacy_impact}")
        
        # ===== 3. 2차 생성 LLM 호출 =====
        print(f"\n💬 3단계: 2차 생성 LLM 호출")
        
        generation_service = GenerationService()
        
        generation_request = ResponseGenerationRequest(
            user_analysis=analysis_result.analysis,
            original_message=user_message,
            persona_id=persona_id,
            session_id=test_session_id,
            current_stage="friend",
            relationship_metrics={
                "intimacy": float(session.intimacy_level),
                "trust": float(session.trust_level),
                "affection": float(session.affection_level),
                "respect": float(session.respect_level), 
                "attraction": float(session.attraction_level)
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
            available_dialogue_hints=["개발", "프로젝트", "조언"]
        )
        
        generation_result = await generation_service.generate_response(generation_request)
        print(f"✅ 2차 생성 완료")
        print(f"   AI 응답: {generation_result.response.main_response[:100]}...")
        print(f"   응답 톤: {generation_result.response.response_tone}")
        print(f"   감정 상태: {generation_result.response.emotional_state}")
        
        # ===== 4. 대화 데이터베이스 저장 =====
        print(f"\n💾 4단계: 대화 데이터베이스 저장")
        
        # 임베딩 생성 (선택사항)
        user_message_embedding = await database_service.generate_and_store_embedding(user_message)
        print(f"✅ 사용자 메시지 임베딩 생성: {len(user_message_embedding) if user_message_embedding else 0}차원")
        
        # 완전한 대화 저장
        conversation_id = await database_service.save_conversation(
            session_uuid=session.id,
            user_message=user_message,
            analysis_result=analysis_result,
            generation_result=generation_result,
            image_prompt=generation_result.image_prompt,
            user_message_embedding=user_message_embedding
        )
        print(f"✅ 대화 저장 완료: {conversation_id}")
        
        # ===== 5. 관계 지표 업데이트 =====
        print(f"\n📈 5단계: 관계 지표 업데이트")
        
        updated_metrics = database_service.update_relationship_metrics(
            session_uuid=session.id,
            intimacy_delta=analysis_result.analysis.intimacy_impact,
            trust_delta=analysis_result.analysis.trust_impact,
            affection_delta=analysis_result.analysis.affection_impact,
            respect_delta=analysis_result.analysis.respect_impact,
            attraction_delta=analysis_result.analysis.attraction_impact
        )
        print(f"✅ 관계 지표 업데이트 완료")
        for metric, value in updated_metrics.items():
            print(f"   {metric}: {value:.1f}")
        
        # ===== 6. 메모리 검색 테스트 =====
        print(f"\n🧠 6단계: 메모리 검색 테스트")
        
        # 키워드 검색
        memories = await database_service.search_memories(
            user_id=admin_user_id,
            persona_id=persona_id,
            query_keywords=analysis_result.analysis.keywords[:3],
            limit=3
        )
        print(f"✅ 메모리 검색 완료: {len(memories)}개 발견")
        for memory in memories:
            print(f"   - {memory['type']}: {memory['title']}")
        
        # 유사한 대화 검색
        similar_convs = await database_service.find_similar_conversations(
            user_id=admin_user_id,
            persona_id=persona_id,
            current_keywords=analysis_result.analysis.keywords,
            current_intent=analysis_result.analysis.intent.value,
            limit=2
        )
        print(f"✅ 유사 대화 검색 완료: {len(similar_convs)}개 발견")
        
        # ===== 7. 최근 대화 조회 =====
        print(f"\n📜 7단계: 최근 대화 조회")
        
        recent_conversations = database_service.get_recent_conversations(
            user_id=admin_user_id,
            session_id=test_session_id,
            persona_id=persona_id,
            limit=5
        )
        print(f"✅ 최근 대화 조회: {len(recent_conversations)}개")
        for conv in recent_conversations:
            print(f"   사용자: {conv['user'][:50]}...")
            print(f"   AI: {conv['assistant'][:50]}...")
        
        # ===== 8. 비용 요약 조회 =====
        print(f"\n💰 8단계: 비용 요약 조회")
        
        user_cost_summary = database_service.get_user_cost_summary(admin_user_id)
        print(f"✅ 사용자 비용 요약:")
        print(f"   총 비용: ${user_cost_summary['total_cost']:.6f}")
        print(f"   총 호출: {user_cost_summary['total_calls']}회")
        print(f"   총 토큰: {user_cost_summary['total_tokens']}개")
        print(f"   평균 비용/호출: ${user_cost_summary['average_cost_per_call']:.6f}")
        
        for model, stats in user_cost_summary['by_model'].items():
            print(f"   {model}: {stats['calls']}회, ${stats['cost']:.6f}")
        
        system_summary = database_service.get_system_cost_summary()
        print(f"✅ 시스템 전체 요약:")
        print(f"   총 비용: ${system_summary['total_cost']:.6f}")
        print(f"   총 사용자: {system_summary['total_users']}명")
        print(f"   활성 세션: {system_summary['active_sessions']}개")
        
        print(f"\n🎉 데이터베이스 통합 테스트 완료!")
        
        return {
            'user_id': user.user_id,
            'session_id': str(session.id),
            'conversation_id': str(conversation_id),
            'cost_summary': user_cost_summary,
            'memories_found': len(memories),
            'similar_conversations': len(similar_convs)
        }
        
    except Exception as e:
        print(f"❌ 데이터베이스 통합 테스트 실패: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    print("🔧 데이터베이스 통합 테스트 준비")
    print("⚠️  주의: PostgreSQL 데이터베이스가 설정되어 있어야 합니다")
    print("📝 .env 파일에 DATABASE_URL이 올바르게 설정되어 있는지 확인하세요")
    print()
    
    try:
        # 데이터베이스 연결 테스트
        from app.database.models import get_db_manager
        db_manager = get_db_manager()
        
        print("✅ 데이터베이스 연결 성공")
        
        # 테이블 생성 (이미 존재하면 skip)
        db_manager.create_tables()
        print("✅ 테이블 생성/확인 완료")
        
        # 통합 테스트 실행
        result = asyncio.run(test_complete_database_flow())
        
        if result:
            print(f"\n📊 테스트 결과 요약:")
            print(f"   사용자 ID: {result['user_id']}")
            print(f"   세션 ID: {result['session_id']}")
            print(f"   대화 ID: {result['conversation_id']}")
            print(f"   총 비용: ${result['cost_summary']['total_cost']:.6f}")
            print(f"   메모리 발견: {result['memories_found']}개")
            print(f"   유사 대화: {result['similar_conversations']}개")
            print()
            print("🎉 모든 데이터베이스 기능이 정상 작동합니다!")
        
    except Exception as e:
        print(f"❌ 데이터베이스 설정 오류: {e}")
        print()
        print("🔧 해결 방법:")
        print("1. PostgreSQL이 설치되고 실행 중인지 확인")
        print("2. .env 파일에 올바른 DATABASE_URL 설정")
        print("3. pgvector 확장이 설치되어 있는지 확인")
        print("4. 데이터베이스 권한이 올바른지 확인")
        print()
        print("📝 설치 명령어:")
        print("   pip install -r requirements_db.txt")
        print("   # PostgreSQL에서: CREATE EXTENSION vector;")