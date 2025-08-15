#!/usr/bin/env python3
"""
main_response 오류 디버깅 스크립트
"""

import asyncio
import sys
import os
import uuid

# 경로 설정
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.llm.factory import LLMClientFactory
from app.schemas.llm_schemas import LLMConfig, LLMProvider, PersonaResponse


async def debug_openai():
    """OpenAI 테스트 및 디버깅"""
    
    print("🧪 OpenAI 디버깅 시작")
    
    config = LLMConfig(
        provider=LLMProvider.OPENAI,
        model_name="gpt-4o-mini",
        temperature=0.7,
        max_tokens=2000,
        cost_per_input_token=0.00000015,
        cost_per_output_token=0.0000006
    )
    
    client = LLMClientFactory.create_client(config)
    
    test_messages = [
        {
            "role": "system",
            "content": "당신은 유나라는 친근한 한국 여성입니다. 자연스럽게 대화하며 JSON 형식으로 응답합니다."
        },
        {
            "role": "user",
            "content": "안녕하세요! 간단히 인사해주세요."
        }
    ]
    
    persona_schema = PersonaResponse.model_json_schema()
    
    try:
        result = await client.call_llm(
            messages=test_messages,
            json_schema=persona_schema,
            call_stage=2,
            user_id="debug_user_openai",
            session_id="debug_session_openai"
        )
        
        print(f"✅ OpenAI 성공!")
        print(f"🔍 결과 타입: {type(result)}")
        print(f"🔍 결과 키들: {list(result.keys())}")
        
        # main_response 확인
        if 'main_response' in result:
            print(f"✅ main_response 존재: {result['main_response'][:50]}...")
        else:
            print(f"❌ main_response 없음!")
            print(f"📄 전체 응답: {result}")
        
        return result
            
    except Exception as e:
        print(f"❌ OpenAI 실패: {e}")
        return None


async def debug_gemini():
    """Gemini 테스트 및 디버깅"""
    
    print("\n🧪 Gemini 디버깅 시작")
    
    config = LLMConfig(
        provider=LLMProvider.GEMINI,
        model_name="gemini-2.5-flash",
        temperature=0.7,
        max_tokens=8000,
        cost_per_input_token=0.0000000375,
        cost_per_output_token=0.00000015
    )
    
    client = LLMClientFactory.create_client(config)
    
    test_messages = [
        {
            "role": "system",
            "content": "당신은 유나라는 친근한 한국 여성입니다. 자연스럽게 대화하며 JSON 형식으로 응답합니다."
        },
        {
            "role": "user",
            "content": "안녕하세요! 간단히 인사해주세요."
        }
    ]
    
    persona_schema = PersonaResponse.model_json_schema()
    
    try:
        result = await client.call_llm(
            messages=test_messages,
            json_schema=persona_schema,
            call_stage=2,
            user_id="debug_user_gemini",
            session_id="debug_session_gemini"
        )
        
        print(f"✅ Gemini 성공!")
        print(f"🔍 결과 타입: {type(result)}")
        print(f"🔍 결과 키들: {list(result.keys())}")
        
        # main_response 확인
        if 'main_response' in result:
            print(f"✅ main_response 존재: {result['main_response'][:50]}...")
        else:
            print(f"❌ main_response 없음!")
            print(f"📄 전체 응답: {result}")
        
        return result
            
    except Exception as e:
        print(f"❌ Gemini 실패: {e}")
        return None


async def debug_openrouter():
    """OpenRouter 테스트 및 디버깅"""
    
    print("\n🧪 OpenRouter 디버깅 시작")
    
    config = LLMConfig(
        provider=LLMProvider.OPENROUTER,
        model_name="openai/gpt-4o-mini",
        temperature=0.7,
        max_tokens=2000,
        cost_per_input_token=0.00000015,
        cost_per_output_token=0.0000006
    )
    
    client = LLMClientFactory.create_client(config)
    
    test_messages = [
        {
            "role": "system",
            "content": "당신은 유나라는 친근한 한국 여성입니다. 자연스럽게 대화하며 JSON 형식으로 응답합니다."
        },
        {
            "role": "user",
            "content": "안녕하세요! 간단히 인사해주세요."
        }
    ]
    
    persona_schema = PersonaResponse.model_json_schema()
    
    try:
        result = await client.call_llm(
            messages=test_messages,
            json_schema=persona_schema,
            call_stage=2,
            user_id="debug_user_openrouter",
            session_id="debug_session_openrouter"
        )
        
        print(f"✅ OpenRouter 성공!")
        print(f"🔍 결과 타입: {type(result)}")
        print(f"🔍 결과 키들: {list(result.keys())}")
        
        # main_response 확인
        if 'main_response' in result:
            print(f"✅ main_response 존재: {result['main_response'][:50]}...")
        else:
            print(f"❌ main_response 없음!")
            print(f"📄 전체 응답: {result}")
        
        return result
            
    except Exception as e:
        print(f"❌ OpenRouter 실패: {e}")
        return None


async def main():
    """메인 디버깅 함수"""
    
    print("🚀 main_response 오류 디버깅 시작")
    print("=" * 70)
    
    # 각 프로바이더 테스트
    openai_result = await debug_openai()
    gemini_result = await debug_gemini()
    openrouter_result = await debug_openrouter()
    
    print("\n" + "=" * 70)
    print("📊 디버깅 결과 요약")
    
    results = {
        "OpenAI": openai_result,
        "Gemini": gemini_result,
        "OpenRouter": openrouter_result
    }
    
    for provider, result in results.items():
        if result:
            has_main_response = 'main_response' in result
            print(f"🔸 {provider}: {'✅ main_response 있음' if has_main_response else '❌ main_response 없음'}")
        else:
            print(f"🔸 {provider}: ❌ 호출 실패")
    
    # 데이터베이스 확인
    print("\n📊 데이터베이스 저장 상태 확인")
    print("최근 API 호출을 확인하려면 다음 명령 실행:")
    print("psql -d personachat_dev -c \"SELECT provider, model_name, response_success, created_at FROM llm_api_calls ORDER BY created_at DESC LIMIT 5;\"")


if __name__ == "__main__":
    asyncio.run(main())