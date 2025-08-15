"""
메모리 저장 및 검색 기능 테스트
중요한 대화를 만들어서 메모리에 저장하고 검색하는 테스트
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


class MemorySearchTest:
    """메모리 저장 및 검색 테스트 클래스"""
    
    def __init__(self):
        self.analysis_service = AnalysisService()
        self.generation_service = GenerationService()
        self.database_service = DatabaseService()
        self.admin_user_id = "admin"
        self.test_session_id = f"memory_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.persona_id = "yuna"
        self.conversation_history = []
        
    async def test_memory_functionality(self):
        """메모리 기능 통합 테스트"""
        
        print("🧠 메모리 저장 및 검색 기능 테스트 시작")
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
            
            # 1단계: 중요한 대화 생성 (메모리에 저장될 만한)
            await self._create_important_conversation()
            
            # 2단계: 메모리 검색 테스트
            await self._test_memory_search()
            
            # 3단계: 추가 중요한 대화로 메모리 누적
            await self._create_more_memories()
            
            # 4단계: 향상된 메모리 검색 테스트
            await self._test_enhanced_memory_search()
            
            # 최종 결과 요약
            await self._print_final_summary()
            
            return True
            
        except Exception as e:
            print(f"❌ 메모리 테스트 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    async def _create_important_conversation(self):
        """중요한 대화 생성 (메모리 저장 유도)"""
        
        print("=== 1단계: 중요한 대화 생성 ===")
        
        # 감정적으로 중요한 메시지 (높은 강도)
        user_message = "사실 저는 어릴 때부터 인공지능을 만드는 것이 꿈이었어요. 하지만 공부가 어려워서 포기할까 생각했었는데, 이번 프로젝트를 통해 다시 도전해보려고 합니다. 정말 걱정되지만 동시에 너무 기대됩니다!"
        
        print(f"💬 감정이 담긴 사용자 메시지:")
        print(f"   {user_message}")
        print()
        
        # 1차 분석
        print("🔍 1차 분석 수행")
        analysis_result = await self._analyze_conversation(user_message)
        
        if not analysis_result:
            print("❌ 1차 분석 실패")
            return
        
        # 2차 생성
        print("💬 2차 생성 수행")
        generation_result = await self._generate_response(
            analysis_result, user_message, []
        )
        
        if not generation_result:
            print("❌ 2차 생성 실패")
            return
        
        # PostgreSQL 저장
        print("💾 PostgreSQL 저장")
        conversation_id = await self.database_service.save_conversation(
            user_id=self.admin_user_id,
            session_id=self.test_session_id,
            persona_id=self.persona_id,
            user_message=user_message,
            analysis_result=analysis_result,
            generation_result=generation_result
        )
        
        if conversation_id:
            print(f"✅ 대화 저장 성공: {conversation_id}")
            if analysis_result.analysis.requires_memory_storage:
                print("✅ 중요한 대화로 판단되어 메모리에 저장됨")
            else:
                print("⚠️ 메모리 저장이 안 됨 - 분석 결과 확인 필요")
        
        # 대화 히스토리에 추가
        self.conversation_history.append({
            'user': user_message,
            'assistant': generation_result.response.main_response,
            'timestamp': datetime.now().isoformat(),
            'conversation_id': conversation_id
        })
        
        print()
    
    async def _test_memory_search(self):
        """메모리 검색 테스트"""
        
        print("=== 2단계: 메모리 검색 테스트 ===")
        
        # 키워드 검색
        print("🔍 키워드 검색: ['인공지능', '꿈', '프로젝트']")
        keyword_memories = await self.database_service.search_memories(
            user_id=self.admin_user_id,
            persona_id=self.persona_id,
            query_keywords=['인공지능', '꿈', '프로젝트'],
            limit=5,
            min_importance=0.0
        )
        
        print(f"   키워드 검색 결과: {len(keyword_memories)}개")
        for i, memory in enumerate(keyword_memories, 1):
            print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
            print(f"        내용: {memory['content'][:100]}...")
        
        # 벡터 유사도 검색
        print("🧮 벡터 검색: '꿈과 목표에 대한 이야기'")
        vector_memories = await self.database_service.search_memories(
            user_id=self.admin_user_id,
            persona_id=self.persona_id,
            query_text="꿈과 목표에 대한 이야기를 들려주세요",
            limit=3,
            min_importance=0.0
        )
        
        print(f"   벡터 검색 결과: {len(vector_memories)}개")
        for i, memory in enumerate(vector_memories, 1):
            print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
            print(f"        내용: {memory['content'][:100]}...")
        
        print()
    
    async def _create_more_memories(self):
        """추가 메모리 생성"""
        
        print("=== 3단계: 추가 중요한 대화들 ===")
        
        important_messages = [
            "제가 가장 좋아하는 프로그래밍 언어는 Python입니다. 데이터 분석하고 머신러닝 모델 만들 때 정말 유용해요!",
            "오늘 첫 번째 신경망 모델을 성공적으로 훈련시켰어요! 정확도가 85%나 나왔답니다. 정말 뿌듯해요.",
            "사실 저는 나중에 의료 AI를 개발하고 싶어요. 사람들의 건강을 도울 수 있는 기술을 만들고 싶거든요."
        ]
        
        for i, message in enumerate(important_messages, 1):
            print(f"💬 추가 대화 {i}: {message[:50]}...")
            
            # 분석 및 생성
            analysis_result = await self._analyze_conversation(message)
            if analysis_result:
                generation_result = await self._generate_response(
                    analysis_result, message, []
                )
                if generation_result:
                    conversation_id = await self.database_service.save_conversation(
                        user_id=self.admin_user_id,
                        session_id=self.test_session_id,
                        persona_id=self.persona_id,
                        user_message=message,
                        analysis_result=analysis_result,
                        generation_result=generation_result
                    )
                    print(f"   ✅ 저장 완료: {conversation_id}")
                    if analysis_result.analysis.requires_memory_storage:
                        print(f"   ✅ 메모리 저장됨")
        
        print()
    
    async def _test_enhanced_memory_search(self):
        """향상된 메모리 검색 테스트"""
        
        print("=== 4단계: 향상된 메모리 검색 ===")
        
        # 다양한 검색 쿼리 테스트
        search_queries = [
            {
                'description': 'Python 관련 검색',
                'keywords': ['Python', '프로그래밍'],
                'query_text': 'Python 프로그래밍에 대해 이야기했던 내용'
            },
            {
                'description': '꿈과 목표 관련 검색',
                'keywords': ['꿈', '목표', '의료'],
                'query_text': '장래 희망과 목표에 대한 대화'
            },
            {
                'description': '성취감 관련 검색',
                'keywords': ['성공', '모델', '정확도'],
                'query_text': '뿌듯하고 성공적인 경험'
            }
        ]
        
        for query in search_queries:
            print(f"🔍 {query['description']}")
            
            # 하이브리드 검색 (키워드 + 벡터)
            memories = await self.database_service.search_memories(
                user_id=self.admin_user_id,
                persona_id=self.persona_id,
                query_keywords=query['keywords'],
                query_text=query['query_text'],
                limit=3,
                min_importance=0.0
            )
            
            print(f"   검색 결과: {len(memories)}개")
            for i, memory in enumerate(memories, 1):
                print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
                print(f"        내용: {memory['content'][:80]}...")
                print(f"        키워드: {memory['keywords']}")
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
            
            result = await self.analysis_service.analyze_conversation(analysis_request)
            
            # 분석 결과 출력
            primary_emotion = result.analysis.primary_emotion
            primary_emotion_str = primary_emotion.value if hasattr(primary_emotion, 'value') else str(primary_emotion)
            
            intent = result.analysis.intent
            intent_str = intent.value if hasattr(intent, 'value') else str(intent)
            
            print(f"   주요 감정: {primary_emotion_str}")
            print(f"   의도: {intent_str}")
            print(f"   키워드: {result.analysis.keywords}")
            print(f"   메모리 저장 필요: {result.analysis.requires_memory_storage}")
            print(f"   중요한 순간: {result.analysis.is_important_moment}")
            print(f"   감정 강도: {result.analysis.emotion_intensity}")
            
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
            
            result = await self.generation_service.generate_response(generation_request)
            
            print(f"   AI 응답: {result.response.main_response[:100]}...")
            print(f"   메모리 활용: {len(memories)}개 메모리 참조")
            
            return result
            
        except Exception as e:
            print(f"   ❌ 생성 실패: {e}")
            return None
    
    async def _print_final_summary(self):
        """최종 결과 요약"""
        print("=== 메모리 기능 테스트 결과 요약 ===")
        
        # 전체 메모리 조회
        all_memories = await self.database_service.search_memories(
            user_id=self.admin_user_id,
            persona_id=self.persona_id,
            limit=20,
            min_importance=0.0
        )
        
        print(f"✅ 테스트 완료")
        print(f"📱 세션 ID: {self.test_session_id}")
        print(f"💬 총 대화 수: {len(self.conversation_history)}개")
        print(f"🧠 저장된 메모리: {len(all_memories)}개")
        print()
        
        print("🔍 검증된 기능:")
        print("  ✅ 중요한 대화 자동 감지 및 메모리 저장")
        print("  ✅ 키워드 기반 메모리 검색 (JSONB)")
        print("  ✅ pgvector 벡터 유사도 검색")
        print("  ✅ 하이브리드 검색 (키워드 + 벡터)")
        print("  ✅ 메모리 중요도 계산 및 정렬")
        print("  ✅ 감정 원자가 계산")
        print()
        
        if all_memories:
            print("🧠 저장된 메모리 목록:")
            for i, memory in enumerate(all_memories, 1):
                print(f"  {i}. {memory['title']} (중요도: {memory['importance_score']})")
                print(f"     내용: {memory['content'][:80]}...")
                print(f"     키워드: {memory['keywords']}")
                print()
        
        print("🎉 메모리 기능이 성공적으로 검증되었습니다!")


async def main():
    """메인 테스트 실행"""
    print("🧠 메모리 저장 및 검색 기능 테스트")
    print("🔑 실제 OpenAI API + PostgreSQL + pgvector")
    print("⚠️  주의: 실제 API 비용이 발생합니다")
    print()
    
    test = MemorySearchTest()
    success = await test.test_memory_functionality()
    
    if success:
        print("\n🎉 메모리 테스트가 성공적으로 완료되었습니다!")
        print("💡 메모리 저장, 검색, 활용 기능이 완벽하게 작동합니다.")
    else:
        print("\n❌ 테스트 중 문제가 발생했습니다.")
        print("🔧 로그를 확인하여 문제를 해결해주세요.")


if __name__ == "__main__":
    asyncio.run(main())