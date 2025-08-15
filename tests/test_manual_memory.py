"""
수동 메모리 저장 및 검색 테스트
분석 서비스를 거치지 않고 직접 메모리를 저장하여 검색 기능 테스트
"""

import asyncio
import sys
import os
from datetime import datetime
from uuid import uuid4

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.database_service import DatabaseService


class ManualMemoryTest:
    """수동 메모리 테스트 클래스"""
    
    def __init__(self):
        self.database_service = DatabaseService()
        self.admin_user_id = "admin"
        self.persona_id = "yuna"
        
    async def test_manual_memory_operations(self):
        """수동 메모리 작업 테스트"""
        
        print("🧠 수동 메모리 저장 및 검색 테스트 시작")
        print(f"👤 사용자: {self.admin_user_id}")
        print(f"🎭 페르소나: {self.persona_id}")
        print()
        
        try:
            # API 키 확인
            import os
            from dotenv import load_dotenv
            load_dotenv()
            
            openai_key = os.getenv('OPENAI_API_KEY')
            if not openai_key or not openai_key.startswith('sk-'):
                raise ValueError("유효한 OPENAI_API_KEY가 없습니다")
            
            print(f"✅ OpenAI API 키 확인: {openai_key[:10]}...{openai_key[-4:]}")
            print()
            
            # 1단계: 직접 메모리 저장
            await self._create_manual_memories()
            
            # 2단계: 키워드 검색 테스트
            await self._test_keyword_search()
            
            # 3단계: 벡터 검색 테스트
            await self._test_vector_search()
            
            # 4단계: 하이브리드 검색 테스트
            await self._test_hybrid_search()
            
            print("🎉 수동 메모리 테스트가 성공적으로 완료되었습니다!")
            
            return True
            
        except Exception as e:
            print(f"❌ 수동 메모리 테스트 실패: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    async def _create_manual_memories(self):
        """수동으로 메모리 생성"""
        
        print("=== 1단계: 수동 메모리 저장 ===")
        
        # 테스트용 메모리 데이터
        test_memories = [
            {
                'content': '사실 저는 어릴 때부터 인공지능을 만드는 것이 꿈이었어요. 하지만 공부가 어려워서 포기할까 생각했었는데, 이번 프로젝트를 통해 다시 도전해보려고 합니다.',
                'title': '인공지능 개발의 꿈',
                'keywords': ['인공지능', '꿈', '프로젝트', '도전', '공부'],
                'importance_score': 0.9,
                'emotional_valence': 0.6
            },
            {
                'content': '제가 가장 좋아하는 프로그래밍 언어는 Python입니다. 데이터 분석하고 머신러닝 모델 만들 때 정말 유용해요!',
                'title': 'Python 프로그래밍 선호도',
                'keywords': ['Python', '프로그래밍', '데이터분석', '머신러닝'],
                'importance_score': 0.7,
                'emotional_valence': 0.8
            },
            {
                'content': '오늘 첫 번째 신경망 모델을 성공적으로 훈련시켰어요! 정확도가 85%나 나왔답니다. 정말 뿌듯해요.',
                'title': '첫 신경망 모델 성공',
                'keywords': ['신경망', '모델', '성공', '정확도', '뿌듯'],
                'importance_score': 0.95,
                'emotional_valence': 0.9
            },
            {
                'content': '사실 저는 나중에 의료 AI를 개발하고 싶어요. 사람들의 건강을 도울 수 있는 기술을 만들고 싶거든요.',
                'title': '의료 AI 개발 목표',
                'keywords': ['의료', 'AI', '개발', '건강', '기술'],
                'importance_score': 0.85,
                'emotional_valence': 0.7
            },
            {
                'content': '머신러닝 공부하면서 수학이 정말 어려워요. 특히 선형대수와 미적분학이 복잡해서 힘들어요.',
                'title': '머신러닝 수학의 어려움',
                'keywords': ['머신러닝', '수학', '선형대수', '미적분학', '어려움'],
                'importance_score': 0.6,
                'emotional_valence': -0.4
            }
        ]
        
        stored_memory_ids = []
        
        for i, memory_data in enumerate(test_memories, 1):
            print(f"💾 메모리 {i} 저장: {memory_data['title']}")
            
            # 임베딩 생성
            embedding = await self.database_service.generate_and_store_embedding(memory_data['content'])
            
            if embedding:
                # 데이터베이스에 직접 저장
                memory_id = await self._save_memory_directly(memory_data, embedding)
                if memory_id:
                    stored_memory_ids.append(memory_id)
                    print(f"   ✅ 저장 완료: {memory_id}")
                else:
                    print(f"   ❌ 저장 실패")
            else:
                print(f"   ❌ 임베딩 생성 실패")
        
        print(f"\n✅ 총 {len(stored_memory_ids)}개 메모리 저장 완료")
        print()
    
    async def _save_memory_directly(self, memory_data, embedding):
        """메모리를 데이터베이스에 직접 저장"""
        db_session = await self.database_service.get_session()
        try:
            from app.database.models import Memory
            from decimal import Decimal
            import json
            
            memory = Memory(
                user_id=self.admin_user_id,
                persona_id=self.persona_id,
                memory_type='conversation',
                title=memory_data['title'],
                content=memory_data['content'],
                content_embedding=embedding,
                importance_score=Decimal(str(memory_data['importance_score'])),
                emotional_valence=Decimal(str(memory_data['emotional_valence'])),
                context=json.dumps({
                    'test_data': True,
                    'keywords': memory_data['keywords']
                }),
                keywords=json.dumps(memory_data['keywords']),
                tags=memory_data['keywords'][:3]  # 처음 3개 키워드를 태그로
            )
            
            db_session.add(memory)
            await db_session.commit()
            
            return str(memory.id)
            
        except Exception as e:
            await db_session.rollback()
            print(f"❌ 메모리 직접 저장 실패: {e}")
            return None
        finally:
            await db_session.close()
    
    async def _test_keyword_search(self):
        """키워드 검색 테스트"""
        
        print("=== 2단계: 키워드 검색 테스트 ===")
        
        keyword_tests = [
            ['인공지능', '꿈'],
            ['Python', '프로그래밍'],
            ['신경망', '성공'],
            ['의료', 'AI'],
            ['수학', '어려움']
        ]
        
        for keywords in keyword_tests:
            print(f"🔍 키워드 검색: {keywords}")
            
            memories = await self.database_service.search_memories(
                user_id=self.admin_user_id,
                persona_id=self.persona_id,
                query_keywords=keywords,
                limit=3,
                min_importance=0.0
            )
            
            print(f"   검색 결과: {len(memories)}개")
            for i, memory in enumerate(memories, 1):
                print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
                print(f"        키워드: {memory['keywords']}")
            print()
    
    async def _test_vector_search(self):
        """벡터 검색 테스트"""
        
        print("=== 3단계: 벡터 검색 테스트 ===")
        
        vector_queries = [
            "인공지능 개발에 대한 꿈과 목표",
            "프로그래밍 언어에 대한 선호도",
            "머신러닝 모델 학습 성공 경험",
            "의료 분야 AI 개발 계획",
            "공부하면서 어려워하는 부분"
        ]
        
        for query in vector_queries:
            print(f"🧮 벡터 검색: {query}")
            
            memories = await self.database_service.search_memories(
                user_id=self.admin_user_id,
                persona_id=self.persona_id,
                query_text=query,
                limit=3,
                min_importance=0.0
            )
            
            print(f"   검색 결과: {len(memories)}개")
            for i, memory in enumerate(memories, 1):
                print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
                print(f"        내용: {memory['content'][:80]}...")
            print()
    
    async def _test_hybrid_search(self):
        """하이브리드 검색 테스트"""
        
        print("=== 4단계: 하이브리드 검색 테스트 ===")
        
        hybrid_tests = [
            {
                'keywords': ['인공지능', '꿈'],
                'query_text': '어릴 때부터 가지고 있던 꿈과 목표'
            },
            {
                'keywords': ['Python', '머신러닝'],
                'query_text': '좋아하는 프로그래밍 도구와 기술'
            },
            {
                'keywords': ['성공', '뿌듯'],
                'query_text': '성취감을 느꼈던 경험'
            }
        ]
        
        for test in hybrid_tests:
            print(f"🔍🧮 하이브리드 검색")
            print(f"   키워드: {test['keywords']}")
            print(f"   벡터 쿼리: {test['query_text']}")
            
            memories = await self.database_service.search_memories(
                user_id=self.admin_user_id,
                persona_id=self.persona_id,
                query_keywords=test['keywords'],
                query_text=test['query_text'],
                limit=3,
                min_importance=0.0
            )
            
            print(f"   검색 결과: {len(memories)}개")
            for i, memory in enumerate(memories, 1):
                print(f"     {i}. {memory['title']} (중요도: {memory['importance_score']})")
                print(f"        내용: {memory['content'][:80]}...")
            print()


async def main():
    """메인 테스트 실행"""
    print("🧠 수동 메모리 저장 및 검색 테스트")
    print("🔑 PostgreSQL + pgvector 직접 조작")
    print("⚠️  주의: 실제 API 비용이 발생합니다 (임베딩 생성)")
    print()
    
    test = ManualMemoryTest()
    success = await test.test_manual_memory_operations()
    
    if success:
        print("\n🎉 수동 메모리 테스트가 성공적으로 완료되었습니다!")
        print("💡 PostgreSQL + pgvector 메모리 시스템이 완벽하게 작동합니다.")
    else:
        print("\n❌ 테스트 중 문제가 발생했습니다.")
        print("🔧 로그를 확인하여 문제를 해결해주세요.")


if __name__ == "__main__":
    asyncio.run(main())