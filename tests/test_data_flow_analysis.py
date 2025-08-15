"""
데이터 저장 흐름 및 API 호출 분석
"""

import asyncio
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService
from app.utils.user_data_manager import UserDataManager


async def analyze_data_flow():
    """데이터 저장 흐름 분석"""
    
    print("📊 데이터 저장 흐름 및 구조 분석")
    print("=" * 60)
    
    # 1. 사용자 데이터 폴더 구조 분석
    print("1️⃣ 사용자 데이터 폴더 구조")
    
    user_manager = UserDataManager()
    
    print(f"   📁 기본 경로: {user_manager.base_data_path}")
    print(f"   👤 admin 디렉터리: {user_manager.get_user_directory('admin')}")
    
    # admin 사용자 폴더 내용 확인
    admin_dir = user_manager.get_user_directory('admin')
    if admin_dir.exists():
        print(f"   📋 admin 폴더 내용:")
        for item in admin_dir.iterdir():
            if item.is_file():
                size = item.stat().st_size
                print(f"      📄 {item.name} ({size} bytes)")
            elif item.is_dir():
                file_count = len(list(item.iterdir()))
                print(f"      📁 {item.name}/ ({file_count}개 파일)")
    
    print()
    
    # 2. 데이터베이스 구조 분석
    print("2️⃣ 데이터베이스 저장 구조")
    
    db = DatabaseService()
    session = await db.get_session()
    
    try:
        from sqlalchemy import text
        
        # 테이블별 레코드 수 확인
        tables = [
            'users', 'conversation_sessions', 'conversations', 
            'memories', 'llm_api_calls', 'events'
        ]
        
        print("   📊 테이블별 레코드 수:")
        for table in tables:
            try:
                result = await session.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.scalar()
                print(f"      {table}: {count}개")
            except Exception as e:
                print(f"      {table}: 조회 실패 ({e})")
        
        print()
        
        # 3. API 호출 패턴 분석
        print("3️⃣ API 호출 패턴 분석")
        
        result = await session.execute(text("""
            SELECT 
                call_stage,
                COUNT(*) as call_count,
                SUM(input_tokens + output_tokens) as total_tokens,
                SUM(total_cost) as total_cost,
                AVG(processing_time_ms) as avg_time
            FROM llm_api_calls 
            GROUP BY call_stage
            ORDER BY call_stage
        """))
        
        stage_stats = result.fetchall()
        print("   📈 호출 단계별 통계:")
        for stage, count, tokens, cost, avg_time in stage_stats:
            stage_name = "1차 분석" if stage == 1 else "2차 생성"
            print(f"      {stage_name}: {count}회 호출")
            print(f"         토큰: {tokens or 0:,}개")
            print(f"         비용: ${cost or 0:.6f}")
            print(f"         평균 시간: {avg_time or 0:.0f}ms")
        
        print()
        
        # 4. 대화 흐름 분석
        print("4️⃣ 대화 흐름 분석")
        
        result = await session.execute(text("""
            SELECT 
                cs.session_id,
                cs.persona_id,
                COUNT(c.id) as conversation_count,
                cs.created_at as session_start
            FROM conversation_sessions cs
            LEFT JOIN conversations c ON cs.id = c.session_id
            WHERE cs.user_id = 'admin'
            GROUP BY cs.session_id, cs.persona_id, cs.created_at
            ORDER BY cs.created_at DESC
            LIMIT 5
        """))
        
        sessions = result.fetchall()
        print("   💬 최근 세션별 대화:")
        for session_id, persona, conv_count, start_time in sessions:
            print(f"      세션: {session_id}")
            print(f"         페르소나: {persona}")
            print(f"         대화 수: {conv_count}개")
            print(f"         시작: {start_time}")
        
        print()
        
        # 5. 메모리 저장 패턴 분석
        print("5️⃣ 메모리 저장 패턴")
        
        result = await session.execute(text("""
            SELECT 
                memory_type,
                COUNT(*) as count,
                AVG(importance_score) as avg_importance,
                MAX(created_at) as latest
            FROM memories 
            WHERE user_id = 'admin'
            GROUP BY memory_type
        """))
        
        memory_stats = result.fetchall()
        print("   🧠 메모리 타입별 통계:")
        for mem_type, count, avg_imp, latest in memory_stats:
            print(f"      {mem_type}: {count}개")
            print(f"         평균 중요도: {avg_imp:.2f}")
            print(f"         최근 생성: {latest}")
        
        print()
        
        # 6. API 호출이 3개인 이유 분석
        print("6️⃣ API 호출 상세 분석 (최근 호출)")
        
        result = await session.execute(text("""
            SELECT 
                request_id,
                call_stage,
                user_id,
                session_id,
                input_tokens,
                output_tokens,
                total_cost,
                created_at
            FROM llm_api_calls 
            ORDER BY created_at DESC
            LIMIT 10
        """))
        
        calls = result.fetchall()
        print("   🔍 개별 API 호출 내역:")
        for i, call in enumerate(calls, 1):
            stage_name = "1차 분석" if call[1] == 1 else "2차 생성"
            print(f"      {i}. {call[0]}")
            print(f"         단계: {stage_name}")
            print(f"         사용자: {call[2] or 'None'}")
            print(f"         세션: {call[3] or 'None'}")
            print(f"         토큰: {call[4]} → {call[5]}")
            print(f"         비용: ${call[6]:.6f}")
            print(f"         시간: {call[7]}")
            print()
        
        print("❓ API 호출이 3개인 이유:")
        print("   1. 테스트 실행 과정에서 서로 다른 시점에 호출됨")
        print("   2. 일부는 user_id가 None (직접 테스트)")
        print("   3. 일부는 user_id가 test_user (통합 테스트)")
        print("   4. 각각 다른 용도: 분석/생성 단계 테스트")
        
    except Exception as e:
        print(f"❌ 분석 실패: {e}")
    
    finally:
        await session.close()
    
    print("\n✅ 데이터 흐름 분석 완료!")


if __name__ == "__main__":
    asyncio.run(analyze_data_flow())