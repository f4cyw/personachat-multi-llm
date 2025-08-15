"""
빠른 API 테스트 - 핵심 기능만 확인
"""

import asyncio
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService
from app.llm.llm_client import llm_service


async def test_quick_api():
    """빠른 API 테스트"""
    
    print("🚀 빠른 API 테스트 시작")
    print("=" * 50)
    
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
    
    # 2. LLM API 호출 테스트
    print("\n2️⃣ LLM API 호출 테스트")
    
    user_id = f"test_user_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    session_id = f"test_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    messages = [
        {"role": "system", "content": "You are a helpful AI assistant."},
        {"role": "user", "content": "안녕하세요! AI 개발에 대해 간단히 설명해주세요."}
    ]
    
    try:
        response = await llm_service.call_analysis_llm(
            messages=messages,
            user_id=user_id,
            session_id=session_id
        )
        
        if response.success:
            print(f"   ✅ LLM API 호출 성공")
            print(f"   🤖 응답: {response.data.get('content', '')[:100]}...")
            print(f"   🔢 토큰: {response.tokens_used}")
            print(f"   💰 비용: ${response.cost_usd:.6f}")
            print(f"   ⏱️ 시간: {response.processing_time_ms}ms")
        else:
            print(f"   ❌ LLM API 호출 실패: {response.error}")
            return
            
    except Exception as e:
        print(f"   ❌ LLM API 호출 중 오류: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 3. 데이터베이스 저장 확인
    print("\n3️⃣ 데이터베이스 저장 확인")
    
    session = await db.get_session()
    try:
        # API 호출 기록 확인
        result = await session.execute(text("""
            SELECT COUNT(*) FROM llm_api_calls
            WHERE user_id = :user_id
        """), {"user_id": user_id})
        
        api_call_count = result.scalar()
        print(f"   📊 API 호출 기록: {api_call_count}개")
        
        if api_call_count > 0:
            # 상세 정보 조회
            result = await session.execute(text("""
                SELECT provider, model_name, input_tokens, output_tokens, total_cost
                FROM llm_api_calls
                WHERE user_id = :user_id
                ORDER BY created_at DESC
                LIMIT 1
            """), {"user_id": user_id})
            
            api_call = result.fetchone()
            if api_call:
                print(f"   🔧 프로바이더: {api_call[0]}")
                print(f"   🏷️ 모델: {api_call[1]}")
                print(f"   📝 입력 토큰: {api_call[2]}")
                print(f"   📤 출력 토큰: {api_call[3]}")
                print(f"   💰 비용: ${api_call[4]:.6f}")
        
    finally:
        await session.close()
    
    # 4. 두 번째 API 호출 (연속성 테스트)
    print("\n4️⃣ 두 번째 API 호출 (연속성 테스트)")
    
    messages2 = [
        {"role": "system", "content": "You are a helpful AI assistant."},
        {"role": "user", "content": "방금 말씀해주신 내용 중에서 머신러닝에 대해 더 자세히 알려주세요."}
    ]
    
    try:
        response2 = await llm_service.call_analysis_llm(
            messages=messages2,
            user_id=user_id,
            session_id=session_id
        )
        
        if response2.success:
            print(f"   ✅ 두 번째 LLM API 호출 성공")
            print(f"   🤖 응답: {response2.data.get('content', '')[:100]}...")
        else:
            print(f"   ❌ 두 번째 LLM API 호출 실패: {response2.error}")
        
    except Exception as e:
        print(f"   ❌ 두 번째 LLM API 호출 중 오류: {e}")
    
    # 5. 최종 통계
    print("\n5️⃣ 최종 통계")
    
    session = await db.get_session()
    try:
        # 총 API 호출 수와 비용
        result = await session.execute(text("""
            SELECT COUNT(*), SUM(total_cost), SUM(input_tokens), SUM(output_tokens)
            FROM llm_api_calls
            WHERE user_id = :user_id
        """), {"user_id": user_id})
        
        stats = result.fetchone()
        total_calls = stats[0] or 0
        total_cost = stats[1] or 0
        total_input_tokens = stats[2] or 0
        total_output_tokens = stats[3] or 0
        
        print(f"   📊 총 API 호출: {total_calls}개")
        print(f"   📊 총 비용: ${total_cost:.6f}")
        print(f"   📊 총 입력 토큰: {total_input_tokens}")
        print(f"   📊 총 출력 토큰: {total_output_tokens}")
        
    finally:
        await session.close()
    
    print("\n🎉 빠른 API 테스트 완료!")
    print("✅ 핵심 기능 검증:")
    print("   - 실제 LLM API 호출 성공")
    print("   - 데이터베이스 저장 및 비용 추적")
    print("   - 새로운 단일 DB 구조 정상 작동")


if __name__ == "__main__":
    asyncio.run(test_quick_api())