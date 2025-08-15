#!/usr/bin/env python3
"""
PersonaChat 프로바이더 테스트
- 현재 지원 프로바이더: OpenAI, Gemini, OpenRouter
"""

import asyncio
import json
import sys
import os
import uuid
from datetime import datetime

# 경로 설정
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.llm.factory import LLMClientFactory
from app.schemas.llm_schemas import LLMConfig, LLMProvider, PersonaResponse
from app.services.database_service import DatabaseService
from app.database.models import PostgreSQLDatabaseManager


class ComprehensiveProviderTester:
    """종합 프로바이더 테스트"""
    
    def __init__(self):
        self.db_service = DatabaseService()
        self.results = {}
        
    async def test_provider_structured_output(self, provider_name: str, model_name: str):
        """특정 프로바이더의 구조화된 출력 테스트"""
        
        print(f"\n{'='*60}")
        print(f"🧪 {provider_name.upper()} 프로바이더 테스트 시작")
        print(f"📱 모델: {model_name}")
        print(f"{'='*60}")
        
        # 테스트 설정
        if provider_name == "gemini":
            provider_enum = LLMProvider.GEMINI
            cost_input = 0.0000000375  # Gemini Flash
            cost_output = 0.00000015
        elif provider_name == "openrouter":
            provider_enum = LLMProvider.OPENROUTER
            cost_input = 0.00000015  # GPT-4o-mini via OpenRouter
            cost_output = 0.0000006
        else:
            print(f"❌ 지원하지 않는 프로바이더: {provider_name}")
            return None
        
        config = LLMConfig(
            provider=provider_enum,
            model_name=model_name,
            temperature=0.7,
            max_tokens=1000,
            cost_per_input_token=cost_input,
            cost_per_output_token=cost_output
        )
        
        try:
            # 클라이언트 생성
            client = LLMClientFactory.create_client(config)
            
            # 테스트 메시지
            test_messages = [
                {
                    "role": "system",
                    "content": "당신은 유나라는 친근한 한국 여성입니다. 사용자와 자연스럽게 대화하며 JSON 형식으로 응답합니다."
                },
                {
                    "role": "user", 
                    "content": "안녕하세요! 오늘 날씨가 정말 좋네요. 어떻게 지내세요?"
                }
            ]
            
            # JSON 스키마 (PersonaResponse 간소화)
            test_schema = PersonaResponse.model_json_schema()
            
            print(f"📋 JSON Schema Properties: {list(test_schema.get('properties', {}).keys())}")
            
            # 테스트 메타데이터
            test_user_id = f"test_user_{provider_name}"
            test_session_id = f"test_session_{provider_name}"
            test_conversation_id = str(uuid.uuid4())
            
            # LLM 호출
            print(f"🚀 {provider_name} API 호출 중...")
            start_time = datetime.now()
            
            result = await client.call_llm(
                messages=test_messages,
                json_schema=test_schema,
                call_stage=2,  # 2차 생성
                user_id=test_user_id,
                session_id=test_session_id,
                conversation_id=test_conversation_id
            )
            
            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds() * 1000
            
            print(f"⏱️ 처리 시간: {processing_time:.2f}ms")
            
            # 결과 분석
            test_result = {
                "provider": provider_name,
                "model": model_name,
                "success": False,
                "response_received": bool(result),
                "json_parsing_success": False,
                "required_fields_present": False,
                "tokens_used": result.get("tokens_used", 0),
                "cost": result.get("cost", 0.0),
                "processing_time_ms": processing_time,
                "errors": []
            }
            
            if result:
                test_result["success"] = True
                print(f"✅ 응답 수신 성공")
                
                # JSON 파싱 검증
                if "parsing_error" in result:
                    test_result["errors"].append(f"JSON 파싱 오류: {result['parsing_error']}")
                    print(f"❌ JSON 파싱 실패: {result['parsing_error']}")
                    print(f"📄 원본 응답: {result.get('content', 'N/A')[:200]}...")
                else:
                    test_result["json_parsing_success"] = True
                    print(f"✅ JSON 파싱 성공")
                    
                    # PersonaResponse 필수 필드 검증
                    required_fields = ["main_response", "response_tone", "emotional_state", "scene_context"]
                    missing_fields = []
                    
                    for field in required_fields:
                        if field not in result:
                            missing_fields.append(field)
                    
                    if missing_fields:
                        test_result["errors"].append(f"누락된 필수 필드: {missing_fields}")
                        print(f"❌ 누락된 필드: {missing_fields}")
                    else:
                        test_result["required_fields_present"] = True
                        print(f"✅ 모든 필수 필드 존재")
                        
                        # 응답 내용 출력
                        print(f"💬 AI 응답: {result.get('main_response', 'N/A')[:100]}...")
                        print(f"😊 감정 상태: {result.get('emotional_state', 'N/A')}")
                        print(f"🎭 응답 톤: {result.get('response_tone', 'N/A')}")
                
                # 토큰 및 비용 정보
                print(f"🔢 토큰 사용량: {result.get('tokens_used', 0)}")
                print(f"💰 비용: ${result.get('cost', 0.0):.6f}")
                
            else:
                test_result["errors"].append("응답 없음")
                print(f"❌ 응답 없음")
            
            # 데이터베이스 저장 검증
            print(f"🗄️ 데이터베이스 저장 검증 중...")
            await self.verify_database_storage(test_user_id, test_session_id, test_conversation_id, test_result)
            
            return test_result
            
        except Exception as e:
            error_result = {
                "provider": provider_name,
                "model": model_name,
                "success": False,
                "response_received": False,
                "json_parsing_success": False,
                "required_fields_present": False,
                "tokens_used": 0,
                "cost": 0.0,
                "processing_time_ms": 0,
                "errors": [str(e)]
            }
            print(f"❌ 테스트 실패: {e}")
            return error_result
    
    async def verify_database_storage(self, user_id: str, session_id: str, conversation_id: str, test_result: dict):
        """데이터베이스 저장 검증"""
        
        try:
            db_manager = PostgreSQLDatabaseManager()
            session = await db_manager.get_session()
            
            try:
                from sqlalchemy import text
                
                # LLM API 호출 기록 조회
                result = await session.execute(text("""
                    SELECT request_id, provider, model_name, input_tokens, output_tokens, 
                           total_cost, processing_time_ms, response_success
                    FROM llm_api_calls 
                    WHERE user_id = :user_id 
                      AND session_id = :session_id 
                      AND conversation_id = :conversation_id
                    ORDER BY created_at DESC
                    LIMIT 1
                """), {
                    "user_id": user_id,
                    "session_id": session_id, 
                    "conversation_id": conversation_id
                })
                
                record = result.fetchone()
                
                if record:
                    print(f"✅ 데이터베이스 저장 성공")
                    print(f"📊 저장된 데이터: provider={record[1]}, model={record[2]}")
                    print(f"🔢 토큰: input={record[3]}, output={record[4]}")
                    print(f"💰 비용: ${record[5]:.6f}")
                    print(f"⏱️ 처리시간: {record[6]}ms")
                    print(f"✅ 성공 여부: {record[7]}")
                    
                    test_result["database_storage_success"] = True
                    
                    # 비용 계산 검증
                    expected_cost = test_result.get("cost", 0.0)
                    actual_cost = float(record[5])
                    cost_diff = abs(expected_cost - actual_cost)
                    
                    if cost_diff < 0.000001:  # 정밀도 고려
                        print(f"✅ 비용 계산 정확")
                        test_result["cost_calculation_accurate"] = True
                    else:
                        print(f"⚠️ 비용 계산 불일치: 예상=${expected_cost:.6f}, 실제=${actual_cost:.6f}")
                        test_result["cost_calculation_accurate"] = False
                        test_result["errors"].append(f"비용 불일치: 예상=${expected_cost:.6f}, 실제=${actual_cost:.6f}")
                        
                else:
                    print(f"❌ 데이터베이스에 저장된 기록 없음")
                    test_result["database_storage_success"] = False
                    test_result["errors"].append("데이터베이스 저장 실패")
                
            finally:
                await session.close()
                
        except Exception as e:
            print(f"❌ 데이터베이스 검증 실패: {e}")
            test_result["database_storage_success"] = False
            test_result["errors"].append(f"DB 검증 오류: {str(e)}")
    
    async def run_comprehensive_test(self):
        """모든 프로바이더 종합 테스트"""
        
        print("🚀 PersonaChat 프로바이더 종합 테스트 시작")
        print("=" * 80)
        
        # 테스트할 프로바이더들
        test_providers = [
            ("gemini", "gemini-2.5-flash"),
            ("openrouter", "openai/gpt-4o-mini")
        ]
        
        all_results = []
        
        for provider_name, model_name in test_providers:
            try:
                result = await self.test_provider_structured_output(provider_name, model_name)
                if result:
                    all_results.append(result)
                    self.results[provider_name] = result
                    
            except Exception as e:
                print(f"❌ {provider_name} 테스트 중 예외 발생: {e}")
                error_result = {
                    "provider": provider_name,
                    "model": model_name,
                    "success": False,
                    "errors": [f"테스트 실행 오류: {str(e)}"]
                }
                all_results.append(error_result)
                self.results[provider_name] = error_result
        
        # 종합 결과 리포트
        print(f"\n{'='*80}")
        print(f"📊 종합 테스트 결과 리포트")
        print(f"{'='*80}")
        
        success_count = 0
        total_tokens = 0
        total_cost = 0.0
        
        for result in all_results:
            provider = result["provider"]
            success = result["success"]
            json_parsing = result.get("json_parsing_success", False)
            required_fields = result.get("required_fields_present", False)
            db_storage = result.get("database_storage_success", False)
            cost_accurate = result.get("cost_calculation_accurate", False)
            
            print(f"\n🔸 {provider.upper()}:")
            print(f"  ✅ 기본 응답: {'성공' if success else '실패'}")
            print(f"  🔧 JSON 파싱: {'성공' if json_parsing else '실패'}")
            print(f"  📋 필수 필드: {'완료' if required_fields else '누락'}")
            print(f"  🗄️ DB 저장: {'성공' if db_storage else '실패'}")
            print(f"  💰 비용 계산: {'정확' if cost_accurate else '부정확'}")
            print(f"  🔢 토큰: {result.get('tokens_used', 0)}")
            print(f"  💵 비용: ${result.get('cost', 0.0):.6f}")
            
            if result.get("errors"):
                print(f"  ❌ 오류: {', '.join(result['errors'])}")
            
            if success and json_parsing and required_fields and db_storage and cost_accurate:
                success_count += 1
                
            total_tokens += result.get("tokens_used", 0)
            total_cost += result.get("cost", 0.0)
        
        print(f"\n{'='*50}")
        print(f"📈 전체 통계:")
        print(f"  🎯 완전 성공: {success_count}/{len(all_results)} 프로바이더")
        print(f"  🔢 총 토큰 사용: {total_tokens}")
        print(f"  💰 총 비용: ${total_cost:.6f}")
        print(f"{'='*50}")
        
        # 성공률 계산
        success_rate = (success_count / len(all_results)) * 100
        
        if success_rate >= 100:
            print(f"🎉 모든 프로바이더 테스트 완료! 성공률: {success_rate:.1f}%")
        elif success_rate >= 50:
            print(f"⚠️ 부분적 성공. 성공률: {success_rate:.1f}%")
        else:
            print(f"❌ 테스트 대부분 실패. 성공률: {success_rate:.1f}%")
        
        return all_results


async def main():
    """메인 실행 함수"""
    tester = ComprehensiveProviderTester()
    results = await tester.run_comprehensive_test()
    
    # 결과를 JSON 파일로 저장
    with open("test_results_comprehensive.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 상세 결과가 test_results_comprehensive.json에 저장되었습니다.")


if __name__ == "__main__":
    asyncio.run(main())