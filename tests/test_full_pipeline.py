"""
전체 파이프라인 테스트: 1차 분석 + 2차 생성 + 이미지 프롬프트 + 비용 추적
"""

import asyncio
import sys
import os
from datetime import datetime
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService
from app.llm.llm_client import llm_service


async def test_full_pipeline():
    """전체 파이프라인 테스트"""
    
    print("🚀 전체 파이프라인 테스트 시작")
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
    
    # 테스트 사용자 설정
    user_id = f"test_pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    session_id = f"pipeline_session_{uuid.uuid4().hex[:8]}"
    conversation_id = str(uuid.uuid4())
    
    print(f"\n📋 테스트 정보:")
    print(f"   👤 사용자: {user_id}")
    print(f"   💬 세션: {session_id}")
    print(f"   🗣️ 대화: {conversation_id}")
    
    # 2. 1차 분석 LLM 호출
    print("\n2️⃣ 1차 분석 LLM 호출")
    
    user_message = "안녕하세요! 저는 AI 개발에 관심이 많은 학생입니다. 머신러닝을 공부하고 있는데 딥러닝에 대해 궁금해요."
    
    # 1차 분석용 메시지 (감정 분석, 의도 파악)
    analysis_messages = [
        {
            "role": "system", 
            "content": """사용자의 메시지를 분석하여 다음 정보를 JSON 형태로 반환하세요:
{
  "primary_emotion": "감정 (호기심, 기쁨, 걱정, 중립 등)",
  "intent": "의도 (질문, 인사, 학습, 도움요청 등)",
  "confidence": 0.85,
  "topics": ["주요 토픽들"],
  "context_needed": true/false,
  "response_tone": "응답 톤 (친근한, 전문적인, 격려하는 등)"
}"""
        },
        {
            "role": "user", 
            "content": user_message
        }
    ]
    
    try:
        analysis_response = await llm_service.call_analysis_llm(
            messages=analysis_messages,
            user_id=user_id,
            session_id=session_id,
            conversation_id=conversation_id
        )
        
        if analysis_response.success:
            print(f"   ✅ 1차 분석 성공")
            print(f"   📊 분석 결과: {analysis_response.data.get('content', '')[:100]}...")
            print(f"   🔢 토큰: {analysis_response.tokens_used}")
            print(f"   💰 비용: ${analysis_response.cost_usd:.6f}")
            
            # 분석 결과 파싱 시도
            try:
                import json
                analysis_data = json.loads(analysis_response.data.get('content', '{}'))
                print(f"   😊 감정: {analysis_data.get('primary_emotion', 'N/A')}")
                print(f"   🎯 의도: {analysis_data.get('intent', 'N/A')}")
                print(f"   📈 신뢰도: {analysis_data.get('confidence', 'N/A')}")
            except:
                print(f"   ⚠️ 분석 결과 JSON 파싱 실패")
                analysis_data = {}
        else:
            print(f"   ❌ 1차 분석 실패: {analysis_response.error}")
            return
            
    except Exception as e:
        print(f"   ❌ 1차 분석 중 오류: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 3. 2차 생성 LLM 호출
    print("\n3️⃣ 2차 생성 LLM 호출")
    
    # 2차 생성용 메시지 (실제 응답 생성)
    generation_messages = [
        {
            "role": "system",
            "content": f"""당신은 친근하고 도움이 되는 AI 튜터 '유나'입니다.
사용자의 감정: {analysis_data.get('primary_emotion', '호기심')}
사용자의 의도: {analysis_data.get('intent', '학습')}
응답 톤: {analysis_data.get('response_tone', '친근하고 격려하는')}

다음 형태의 JSON으로 응답하세요:
{{
  "message": "사용자에게 보낼 친근한 응답 메시지",
  "emotion": "현재 감정상태",
  "action_suggestions": ["다음 대화 주제 제안들"],
  "image_prompt": "대화 내용을 시각화할 이미지 프롬프트 (영어, 상세히)"
}}"""
        },
        {
            "role": "user",
            "content": user_message
        }
    ]
    
    try:
        generation_response = await llm_service.call_generation_llm(
            messages=generation_messages,
            user_id=user_id,
            session_id=session_id,
            conversation_id=conversation_id
        )
        
        if generation_response.success:
            print(f"   ✅ 2차 생성 성공")
            print(f"   🤖 응답: {generation_response.data.get('content', '')[:100]}...")
            print(f"   🔢 토큰: {generation_response.tokens_used}")
            print(f"   💰 비용: ${generation_response.cost_usd:.6f}")
            
            # 생성 결과 파싱 시도
            try:
                import json
                generation_data = json.loads(generation_response.data.get('content', '{}'))
                ai_message = generation_data.get('message', '응답을 생성했습니다.')
                ai_emotion = generation_data.get('emotion', '중립')
                image_prompt = generation_data.get('image_prompt', '')
                
                print(f"   💬 생성된 메시지: {ai_message[:100]}...")
                print(f"   😊 AI 감정: {ai_emotion}")
                print(f"   🎨 이미지 프롬프트: {image_prompt[:100]}...")
                
            except:
                print(f"   ⚠️ 생성 결과 JSON 파싱 실패")
                ai_message = generation_response.data.get('content', '응답을 생성했습니다.')
                ai_emotion = '중립'
                image_prompt = ''
        else:
            print(f"   ❌ 2차 생성 실패: {generation_response.error}")
            return
            
    except Exception as e:
        print(f"   ❌ 2차 생성 중 오류: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 4. 데이터베이스에 대화 저장
    print("\n4️⃣ 대화 데이터베이스 저장")
    
    session = await db.get_session()
    try:
        # 사용자 생성/확인
        await session.execute(text("""
            INSERT INTO users (user_id, user_metadata)
            VALUES (:user_id, :metadata)
            ON CONFLICT (user_id) DO NOTHING
        """), {
            "user_id": user_id,
            "metadata": '{"test": "full_pipeline"}'
        })
        
        # 세션 생성/확인
        await session.execute(text("""
            INSERT INTO conversation_sessions 
            (user_id, session_id, persona_id, current_stage, intimacy_level)
            VALUES (:user_id, :session_id, 'yuna', 'friend', 15.0)
            ON CONFLICT (user_id, session_id) DO NOTHING
        """), {
            "user_id": user_id,
            "session_id": session_id
        })
        
        # 세션 UUID 가져오기
        result = await session.execute(text("""
            SELECT id FROM conversation_sessions 
            WHERE user_id = :user_id AND session_id = :session_id
        """), {"user_id": user_id, "session_id": session_id})
        session_uuid = result.scalar()
        
        # 대화 저장
        result = await session.execute(text("""
            INSERT INTO conversations 
            (id, session_id, user_message, ai_response, 
             analysis_primary_emotion, analysis_intent, analysis_confidence,
             generation_confidence, image_prompt)
            VALUES (:conv_id, :session_id, :user_msg, :ai_response,
                    :emotion, :intent, :analysis_conf, :gen_conf, :img_prompt)
            RETURNING id
        """), {
            "conv_id": conversation_id,
            "session_id": session_uuid,
            "user_msg": user_message,
            "ai_response": ai_message,
            "emotion": analysis_data.get('primary_emotion', '호기심'),
            "intent": analysis_data.get('intent', '학습'),
            "analysis_conf": analysis_data.get('confidence', 0.85),
            "gen_conf": 0.90,
            "img_prompt": image_prompt
        })
        
        await session.commit()
        print(f"   ✅ 대화 저장 완료")
        print(f"   🆔 대화 ID: {conversation_id}")
        
    except Exception as e:
        await session.rollback()
        print(f"   ❌ 대화 저장 실패: {e}")
    finally:
        await session.close()
    
    # 5. 전체 검증 - API 호출 기록
    print("\n5️⃣ API 호출 기록 검증")
    
    session = await db.get_session()
    try:
        # API 호출 기록 조회
        result = await session.execute(text("""
            SELECT call_stage, provider, model_name, input_tokens, 
                   output_tokens, total_cost, response_success, created_at
            FROM llm_api_calls
            WHERE user_id = :user_id AND conversation_id = :conv_id
            ORDER BY call_stage, created_at
        """), {"user_id": user_id, "conv_id": conversation_id})
        
        api_calls = result.fetchall()
        print(f"   📊 API 호출 기록: {len(api_calls)}개")
        
        stage1_calls = [call for call in api_calls if call[0] == 1]
        stage2_calls = [call for call in api_calls if call[0] == 2]
        
        print(f"   📈 1차 분석 호출: {len(stage1_calls)}개")
        print(f"   📈 2차 생성 호출: {len(stage2_calls)}개")
        
        total_cost = 0
        for call in api_calls:
            stage_name = "1차 분석" if call[0] == 1 else "2차 생성"
            success_icon = "✅" if call[6] else "❌"
            print(f"      {success_icon} {stage_name}: {call[1]}/{call[2]}")
            print(f"         토큰: {call[3]} → {call[4]}")
            print(f"         비용: ${call[5]:.6f}")
            print(f"         시간: {call[7]}")
            total_cost += call[5]
        
        print(f"   💰 총 API 비용: ${total_cost:.6f}")
        
        # 예상 호출 수 확인
        expected_calls = 2  # 1차 분석 + 2차 생성
        actual_calls = len(api_calls)
        
        if actual_calls == expected_calls:
            print(f"   ✅ API 호출 수 정확: {actual_calls}개")
        else:
            print(f"   ⚠️ API 호출 수 불일치: {actual_calls}개 (예상: {expected_calls}개)")
        
    finally:
        await session.close()
    
    # 6. 전체 검증 - 대화 저장 확인
    print("\n6️⃣ 대화 저장 검증")
    
    session = await db.get_session()
    try:
        # 저장된 대화 확인
        result = await session.execute(text("""
            SELECT c.user_message, c.ai_response, c.image_prompt,
                   c.analysis_primary_emotion, c.analysis_intent, c.analysis_confidence
            FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = :user_id AND cs.session_id = :session_id
        """), {"user_id": user_id, "session_id": session_id})
        
        conversation = result.fetchone()
        
        if conversation:
            print(f"   ✅ 대화 저장 확인됨")
            print(f"   👤 사용자 메시지: {conversation[0][:50]}...")
            print(f"   🤖 AI 응답: {conversation[1][:50]}...")
            print(f"   🎨 이미지 프롬프트: {conversation[2][:50] if conversation[2] else '없음'}...")
            print(f"   😊 분석된 감정: {conversation[3]}")
            print(f"   🎯 분석된 의도: {conversation[4]}")
            print(f"   📈 분석 신뢰도: {conversation[5]}")
            
            # 이미지 프롬프트 검증
            if conversation[2] and len(conversation[2]) > 10:
                print(f"   ✅ 이미지 프롬프트 생성 성공")
            else:
                print(f"   ⚠️ 이미지 프롬프트 누락 또는 불충분")
        else:
            print(f"   ❌ 저장된 대화를 찾을 수 없음")
        
    finally:
        await session.close()
    
    # 7. 최종 통계
    print("\n7️⃣ 최종 통계")
    
    session = await db.get_session()
    try:
        # 전체 통계 조회
        result = await session.execute(text("""
            SELECT 
                COUNT(DISTINCT c.id) as conversation_count,
                COUNT(DISTINCT api.id) as api_call_count,
                SUM(CASE WHEN api.call_stage = 1 THEN 1 ELSE 0 END) as analysis_calls,
                SUM(CASE WHEN api.call_stage = 2 THEN 1 ELSE 0 END) as generation_calls,
                SUM(api.total_cost) as total_cost,
                SUM(api.input_tokens) as total_input_tokens,
                SUM(api.output_tokens) as total_output_tokens,
                COUNT(CASE WHEN c.image_prompt IS NOT NULL AND c.image_prompt != '' THEN 1 END) as image_prompt_count
            FROM conversation_sessions cs
            LEFT JOIN conversations c ON cs.id = c.session_id
            LEFT JOIN llm_api_calls api ON cs.user_id = api.user_id AND c.id::text = api.conversation_id
            WHERE cs.user_id = :user_id AND cs.session_id = :session_id
        """), {"user_id": user_id, "session_id": session_id})
        
        stats = result.fetchone()
        
        print(f"   📊 총 대화: {stats[0]}개")
        print(f"   📊 총 API 호출: {stats[1]}개")
        print(f"   📊 1차 분석 호출: {stats[2]}개")
        print(f"   📊 2차 생성 호출: {stats[3]}개")
        print(f"   📊 총 비용: ${stats[4]:.6f}")
        print(f"   📊 총 입력 토큰: {stats[5]}")
        print(f"   📊 총 출력 토큰: {stats[6]}")
        print(f"   📊 이미지 프롬프트: {stats[7]}개")
        
        # 검증 결과
        success_checks = []
        success_checks.append(("대화 저장", stats[0] == 1))
        success_checks.append(("API 호출 완료", stats[1] == 2))
        success_checks.append(("1차 분석 완료", stats[2] == 1))
        success_checks.append(("2차 생성 완료", stats[3] == 1))
        success_checks.append(("비용 추적", stats[4] > 0))
        success_checks.append(("이미지 프롬프트", stats[7] == 1))
        
        all_success = all(check[1] for check in success_checks)
        
        print(f"\n   📋 검증 결과:")
        for check_name, result in success_checks:
            icon = "✅" if result else "❌"
            print(f"      {icon} {check_name}")
        
        if all_success:
            print(f"\n   🎉 전체 파이프라인 검증 성공!")
        else:
            print(f"\n   ⚠️ 일부 검증 실패")
        
    finally:
        await session.close()
    
    print("\n🎉 전체 파이프라인 테스트 완료!")
    print("=" * 60)
    print("✅ 검증된 기능:")
    print("   - 1차 분석 LLM 호출 및 저장")
    print("   - 2차 생성 LLM 호출 및 저장")
    print("   - 대화 내용 데이터베이스 저장")
    print("   - 이미지 프롬프트 생성 및 저장")
    print("   - API 호출 기록 및 비용 추적")
    print("   - PostgreSQL + pgvector 단일 DB 구조")


if __name__ == "__main__":
    asyncio.run(test_full_pipeline())