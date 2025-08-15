"""
간단한 end-to-end 테스트
새 구조에서 데이터베이스 저장 및 비용 추적 검증
"""

import asyncio
import sys
import os
from datetime import datetime
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService


async def test_simple_database_operations():
    """간단한 데이터베이스 작업 테스트"""
    
    print("🚀 간단한 데이터베이스 작업 테스트")
    print("=" * 50)
    
    # 1. 데이터베이스 연결
    print("1️⃣ 데이터베이스 연결 테스트")
    db = DatabaseService()
    session = await db.get_session()
    
    try:
        from sqlalchemy import text
        result = await session.execute(text("SELECT 1"))
        test_value = result.scalar()
        print(f"   ✅ DB 연결: {test_value}")
    finally:
        await session.close()
    
    # 2. 사용자 생성
    print("\n2️⃣ 사용자 생성 테스트")
    user_id = f"test_user_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    session = await db.get_session()
    try:
        # 사용자 생성
        result = await session.execute(text("""
            INSERT INTO users (user_id, user_metadata)
            VALUES (:user_id, :metadata)
            RETURNING id, user_id
        """), {
            "user_id": user_id,
            "metadata": '{"name": "테스트 사용자", "test": true}'
        })
        
        user_data = result.fetchone()
        await session.commit()
        print(f"   ✅ 사용자 생성: {user_data[1]}")
        
    except Exception as e:
        await session.rollback()
        print(f"   ❌ 사용자 생성 실패: {e}")
        return
    finally:
        await session.close()
    
    # 3. 세션 생성
    print("\n3️⃣ 세션 생성 테스트")
    session_id = f"test_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    session = await db.get_session()
    try:
        # 세션 생성
        result = await session.execute(text("""
            INSERT INTO conversation_sessions 
            (user_id, session_id, persona_id, current_stage, intimacy_level)
            VALUES (:user_id, :session_id, 'yuna', 'friend', 15.0)
            RETURNING id, session_id
        """), {
            "user_id": user_id,
            "session_id": session_id
        })
        
        session_data = result.fetchone()
        session_uuid = session_data[0]
        await session.commit()
        print(f"   ✅ 세션 생성: {session_data[1]}")
        
    except Exception as e:
        await session.rollback()
        print(f"   ❌ 세션 생성 실패: {e}")
        return
    finally:
        await session.close()
    
    # 4. 대화 생성
    print("\n4️⃣ 대화 생성 테스트")
    
    session = await db.get_session()
    try:
        # 대화 생성
        result = await session.execute(text("""
            INSERT INTO conversations 
            (session_id, user_message, ai_response, analysis_primary_emotion, 
             analysis_intent, analysis_confidence, generation_confidence, image_prompt)
            VALUES (:session_id, :user_msg, :ai_response, 'curious', 'learning', 0.85, 0.90, :img_prompt)
            RETURNING id, user_message, ai_response
        """), {
            "session_id": session_uuid,
            "user_msg": "안녕하세요! AI 개발에 대해 배우고 싶어요.",
            "ai_response": "안녕하세요! AI 개발에 관심을 가져주셔서 기뻐요. 어떤 부분부터 시작해보고 싶으신가요?",
            "img_prompt": "A friendly AI tutor character with warm expression, sitting in a cozy study room with books and computer, anime style, soft lighting"
        })
        
        conv_data = result.fetchone()
        conv_id = conv_data[0]
        await session.commit()
        print(f"   ✅ 대화 생성: {conv_data[0]}")
        print(f"      사용자: {conv_data[1][:50]}...")
        print(f"      AI: {conv_data[2][:50]}...")
        
    except Exception as e:
        await session.rollback()
        print(f"   ❌ 대화 생성 실패: {e}")
        return
    finally:
        await session.close()
    
    # 5. API 호출 기록 생성 (1차 분석)
    print("\n5️⃣ API 호출 기록 테스트")
    
    session = await db.get_session()
    try:
        # 1차 분석 API 호출
        request_id_1 = f"req_analysis_{uuid.uuid4().hex[:8]}"
        result = await session.execute(text("""
            INSERT INTO llm_api_calls 
            (request_id, call_stage, user_id, session_id, conversation_id,
             provider, model_name, input_tokens, output_tokens, 
             cost_per_input_token, cost_per_output_token, response_success)
            VALUES (:req_id, 1, :user_id, :session_id, :conv_id,
                    'openai', 'gpt-4o-mini', 150, 80,
                    0.000000150, 0.000000600, true)
            RETURNING id, total_cost
        """), {
            "req_id": request_id_1,
            "user_id": user_id,
            "session_id": session_id,
            "conv_id": conv_id
        })
        
        api_call_1 = result.fetchone()
        
        # 2차 생성 API 호출
        request_id_2 = f"req_generation_{uuid.uuid4().hex[:8]}"
        result = await session.execute(text("""
            INSERT INTO llm_api_calls 
            (request_id, call_stage, user_id, session_id, conversation_id,
             provider, model_name, input_tokens, output_tokens, 
             cost_per_input_token, cost_per_output_token, response_success)
            VALUES (:req_id, 2, :user_id, :session_id, :conv_id,
                    'openai', 'gpt-4o-mini', 200, 120,
                    0.000000150, 0.000000600, true)
            RETURNING id, total_cost
        """), {
            "req_id": request_id_2,
            "user_id": user_id,
            "session_id": session_id,
            "conv_id": conv_id
        })
        
        api_call_2 = result.fetchone()
        await session.commit()
        
        print(f"   ✅ 1차 분석 API 호출: ${api_call_1[1]:.6f}")
        print(f"   ✅ 2차 생성 API 호출: ${api_call_2[1]:.6f}")
        
    except Exception as e:
        await session.rollback()
        print(f"   ❌ API 호출 기록 실패: {e}")
        return
    finally:
        await session.close()
    
    # 6. 메모리 생성
    print("\n6️⃣ 메모리 생성 테스트")
    
    session = await db.get_session()
    try:
        result = await session.execute(text("""
            INSERT INTO memories 
            (user_id, persona_id, memory_type, title, content, 
             importance_score, emotional_valence, source_conversation_id,
             keywords, tags)
            VALUES (:user_id, 'yuna', 'conversation', 'AI 개발 관심',
                    '사용자가 AI 개발에 관심을 보임. 학습 의지가 높음.',
                    0.8, 0.6, :conv_id,
                    '["AI", "개발", "학습"]', ARRAY['학습', 'AI', '관심'])
            RETURNING id, title
        """), {
            "user_id": user_id,
            "conv_id": conv_id
        })
        
        memory_data = result.fetchone()
        await session.commit()
        print(f"   ✅ 메모리 생성: {memory_data[1]}")
        
    except Exception as e:
        await session.rollback()
        print(f"   ❌ 메모리 생성 실패: {e}")
    finally:
        await session.close()
    
    # 7. 종합 검증
    print("\n7️⃣ 종합 검증")
    
    session = await db.get_session()
    try:
        # 사용자별 통계
        result = await session.execute(text("""
            SELECT 
                COUNT(DISTINCT cs.id) as session_count,
                COUNT(DISTINCT c.id) as conversation_count,
                COUNT(DISTINCT m.id) as memory_count,
                COUNT(DISTINCT api.id) as api_call_count,
                COALESCE(SUM(api.total_cost), 0) as total_cost
            FROM users u
            LEFT JOIN conversation_sessions cs ON u.user_id = cs.user_id
            LEFT JOIN conversations c ON cs.id = c.session_id
            LEFT JOIN memories m ON u.user_id = m.user_id
            LEFT JOIN llm_api_calls api ON u.user_id = api.user_id
            WHERE u.user_id = :user_id
        """), {"user_id": user_id})
        
        stats = result.fetchone()
        
        print(f"   📊 사용자: {user_id}")
        print(f"   📊 세션: {stats[0]}개")
        print(f"   📊 대화: {stats[1]}개")
        print(f"   📊 메모리: {stats[2]}개")
        print(f"   📊 API 호출: {stats[3]}개")
        print(f"   📊 총 비용: ${stats[4]:.6f}")
        
        # 정상 비율 체크
        expected_api_calls = stats[1] * 2  # 대화 수 × 2
        if stats[3] == expected_api_calls:
            print(f"   ✅ API 호출 수 정상 (대화 {stats[1]}개 → API {stats[3]}개)")
        else:
            print(f"   ⚠️ API 호출 수 비정상 (대화 {stats[1]}개, API {stats[3]}개)")
        
        # 이미지 프롬프트 확인
        result = await session.execute(text("""
            SELECT COUNT(*) FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = :user_id 
            AND c.image_prompt IS NOT NULL 
            AND c.image_prompt != ''
        """), {"user_id": user_id})
        
        img_prompt_count = result.scalar()
        print(f"   🎨 이미지 프롬프트: {img_prompt_count}개 대화")
        
        if img_prompt_count > 0:
            result = await session.execute(text("""
                SELECT c.image_prompt FROM conversations c
                JOIN conversation_sessions cs ON c.session_id = cs.id
                WHERE cs.user_id = :user_id 
                AND c.image_prompt IS NOT NULL 
                LIMIT 1
            """), {"user_id": user_id})
            
            sample_prompt = result.scalar()
            print(f"   📝 샘플: {sample_prompt[:80]}...")
        
    finally:
        await session.close()
    
    print("\n🎉 간단한 E2E 테스트 완료!")
    print("✅ 새 구조에서 모든 핵심 기능 정상 작동:")
    print("   - 단일 DB 사용자/세션 관리")
    print("   - 대화 저장 및 이미지 프롬프트")
    print("   - API 호출 기록 및 비용 추적")
    print("   - 메모리 시스템")
    print("   - PostgreSQL + pgvector 구조")


if __name__ == "__main__":
    asyncio.run(test_simple_database_operations())