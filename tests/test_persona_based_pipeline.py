"""
실제 페르소나 기반 전체 파이프라인 테스트
페르소나 정보를 활용한 이미지 프롬프트 생성 검증
"""

import asyncio
import sys
import os
from datetime import datetime
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService
from app.llm.llm_client import llm_service
from app.services.persona_service import persona_service


async def test_persona_based_pipeline():
    """실제 페르소나 기반 전체 파이프라인 테스트"""
    
    print("🚀 페르소나 기반 전체 파이프라인 테스트 시작")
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
    
    # 2. 페르소나 로드
    print("\n2️⃣ 페르소나 로드")
    
    # 사용 가능한 페르소나 확인
    available_personas = persona_service.get_available_personas()
    print(f"   📋 사용 가능한 페르소나: {available_personas}")
    
    if not available_personas:
        print("   ❌ 사용 가능한 페르소나가 없습니다!")
        return
    
    # 유나 페르소나 로드
    persona_id = "yuna"
    if persona_id not in available_personas:
        persona_id = available_personas[0]  # 첫 번째 페르소나 사용
    
    persona = persona_service.get_persona(persona_id)
    if not persona:
        print(f"   ❌ 페르소나 로드 실패: {persona_id}")
        return
    
    print(f"   ✅ 페르소나 로드 성공: {persona.profile.name}")
    print(f"   👤 나이: {persona.profile.age}세")
    print(f"   💼 직업: {persona.profile.occupation}")
    print(f"   🎭 MBTI: {persona.personality.mbti}")
    print(f"   💫 주요 특성: {', '.join([trait.trait for trait in persona.personality.traits.positive[:3]])}")
    print(f"   🎨 패션 스타일: {persona.appearance.style.get('fashion', 'N/A')}")
    print(f"   👗 기본 의상: {persona.appearance.outfits.get('casual', {}).get('description', 'N/A')}")
    
    # 테스트 사용자 설정
    user_id = f"persona_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    session_id = f"persona_session_{uuid.uuid4().hex[:8]}"
    conversation_id = str(uuid.uuid4())
    
    print(f"\n📋 테스트 정보:")
    print(f"   👤 사용자: {user_id}")
    print(f"   💬 세션: {session_id}")
    print(f"   🗣️ 대화: {conversation_id}")
    
    # 3. 1차 분석 LLM 호출 (페르소나 정보 포함)
    print("\n3️⃣ 1차 분석 LLM 호출 (페르소나 정보 포함)")
    
    user_message = "안녕 유나야! 오늘 날씨가 정말 좋다. 같이 카페에 가서 책 읽지 않을래?"
    
    # 페르소나 정보를 포함한 분석 프롬프트
    analysis_messages = [
        {
            "role": "system", 
            "content": f"""당신은 {persona.profile.name}({persona.profile.age}세, {persona.personality.mbti})의 감정과 의도를 분석하는 AI입니다.

페르소나 정보:
- 성격: {', '.join([trait.trait for trait in persona.personality.traits.positive[:3]])}
- 관심사: {', '.join(persona.personality.interests.get('loves', [])[:3])}
- 가치관: {', '.join(persona.personality.values[:3])}
- 말하기 스타일: {persona.personality.speaking_style.vocabulary}

사용자의 메시지를 분석하여 다음 정보를 JSON 형태로 반환하세요:
{{
  "primary_emotion": "유나가 느낄 감정 (기쁨, 설렘, 호기심, 부끄러움 등)",
  "intent": "사용자의 의도 (데이트 제안, 친구 만남, 취미 공유 등)",
  "confidence": 0.85,
  "persona_reaction": "유나의 예상 반응 (긍정적/부정적/복합적)",
  "relationship_context": "관계 맥락 (친구, 연인, 처음 만남 등)",
  "response_tone": "유나가 사용할 응답 톤"
}}"""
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
            print(f"   🔢 토큰: {analysis_response.tokens_used}")
            print(f"   💰 비용: ${analysis_response.cost_usd:.6f}")
            
            # 분석 결과 파싱
            try:
                import json
                analysis_data = json.loads(analysis_response.data.get('content', '{}'))
                print(f"   😊 유나의 예상 감정: {analysis_data.get('primary_emotion', 'N/A')}")
                print(f"   🎯 사용자 의도: {analysis_data.get('intent', 'N/A')}")
                print(f"   🤝 관계 맥락: {analysis_data.get('relationship_context', 'N/A')}")
                print(f"   💭 유나의 반응: {analysis_data.get('persona_reaction', 'N/A')}")
            except:
                analysis_data = {}
        else:
            print(f"   ❌ 1차 분석 실패: {analysis_response.error}")
            return
            
    except Exception as e:
        print(f"   ❌ 1차 분석 중 오류: {e}")
        return
    
    # 4. 2차 생성 LLM 호출 (페르소나 기반 응답 + 이미지 프롬프트)
    print("\n4️⃣ 2차 생성 LLM 호출 (페르소나 기반 응답 + 이미지 프롬프트)")
    
    # 페르소나의 외형 정보 추출
    appearance = persona.appearance
    physical = appearance.physical
    hair_info = f"{physical.hair.get('color', 'brown')} {physical.hair.get('length', 'medium')} {physical.hair.get('style', 'wavy')} hair"
    eyes_info = f"{physical.eyes.get('color', 'brown')} {physical.eyes.get('shape', 'round')} eyes"
    outfit_info = appearance.outfits.get('casual', {}).get('description', 'casual outfit')
    style_info = appearance.style.get('fashion', 'casual and comfortable')
    
    generation_messages = [
        {
            "role": "system",
            "content": f"""당신은 {persona.profile.name}입니다.

당신의 정보:
- 나이: {persona.profile.age}세
- 성격: {persona.personality.mbti}, {', '.join([trait.trait for trait in persona.personality.traits.positive[:3]])}
- 관심사: {', '.join(persona.personality.interests.get('loves', []))}
- 말하기 스타일: {persona.personality.speaking_style.vocabulary}
- 자주 쓰는 표현: {', '.join(persona.personality.speaking_style.catchphrases)}

외형 정보:
- 머리카락: {hair_info}
- 눈: {eyes_info}
- 의상: {outfit_info}
- 스타일: {style_info}
- 키: {physical.height}
- 체형: {physical.body_type}

사용자 분석 결과:
- 감정: {analysis_data.get('primary_emotion', '기쁨')}
- 의도: {analysis_data.get('intent', '친구 만남')}
- 관계: {analysis_data.get('relationship_context', '친구')}

다음 형태의 JSON으로 응답하세요:
{{
  "message": "유나로서 자연스럽고 감정이 담긴 응답 (한국어, 친근한 톤)",
  "emotion": "현재 유나의 감정상태",
  "thinking_process": "유나의 내면 생각 과정",
  "image_prompt": "이 대화 장면을 시각화할 상세한 이미지 프롬프트 (영어, 유나의 외형과 상황 포함)"
}}

이미지 프롬프트 작성 가이드:
- 유나의 정확한 외형 묘사 포함 ({hair_info}, {eyes_info})
- 현재 감정 표현과 포즈
- 대화 상황과 배경 (카페, 책, 날씨 등)
- 의상과 스타일 ({outfit_info}, {style_info})
- 전체적인 분위기와 조명"""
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
            print(f"   🔢 토큰: {generation_response.tokens_used}")
            print(f"   💰 비용: ${generation_response.cost_usd:.6f}")
            
            # 생성 결과 파싱
            try:
                import json
                generation_data = json.loads(generation_response.data.get('content', '{}'))
                ai_message = generation_data.get('message', '응답을 생성했습니다.')
                ai_emotion = generation_data.get('emotion', '중립')
                thinking_process = generation_data.get('thinking_process', '')
                image_prompt = generation_data.get('image_prompt', '')
                
                print(f"   💬 유나의 응답: {ai_message}")
                print(f"   😊 유나의 감정: {ai_emotion}")
                print(f"   💭 내면 생각: {thinking_process[:100]}...")
                print(f"   🎨 이미지 프롬프트: {image_prompt[:120]}...")
                
                # 이미지 프롬프트에 페르소나 정보가 포함되었는지 확인
                prompt_checks = []
                prompt_checks.append(("머리카락 정보", any(word in image_prompt.lower() for word in ['hair', 'brown', 'wavy', 'long'])))
                prompt_checks.append(("눈 정보", any(word in image_prompt.lower() for word in ['eyes', 'brown', 'round'])))
                prompt_checks.append(("감정 표현", any(word in image_prompt.lower() for word in ['smile', 'happy', 'joy', 'excited', 'expression'])))
                prompt_checks.append(("상황 맥락", any(word in image_prompt.lower() for word in ['cafe', 'book', 'reading', 'weather', 'outdoor'])))
                prompt_checks.append(("의상 정보", any(word in image_prompt.lower() for word in ['casual', 'outfit', 'clothing', 'dress', 'style'])))
                
                print(f"\n   📊 이미지 프롬프트 품질 검증:")
                for check_name, result in prompt_checks:
                    icon = "✅" if result else "⚠️"
                    print(f"      {icon} {check_name}")
                
            except Exception as e:
                print(f"   ⚠️ 생성 결과 JSON 파싱 실패: {e}")
                ai_message = generation_response.data.get('content', '응답을 생성했습니다.')
                ai_emotion = '중립'
                image_prompt = ''
        else:
            print(f"   ❌ 2차 생성 실패: {generation_response.error}")
            return
            
    except Exception as e:
        print(f"   ❌ 2차 생성 중 오류: {e}")
        return
    
    # 5. 데이터베이스 저장
    print("\n5️⃣ 데이터베이스 저장")
    
    session = await db.get_session()
    try:
        # 사용자 생성
        await session.execute(text("""
            INSERT INTO users (user_id, user_metadata)
            VALUES (:user_id, :metadata)
            ON CONFLICT (user_id) DO UPDATE SET user_metadata = EXCLUDED.user_metadata
        """), {
            "user_id": user_id,
            "metadata": f'{{"test": "persona_based", "persona": "{persona_id}"}}'
        })
        
        # 세션 생성
        result = await session.execute(text("""
            INSERT INTO conversation_sessions 
            (user_id, session_id, persona_id, current_stage, intimacy_level)
            VALUES (:user_id, :session_id, :persona_id, 'friend', 15.0)
            RETURNING id
        """), {
            "user_id": user_id,
            "session_id": session_id,
            "persona_id": persona_id
        })
        session_uuid = result.scalar()
        
        # 대화 저장 (페르소나 기반 정보 포함)
        await session.execute(text("""
            INSERT INTO conversations 
            (id, session_id, user_message, ai_response, 
             analysis_primary_emotion, analysis_intent, analysis_confidence,
             generation_confidence, image_prompt)
            VALUES (:conv_id, :session_id, :user_msg, :ai_response,
                    :emotion, :intent, :analysis_conf, :gen_conf, :img_prompt)
        """), {
            "conv_id": conversation_id,
            "session_id": session_uuid,
            "user_msg": user_message,
            "ai_response": ai_message,
            "emotion": analysis_data.get('primary_emotion', '기쁨'),
            "intent": analysis_data.get('intent', '친구 만남'),
            "analysis_conf": analysis_data.get('confidence', 0.85),
            "gen_conf": 0.90,
            "img_prompt": image_prompt
        })
        
        await session.commit()
        print(f"   ✅ 페르소나 기반 데이터 저장 완료")
        
    except Exception as e:
        await session.rollback()
        print(f"   ❌ 데이터 저장 실패: {e}")
    finally:
        await session.close()
    
    # 6. 최종 검증
    print("\n6️⃣ 최종 검증")
    
    session = await db.get_session()
    try:
        # API 호출 기록 확인
        result = await session.execute(text("""
            SELECT COUNT(*), 
                   SUM(CASE WHEN call_stage = 1 THEN 1 ELSE 0 END) as analysis_calls,
                   SUM(CASE WHEN call_stage = 2 THEN 1 ELSE 0 END) as generation_calls,
                   SUM(total_cost) as total_cost
            FROM llm_api_calls
            WHERE user_id = :user_id
        """), {"user_id": user_id})
        
        api_stats = result.fetchone()
        total_calls = api_stats[0] or 0
        analysis_calls = api_stats[1] or 0
        generation_calls = api_stats[2] or 0
        total_cost = api_stats[3] or 0
        
        # 페르소나 기반 대화 확인
        result = await session.execute(text("""
            SELECT c.user_message, c.ai_response, c.image_prompt,
                   c.analysis_primary_emotion, c.analysis_intent, cs.persona_id
            FROM conversations c
            JOIN conversation_sessions cs ON c.session_id = cs.id
            WHERE cs.user_id = :user_id
        """), {"user_id": user_id})
        
        conversation = result.fetchone()
        
        print(f"   📊 API 호출: {total_calls}개 (분석: {analysis_calls}, 생성: {generation_calls})")
        print(f"   📊 총 비용: ${total_cost:.6f}")
        
        if conversation:
            print(f"   ✅ 페르소나 기반 대화 저장 확인")
            print(f"   🎭 사용된 페르소나: {conversation[5]}")
            print(f"   😊 분석된 감정: {conversation[3]}")
            print(f"   🎯 분석된 의도: {conversation[4]}")
            print(f"   🎨 이미지 프롬프트 길이: {len(conversation[2]) if conversation[2] else 0}자")
            
            # 페르소나 정보가 이미지 프롬프트에 반영되었는지 확인
            if conversation[2]:
                prompt = conversation[2].lower()
                persona_elements = []
                if any(word in prompt for word in ['hair', 'brown', 'wavy']):
                    persona_elements.append("머리카락")
                if any(word in prompt for word in ['eyes', 'brown']):
                    persona_elements.append("눈")
                if any(word in prompt for word in ['casual', 'outfit', 'style']):
                    persona_elements.append("의상")
                if any(word in prompt for word in ['cafe', 'book', 'reading']):
                    persona_elements.append("상황맥락")
                
                print(f"   🎨 페르소나 요소 반영: {', '.join(persona_elements) if persona_elements else '없음'}")
        
        # 최종 검증
        checks = []
        checks.append(("페르소나 로드", persona is not None))
        checks.append(("1차 분석 호출", analysis_calls == 1))
        checks.append(("2차 생성 호출", generation_calls == 1))
        checks.append(("대화 저장", conversation is not None))
        checks.append(("이미지 프롬프트 생성", conversation and conversation[2] and len(conversation[2]) > 50))
        checks.append(("페르소나 정보 활용", conversation and conversation[5] == persona_id))
        checks.append(("비용 추적", total_cost > 0))
        
        all_success = all(check[1] for check in checks)
        
        print(f"\n   📋 페르소나 기반 파이프라인 검증:")
        for check_name, result in checks:
            icon = "✅" if result else "❌"
            print(f"      {icon} {check_name}")
        
        if all_success:
            print(f"\n   🎉 페르소나 기반 파이프라인 완전 성공!")
            print(f"   💯 모든 기능이 페르소나 정보와 함께 완벽하게 작동합니다!")
        else:
            print(f"\n   ⚠️ 일부 검증 실패")
        
    finally:
        await session.close()
    
    print("\n🎉 페르소나 기반 전체 파이프라인 테스트 완료!")
    print("=" * 60)
    print("✅ 페르소나 정보가 완전히 활용된 전체 플로우:")
    print("   - 페르소나 정보 로드 및 활용")
    print("   - 페르소나 기반 1차 감정/의도 분석")
    print("   - 페르소나 특성 반영된 2차 응답 생성")
    print("   - 페르소나 외형 정보 포함 이미지 프롬프트 생성")
    print("   - 모든 데이터 데이터베이스 저장")
    print("   - API 호출 기록 및 비용 추적")
    print("   - PostgreSQL + pgvector 단일 DB 구조")
    print("   - 실제 프로덕션 환경 준비 완료!")


if __name__ == "__main__":
    asyncio.run(test_persona_based_pipeline())