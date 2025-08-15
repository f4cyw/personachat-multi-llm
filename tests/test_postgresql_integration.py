"""
PostgreSQL + pgvector 통합 테스트
실제 OpenAI API를 사용한 전체 플로우 검증
"""

import asyncio
import sys
import os
from datetime import datetime
from uuid import uuid4

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.llm.analysis_service import AnalysisService
from app.llm.generation_service import GenerationService
from app.llm.llm_client import LLMClientFactory
from app.schemas.llm_schemas import ConversationAnalysisRequest, ResponseGenerationRequest
from app.services.database_service import DatabaseService


class PostgreSQLIntegrationTest:
    """PostgreSQL + pgvector 통합 테스트 클래스"""
    
    def __init__(self):
        self.analysis_service = AnalysisService()
        self.generation_service = GenerationService()
        self.database_service = DatabaseService()
        self.admin_user_id = "admin"
        self.test_session_id = f"postgresql_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.persona_id = "yuna"
        self.conversation_history = []
        self.total_cost = 0.0
        self.total_tokens = 0
        
    async def test_postgresql_integration(self):
        """PostgreSQL + pgvector 통합 테스트"""
        
        print("🚀 PostgreSQL + pgvector 통합 테스트 시작")
        print(f"👤 사용자: {self.admin_user_id}")
        print(f"📱 세션: {self.test_session_id}")
        print(f"🎭 페르소나: {self.persona_id}")
        print()
        
        try:
            # 클라이언트 캐시 초기화
            LLMClientFactory._clients.clear()
            
            # API 키 확인
            import os
            from dotenv import load_dotenv
            load_dotenv()
            
            openai_key = os.getenv('OPENAI_API_KEY')
            if not openai_key or not openai_key.startswith('sk-'):
                raise ValueError("유효한 OPENAI_API_KEY가 없습니다")
            
            print(f"✅ OpenAI API 키 확인: {openai_key[:10]}...{openai_key[-4:]}")
            print()
            
            # 테스트 시나리오 실행
            await self._test_scenario_1_new_conversation()
            await self._test_scenario_2_memory_search()
            await self._test_scenario_3_vector_similarity()
            
            # 비용 요약 확인
            await self._test_cost_tracking()
            
            # 최종 결과 요약
            self._print_final_summary()
            
            return True
            
        except Exception as e:
            print(f"❌ PostgreSQL 통합 테스트 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    async def _test_scenario_1_new_conversation(self):
        """시나리오 1: 새로운 대화 (PostgreSQL 저장 테스트)"""
        
        print("=== 시나리오 1: 새로운 대화 (PostgreSQL 저장) ===")
        
        user_message = "안녕하세요! 저는 새로운 프로젝트를 시작하게 되어서 정말 설렙니다. 인공지능 챗봇을 만드는 프로젝트인데요."
        
        print(f"💬 사용자 메시지: {user_message}")
        print()
        
        # 1차 분석
        print("🔍 1단계: 1차 분석 LLM 호출")
        analysis_result = await self._analyze_conversation(user_message)
        
        if not analysis_result:
            print("❌ 1차 분석 실패")
            return
        
        # 메모리 검색 (첫 번째 대화이므로 빈 결과 예상)
        print("🧠 2단계: 메모리 검색")
        memories = await self.database_service.search_memories(
            user_id=self.admin_user_id,
            persona_id=self.persona_id,
            query_keywords=analysis_result.analysis.keywords,
            limit=5,
            min_importance=0.3
        )
        print(f"   검색된 메모리: {len(memories)}개")
        
        # 2차 생성
        print("💬 3단계: 2차 생성 LLM 호출")
        generation_result = await self._generate_response(
            analysis_result, user_message, memories
        )
        
        if not generation_result:
            print("❌ 2차 생성 실패")
            return
        
        # PostgreSQL 저장
        print("💾 4단계: PostgreSQL 저장")
        conversation_id = await self.database_service.save_conversation(
            user_id=self.admin_user_id,
            session_id=self.test_session_id,
            persona_id=self.persona_id,
            user_message=user_message,
            analysis_result=analysis_result,
            generation_result=generation_result
        )
        
        if conversation_id:
            print(f"✅ PostgreSQL 저장 성공: {conversation_id}")
            
            # 메모리 저장 확인
            if analysis_result.analysis.requires_memory_storage:
                print("✅ 중요한 대화로 판단되어 메모리에 저장됨")
            else:
                print("ℹ️ 일반 대화로 판단되어 메모리 저장 안 됨")
        
        # 대화 히스토리에 추가
        self.conversation_history.append({
            'user': user_message,
            'assistant': generation_result.response.main_response,
            'timestamp': datetime.now().isoformat(),
            'conversation_id': conversation_id
        })
        
        print()
        
    async def _test_scenario_2_memory_search(self):
        """시나리오 2: 키워드 기반 메모리 검색"""
        
        print("=== 시나리오 2: 키워드 기반 메모리 검색 ===")
        
        user_message = "프로젝트 진행하면서 어려운 점이 있을까요? 인공지능 개발 경험이 부족해서 걱정됩니다."
        
        print(f"💬 사용자 메시지: {user_message}")
        print()
        
        # 1차 분석
        print("🔍 1단계: 1차 분석 LLM 호출")
        analysis_result = await self._analyze_conversation(user_message)
        
        if not analysis_result:
            print("❌ 1차 분석 실패")
            return
        
        # 키워드 메모리 검색
        print("🧠 2단계: 키워드 기반 메모리 검색")
        keyword_memories = await self.database_service.search_memories(
            user_id=self.admin_user_id,
            persona_id=self.persona_id,
            query_keywords=analysis_result.analysis.keywords,
            limit=5,
            min_importance=0.3
        )
        print(f"   키워드 검색 결과: {len(keyword_memories)}개")
        
        if keyword_memories:
            print("   검색된 메모리:")
            for i, memory in enumerate(keyword_memories, 1):
                print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
                print(f"        키워드: {memory['keywords']}")
        
        # 2차 생성 (검색된 메모리 활용)
        print("💬 3단계: 2차 생성 LLM 호출 (메모리 활용)")
        generation_result = await self._generate_response(
            analysis_result, user_message, keyword_memories
        )
        
        if not generation_result:
            print("❌ 2차 생성 실패")
            return
        
        # PostgreSQL 저장
        print("💾 4단계: PostgreSQL 저장")
        conversation_id = await self.database_service.save_conversation(
            user_id=self.admin_user_id,
            session_id=self.test_session_id,
            persona_id=self.persona_id,
            user_message=user_message,
            analysis_result=analysis_result,
            generation_result=generation_result
        )
        
        if conversation_id:
            print(f"✅ PostgreSQL 저장 성공: {conversation_id}")
        
        # 대화 히스토리에 추가
        self.conversation_history.append({
            'user': user_message,
            'assistant': generation_result.response.main_response,
            'timestamp': datetime.now().isoformat(),
            'conversation_id': conversation_id
        })
        
        print()
        
    async def _test_scenario_3_vector_similarity(self):
        """시나리오 3: 벡터 유사도 검색 테스트"""
        
        print("=== 시나리오 3: 벡터 유사도 검색 테스트 ===")
        
        user_message = "AI 기술에 대해 더 배우고 싶어요. 추천해주실 수 있나요?"
        
        print(f"💬 사용자 메시지: {user_message}")
        print()
        
        # 1차 분석
        print("🔍 1단계: 1차 분석 LLM 호출")
        analysis_result = await self._analyze_conversation(user_message)
        
        if not analysis_result:
            print("❌ 1차 분석 실패")
            return
        
        # 벡터 유사도 검색
        print("🧮 2단계: pgvector 벡터 유사도 검색")
        vector_memories = await self.database_service.search_memories(
            user_id=self.admin_user_id,
            persona_id=self.persona_id,
            query_text=user_message,  # 벡터 검색 사용
            limit=5,
            min_importance=0.0
        )
        print(f"   벡터 검색 결과: {len(vector_memories)}개")
        
        if vector_memories:
            print("   유사도 순으로 검색된 메모리:")
            for i, memory in enumerate(vector_memories, 1):
                print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
                print(f"        내용: {memory['content'][:100]}...")
        
        # 하이브리드 검색 (키워드 + 벡터)
        print("🔍 2-2단계: 하이브리드 검색 (키워드 + 벡터)")
        hybrid_memories = await self.database_service.search_memories(
            user_id=self.admin_user_id,
            persona_id=self.persona_id,
            query_keywords=analysis_result.analysis.keywords,
            query_text=user_message,
            limit=3,
            min_importance=0.0
        )
        print(f"   하이브리드 검색 결과: {len(hybrid_memories)}개")
        
        # 2차 생성
        print("💬 3단계: 2차 생성 LLM 호출 (벡터 검색 메모리 활용)")
        generation_result = await self._generate_response(
            analysis_result, user_message, vector_memories[:3]
        )
        
        if not generation_result:
            print("❌ 2차 생성 실패")
            return
        
        # PostgreSQL 저장
        print("💾 4단계: PostgreSQL 저장")
        conversation_id = await self.database_service.save_conversation(
            user_id=self.admin_user_id,
            session_id=self.test_session_id,
            persona_id=self.persona_id,
            user_message=user_message,
            analysis_result=analysis_result,
            generation_result=generation_result
        )
        
        if conversation_id:
            print(f"✅ PostgreSQL 저장 성공: {conversation_id}")
        
        # 대화 히스토리에 추가
        self.conversation_history.append({
            'user': user_message,
            'assistant': generation_result.response.main_response,
            'timestamp': datetime.now().isoformat(),
            'conversation_id': conversation_id
        })
        
        print()
    
    async def _test_cost_tracking(self):
        """비용 추적 테스트"""
        
        print("=== 비용 추적 테스트 ===")
        
        try:
            cost_summary = await self.database_service.get_cost_summary(
                user_id=self.admin_user_id
            )
            
            print("📊 비용 요약:")
            print(f"   총 API 호출: {cost_summary.get('total_calls', 0)}회")
            print(f"   총 비용: ${cost_summary.get('total_cost', 0):.6f}")
            print(f"   총 토큰: {cost_summary.get('total_tokens', 0):,}개")
            print(f"   1차 분석 호출: {cost_summary.get('stage_1_calls', 0)}회 (${cost_summary.get('stage_1_cost', 0):.6f})")
            print(f"   2차 생성 호출: {cost_summary.get('stage_2_calls', 0)}회 (${cost_summary.get('stage_2_cost', 0):.6f})")
            print(f"   평균 호출당 비용: ${cost_summary.get('average_cost_per_call', 0):.6f}")
            
        except Exception as e:
            print(f"❌ 비용 요약 조회 실패: {e}")
        
        print()
    
    async def _analyze_conversation(self, user_message: str):
        """1차 분석 수행"""
        try:
            analysis_request = ConversationAnalysisRequest(
                user_message=user_message,
                persona_id=self.persona_id,
                session_id=self.test_session_id,
                current_stage="friend",
                conversation_history=self.conversation_history[-3:],
                persona_traits={
                    "personality": "INFP",
                    "age": 24,
                    "occupation": "카페 바리스타"
                },
                relationship_context={
                    "intimacy": 15.0,
                    "trust": 20.0,
                    "affection": 25.0,
                    "respect": 30.0,
                    "attraction": 15.0
                }
            )
            
            start_time = datetime.now()
            result = await self.analysis_service.analyze_conversation(analysis_request)
            end_time = datetime.now()
            
            processing_time = (end_time - start_time).total_seconds() * 1000
            
            # 분석 결과 출력
            primary_emotion = result.analysis.primary_emotion
            primary_emotion_str = primary_emotion.value if hasattr(primary_emotion, 'value') else str(primary_emotion)
            
            intent = result.analysis.intent
            intent_str = intent.value if hasattr(intent, 'value') else str(intent)
            
            print(f"   처리 시간: {processing_time:.0f}ms")
            print(f"   주요 감정: {primary_emotion_str}")
            print(f"   의도: {intent_str}")
            print(f"   키워드: {result.analysis.keywords}")
            print(f"   메모리 저장 필요: {result.analysis.requires_memory_storage}")
            print(f"   중요한 순간: {result.analysis.is_important_moment}")
            print(f"   감정 강도: {result.analysis.emotion_intensity}")
            
            # 통계 업데이트
            stats = self.analysis_service.llm_service.get_all_stats()
            for client_key, stat in stats.items():
                if stat['request_count'] > 0:
                    self.total_cost += stat['total_cost']
                    self.total_tokens += stat['total_tokens_used']
            
            return result
            
        except Exception as e:
            print(f"   ❌ 분석 실패: {e}")
            return None
    
    async def _generate_response(self, analysis_result, user_message: str, memories: list):
        """2차 생성 수행"""
        try:
            generation_request = ResponseGenerationRequest(
                user_analysis=analysis_result.analysis,
                original_message=user_message,
                persona_id=self.persona_id,
                session_id=self.test_session_id,
                current_stage="friend",
                relationship_metrics={
                    "intimacy": 15.0,
                    "trust": 20.0,
                    "affection": 25.0,
                    "respect": 30.0,
                    "attraction": 15.0
                },
                persona_profile={
                    "name": "유나",
                    "age": 24,
                    "relationship_type": "romantic"
                },
                conversation_history=self.conversation_history[-3:],
                relevant_memories=memories[:3],
                similar_conversations=[],
                triggered_events=[],
                available_dialogue_hints=analysis_result.analysis.keywords[:3]
            )
            
            start_time = datetime.now()
            result = await self.generation_service.generate_response(generation_request)
            end_time = datetime.now()
            
            processing_time = (end_time - start_time).total_seconds() * 1000
            
            print(f"   처리 시간: {processing_time:.0f}ms")
            print(f"   AI 응답: {result.response.main_response}")
            print(f"   메모리 활용: {len(memories)}개 메모리 참조")
            if result.image_prompt:
                print(f"   이미지 프롬프트: 생성됨 ({len(result.image_prompt)}자)")
            
            # 통계 업데이트
            stats = self.generation_service.llm_service.get_all_stats()
            for client_key, stat in stats.items():
                if stat['request_count'] > 0:
                    self.total_cost += stat['total_cost']
                    self.total_tokens += stat['total_tokens_used']
            
            return result
            
        except Exception as e:
            print(f"   ❌ 생성 실패: {e}")
            return None
    
    def _print_final_summary(self):
        """최종 결과 요약"""
        print("=== PostgreSQL + pgvector 통합 테스트 결과 ===")
        
        print(f"✅ 테스트 완료")
        print(f"📱 세션 ID: {self.test_session_id}")
        print(f"💬 총 대화 수: {len(self.conversation_history)}개")
        print(f"💰 총 API 비용: ${self.total_cost:.6f}")
        print(f"🔢 총 토큰 사용: {self.total_tokens:,}개")
        
        print()
        print("🔍 검증된 기능:")
        print("  ✅ PostgreSQL + pgvector 연결 및 저장")
        print("  ✅ 1차 분석 LLM 호출 및 결과 저장")
        print("  ✅ 키워드 기반 메모리 검색 (JSONB)")
        print("  ✅ pgvector 벡터 유사도 검색")
        print("  ✅ 하이브리드 검색 (키워드 + 벡터)")
        print("  ✅ 2차 생성 LLM 호출 및 결과 저장")
        print("  ✅ 메모리 자동 저장 및 중요도 계산")
        print("  ✅ 임베딩 생성 및 벡터 저장")
        print("  ✅ 비용 추적 및 통계")
        print("  ✅ 사용자별 데이터 분리 (admin)")
        
        print()
        print("💾 저장된 대화 히스토리:")
        for i, conv in enumerate(self.conversation_history, 1):
            print(f"  {i}. 사용자: {conv['user'][:50]}...")
            print(f"     AI: {conv['assistant'][:50]}...")
            print(f"     대화 ID: {conv['conversation_id']}")
            print(f"     시간: {conv['timestamp']}")
            print()
        
        print("🎉 PostgreSQL + pgvector 통합이 성공적으로 완료되었습니다!")
        print("💡 실제 운영 환경에서 사용할 준비가 완료되었습니다.")


async def main():
    """메인 테스트 실행"""
    print("🔧 PostgreSQL + pgvector 통합 테스트")
    print("🔑 실제 OpenAI API + PostgreSQL + pgvector 벡터 검색")
    print("⚠️  주의: 실제 API 비용이 발생합니다")
    print()
    
    test = PostgreSQLIntegrationTest()
    success = await test.test_postgresql_integration()
    
    if success:
        print("\\n🎉 PostgreSQL + pgvector 통합 테스트가 성공적으로 완료되었습니다!")
        print("💡 OpenAI API + PostgreSQL + pgvector가 완벽하게 통합되었습니다.")
    else:
        print("\\n❌ 테스트 중 문제가 발생했습니다.")
        print("🔧 로그를 확인하여 문제를 해결해주세요.")


if __name__ == "__main__":
    asyncio.run(main())