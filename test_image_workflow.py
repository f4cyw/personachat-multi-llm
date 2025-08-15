#!/usr/bin/env python3
"""
전체 이미지 생성 워크플로우 통합 테스트
"""
import asyncio
import json
import aiohttp
import sys
import os

# 프로젝트 루트를 Python 경로에 추가
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_chat_with_image_generation():
    """이미지 생성 활성화된 채팅 테스트"""
    
    # 테스트 데이터
    test_request = {
        "user_id": "test_user_123",
        "session_id": "test_session_456", 
        "user_message": "오늘 날씨가 정말 좋네요! 공원에서 피크닉을 즐기고 있어요.",
        "persona_id": "yuna",
        "llm_provider": "gemini",
        "temperature": 0.7,
        "image_generation_enabled": True  # ✅ 이미지 생성 활성화
    }
    
    print("🚀 이미지 생성 워크플로우 테스트 시작")
    print(f"📝 요청 데이터: {json.dumps(test_request, ensure_ascii=False, indent=2)}")
    
    try:
        async with aiohttp.ClientSession() as session:
            # API 호출
            async with session.post(
                "http://localhost:8001/api/v1/chat/send",
                json=test_request,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                print(f"📊 응답 상태 코드: {response.status}")
                
                if response.status == 200:
                    result = await response.json()
                    print("✅ API 호출 성공!")
                    
                    if result.get("success"):
                        data = result.get("data", {})
                        
                        # 기본 응답 정보
                        print(f"🤖 AI 응답: {data.get('ai_response', '')[:100]}...")
                        print(f"😊 감정 상태: {data.get('ai_emotion', 'unknown')}")
                        print(f"🖼️ 이미지 프롬프트: {data.get('image_prompt', 'None')[:100]}...")
                        print(f"💰 총 비용: ${data.get('total_cost', 0):.6f}")
                        
                        # 이미지 생성 결과 확인
                        if data.get('image_file_path'):
                            print("\n🎨 이미지 생성 성공!")
                            print(f"📁 파일 경로: {data.get('image_file_path')}")
                            print(f"🔗 이미지 URL: {data.get('image_url', 'N/A')}")
                            print(f"🏭 제공업체: {data.get('image_provider', 'N/A')}")
                            
                            # 이미지 파일 존재 확인
                            file_path = data.get('image_file_path')
                            if file_path and os.path.exists(file_path):
                                file_size = os.path.getsize(file_path)
                                print(f"✅ 이미지 파일 확인됨: {file_size} bytes")
                            else:
                                print(f"❌ 이미지 파일을 찾을 수 없음: {file_path}")
                            
                            # API 엔드포인트 테스트
                            if file_path:
                                # generated_images/user123/filename.jpg -> user123/filename.jpg
                                # 또는 ./generated_images/user123/filename.jpg -> user123/filename.jpg
                                relative_path = file_path.replace('./generated_images/', '').replace('generated_images/', '')
                                if '/' in relative_path:
                                    user_id, filename = relative_path.split('/', 1)
                                    image_url = f"http://localhost:8001/api/v1/generated_images/{user_id}/{filename}"
                                    
                                    print(f"🔗 API 이미지 URL: {image_url}")
                                    
                                    # 이미지 서빙 엔드포인트 테스트
                                    async with session.get(image_url) as img_response:
                                        if img_response.status == 200:
                                            content_type = img_response.headers.get('Content-Type', '')
                                            content_length = img_response.headers.get('Content-Length', '0')
                                            print(f"✅ 이미지 서빙 성공! Content-Type: {content_type}, Size: {content_length} bytes")
                                        else:
                                            print(f"❌ 이미지 서빙 실패: {img_response.status}")
                        else:
                            print("🚫 이미지 생성되지 않음")
                            
                    else:
                        print(f"❌ API 응답 실패: {result.get('error', 'Unknown error')}")
                        
                else:
                    error_text = await response.text()
                    print(f"❌ HTTP 오류: {response.status}")
                    print(f"오류 내용: {error_text}")
                    
    except Exception as e:
        print(f"❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()

async def test_chat_without_image_generation():
    """이미지 생성 비활성화된 채팅 테스트"""
    
    test_request = {
        "user_id": "test_user_123",
        "session_id": "test_session_456", 
        "user_message": "안녕하세요! 오늘 기분이 어떠세요?",
        "persona_id": "yuna",
        "llm_provider": "gemini",
        "temperature": 0.7,
        "image_generation_enabled": False  # ❌ 이미지 생성 비활성화
    }
    
    print("\n🚀 이미지 생성 비활성화 테스트 시작")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "http://localhost:8001/api/v1/chat/send",
                json=test_request,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                print(f"📊 응답 상태 코드: {response.status}")
                
                if response.status == 200:
                    result = await response.json()
                    
                    if result.get("success"):
                        data = result.get("data", {})
                        print("✅ API 호출 성공!")
                        print(f"🤖 AI 응답: {data.get('ai_response', '')[:100]}...")
                        print(f"💰 총 비용: ${data.get('total_cost', 0):.6f}")
                        
                        # 이미지 생성이 비활성화되었는지 확인
                        if not data.get('image_file_path'):
                            print("✅ 이미지 생성이 올바르게 비활성화됨")
                        else:
                            print("⚠️ 이미지 생성이 비활성화되었음에도 이미지가 생성됨")
                    else:
                        print(f"❌ API 응답 실패: {result.get('error')}")
                        
    except Exception as e:
        print(f"❌ 테스트 실패: {e}")

async def main():
    """메인 테스트 함수"""
    print("=" * 60)
    print("🧪 PersonaChat 이미지 생성 워크플로우 통합 테스트")
    print("=" * 60)
    
    # 1. 이미지 생성 활성화 테스트
    await test_chat_with_image_generation()
    
    # 잠시 대기
    await asyncio.sleep(2)
    
    # 2. 이미지 생성 비활성화 테스트  
    await test_chat_without_image_generation()
    
    print("\n" + "=" * 60)
    print("✅ 통합 테스트 완료!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())