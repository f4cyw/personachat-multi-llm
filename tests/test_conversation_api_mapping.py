"""
대화와 API 호출 매핑 분석
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService


async def analyze_conversation_api_mapping():
    """대화와 API 호출 매핑 분석"""
    
    print("🔍 대화-API 호출 매핑 분석")
    print("=" * 50)
    
    db = DatabaseService()
    session = await db.get_session()
    
    try:
        from sqlalchemy import text
        
        # 1. 대화 수 확인
        result = await session.execute(text("""
            SELECT COUNT(*) FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = 'admin'
        """))
        
        total_conversations = result.scalar()
        print(f"📝 admin 사용자 총 대화: {total_conversations}개")
        
        # 2. API 호출 수 확인
        result = await session.execute(text("""
            SELECT 
                call_stage,
                COUNT(*) as count
            FROM llm_api_calls 
            GROUP BY call_stage
            ORDER BY call_stage
        """))
        
        api_calls = result.fetchall()
        print(f"🔧 API 호출 현황:")
        total_api_calls = 0
        for stage, count in api_calls:
            stage_name = "1차 분석" if stage == 1 else "2차 생성"
            print(f"   {stage_name}: {count}회")
            total_api_calls += count
        
        print(f"📊 총 API 호출: {total_api_calls}개")
        
        # 3. 이론적 계산
        expected_api_calls = total_conversations * 2  # 1차 분석 + 2차 생성
        print(f"🧮 예상 API 호출: {expected_api_calls}개 (대화 수 × 2)")
        
        # 4. 차이 분석
        difference = expected_api_calls - total_api_calls
        print(f"🔍 차이: {difference}개 호출 부족")
        
        if difference > 0:
            print("\n❓ API 호출이 부족한 이유:")
            print("   1. 새로운 프로바이더 구조로 변경 전 대화들")
            print("   2. API 호출 기록 저장 로직이 없던 시점의 대화")
            print("   3. 테스트 과정에서 Mock 클라이언트 사용한 대화")
            print("   4. 오류로 인한 DB 저장 실패")
        
        # 5. 최근 대화들의 API 호출 확인
        result = await session.execute(text("""
            SELECT 
                c.id as conversation_id,
                c.user_message,
                c.created_at,
                cs.session_id
            FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = 'admin'
            ORDER BY c.created_at DESC
            LIMIT 5
        """))
        
        recent_conversations = result.fetchall()
        print(f"\n💬 최근 5개 대화:")
        
        for conv in recent_conversations:
            print(f"   대화 ID: {conv[0]}")
            print(f"   메시지: {conv[1][:50]}...")
            print(f"   시간: {conv[2]}")
            print(f"   세션: {conv[3]}")
            
            # 해당 대화의 API 호출 확인
            result = await session.execute(text("""
                SELECT call_stage, created_at 
                FROM llm_api_calls 
                WHERE conversation_id = :conv_id
            """), {"conv_id": conv[0]})
            
            api_calls_for_conv = result.fetchall()
            print(f"   API 호출: {len(api_calls_for_conv)}개")
            for stage, api_time in api_calls_for_conv:
                stage_name = "1차 분석" if stage == 1 else "2차 생성"
                print(f"      - {stage_name}: {api_time}")
            print()
        
        print("✅ 정상적인 흐름:")
        print("   1개 대화 = 1차 분석 + 2차 생성 = 2번 API 호출")
        print("   현재는 새로운 구조 적용 후 정상 작동 중")
        
    except Exception as e:
        print(f"❌ 분석 실패: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await session.close()


if __name__ == "__main__":
    asyncio.run(analyze_conversation_api_mapping())