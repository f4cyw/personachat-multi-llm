#!/usr/bin/env python3
"""
기존 personachat_admin DB에서 새로운 personachat_dev DB로 데이터 마이그레이션
"""

import asyncio
import os
import sys
from datetime import datetime
from typing import Dict, Any

# 프로젝트 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.database.models import User, ConversationSession, Conversation, Memory, LLMAPICall


class DatabaseMigrator:
    """데이터베이스 마이그레이션 도구"""
    
    def __init__(self):
        # 기존 데이터베이스 (personachat_admin)
        self.old_db_url = "postgresql+asyncpg://jonathanoh@localhost:5432/personachat_admin"
        
        # 새 데이터베이스 (personachat_dev)
        self.new_db_url = "postgresql+asyncpg://jonathanoh@localhost:5432/personachat_dev"
        
        # 엔진들
        self.old_engine = None
        self.new_engine = None
        self.old_session_factory = None
        self.new_session_factory = None
    
    async def initialize(self):
        """엔진 및 세션 팩토리 초기화"""
        print("🔧 데이터베이스 연결 초기화 중...")
        
        # 기존 DB 엔진
        self.old_engine = create_async_engine(self.old_db_url, echo=False)
        self.old_session_factory = async_sessionmaker(
            bind=self.old_engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        # 새 DB 엔진
        self.new_engine = create_async_engine(self.new_db_url, echo=False)
        self.new_session_factory = async_sessionmaker(
            bind=self.new_engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        print("✅ 데이터베이스 연결 완료")
    
    async def check_old_database(self):
        """기존 데이터베이스 데이터 확인"""
        print("\n📊 기존 데이터베이스 확인 중...")
        
        session = self.old_session_factory()
        try:
            # 테이블별 레코드 수 확인
            tables = [
                'users', 'conversation_sessions', 'conversations', 
                'memories', 'llm_api_calls'
            ]
            
            counts = {}
            for table in tables:
                try:
                    result = await session.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    counts[table] = count
                    print(f"   {table}: {count}개")
                except Exception as e:
                    counts[table] = 0
                    print(f"   {table}: 조회 실패 ({e})")
            
            return counts
            
        finally:
            await session.close()
    
    async def migrate_users(self):
        """사용자 데이터 마이그레이션"""
        print("\n👤 사용자 데이터 마이그레이션 중...")
        
        old_session = self.old_session_factory()
        new_session = self.new_session_factory()
        
        try:
            # 기존 사용자 데이터 조회
            result = await old_session.execute(text("""
                SELECT user_id, created_at, updated_at, user_metadata
                FROM users
            """))
            
            old_users = result.fetchall()
            migrated_count = 0
            
            for old_user in old_users:
                # 새 사용자 객체 생성
                new_user = User(
                    user_id=old_user[0],
                    created_at=old_user[1],
                    updated_at=old_user[2],
                    user_metadata=old_user[3] or {}
                )
                
                new_session.add(new_user)
                migrated_count += 1
            
            await new_session.commit()
            print(f"✅ 사용자 {migrated_count}개 마이그레이션 완료")
            
        except Exception as e:
            await new_session.rollback()
            print(f"❌ 사용자 마이그레이션 실패: {e}")
            raise
        finally:
            await old_session.close()
            await new_session.close()
    
    async def migrate_sessions(self):
        """세션 데이터 마이그레이션"""
        print("\n💬 세션 데이터 마이그레이션 중...")
        
        old_session = self.old_session_factory()
        new_session = self.new_session_factory()
        
        try:
            # 기존 세션 데이터 조회
            result = await old_session.execute(text("""
                SELECT id, user_id, session_id, persona_id,
                       current_stage, intimacy_level, trust_level, 
                       affection_level, respect_level, attraction_level,
                       created_at, updated_at, last_interaction_at, is_active
                FROM conversation_sessions
            """))
            
            old_sessions = result.fetchall()
            migrated_count = 0
            
            for old_session_data in old_sessions:
                # 새 세션 객체 생성
                new_conv_session = ConversationSession(
                    id=old_session_data[0],
                    user_id=old_session_data[1],
                    session_id=old_session_data[2],
                    persona_id=old_session_data[3],
                    current_stage=old_session_data[4],
                    intimacy_level=old_session_data[5],
                    trust_level=old_session_data[6],
                    affection_level=old_session_data[7],
                    respect_level=old_session_data[8],
                    attraction_level=old_session_data[9],
                    created_at=old_session_data[10],
                    updated_at=old_session_data[11],
                    last_interaction_at=old_session_data[12],
                    is_active=old_session_data[13]
                )
                
                new_session.add(new_conv_session)
                migrated_count += 1
            
            await new_session.commit()
            print(f"✅ 세션 {migrated_count}개 마이그레이션 완료")
            
        except Exception as e:
            await new_session.rollback()
            print(f"❌ 세션 마이그레이션 실패: {e}")
            raise
        finally:
            await old_session.close()
            await new_session.close()
    
    async def migrate_conversations(self):
        """대화 데이터 마이그레이션"""
        print("\n🗣️ 대화 데이터 마이그레이션 중...")
        
        old_session = self.old_session_factory()
        new_session = self.new_session_factory()
        
        try:
            # 기존 대화 데이터 조회 (많은 컬럼이므로 필요한 것만)
            result = await old_session.execute(text("""
                SELECT id, session_id, user_message, user_message_embedding,
                       analysis_primary_emotion, analysis_secondary_emotion,
                       analysis_emotion_intensity, analysis_intent, analysis_topic,
                       analysis_keywords, analysis_mentioned_topics,
                       intimacy_impact, trust_impact, affection_impact,
                       respect_impact, attraction_impact, impact_reason,
                       requires_memory_storage, is_important_moment,
                       triggered_event, analysis_confidence,
                       ai_response, response_tone, response_style, emotional_state,
                       emotional_expression, dialogue_actions, scene_context,
                       outfit_choice, pose_and_gesture, conversation_hints,
                       inner_thoughts, image_prompt, image_url,
                       generation_confidence, used_events, reasoning_trace,
                       created_at, conversation_date
                FROM conversations
                ORDER BY created_at
            """))
            
            old_conversations = result.fetchall()
            migrated_count = 0
            
            for old_conv in old_conversations:
                # 새 대화 객체 생성
                new_conversation = Conversation(
                    id=old_conv[0],
                    session_id=old_conv[1],
                    user_message=old_conv[2],
                    user_message_embedding=old_conv[3],
                    analysis_primary_emotion=old_conv[4],
                    analysis_secondary_emotion=old_conv[5],
                    analysis_emotion_intensity=old_conv[6],
                    analysis_intent=old_conv[7],
                    analysis_topic=old_conv[8],
                    analysis_keywords=old_conv[9],
                    analysis_mentioned_topics=old_conv[10],
                    intimacy_impact=old_conv[11],
                    trust_impact=old_conv[12],
                    affection_impact=old_conv[13],
                    respect_impact=old_conv[14],
                    attraction_impact=old_conv[15],
                    impact_reason=old_conv[16],
                    requires_memory_storage=old_conv[17],
                    is_important_moment=old_conv[18],
                    triggered_event=old_conv[19],
                    analysis_confidence=old_conv[20],
                    ai_response=old_conv[21],
                    response_tone=old_conv[22],
                    response_style=old_conv[23],
                    emotional_state=old_conv[24],
                    emotional_expression=old_conv[25],
                    dialogue_actions=old_conv[26],
                    scene_context=old_conv[27],
                    outfit_choice=old_conv[28],
                    pose_and_gesture=old_conv[29],
                    conversation_hints=old_conv[30],
                    inner_thoughts=old_conv[31],
                    image_prompt=old_conv[32],
                    image_url=old_conv[33],
                    generation_confidence=old_conv[34],
                    used_events=old_conv[35],
                    reasoning_trace=old_conv[36],
                    created_at=old_conv[37],
                    conversation_date=old_conv[38]
                )
                
                new_session.add(new_conversation)
                migrated_count += 1
                
                # 배치 처리 (10개씩)
                if migrated_count % 10 == 0:
                    await new_session.flush()
                    print(f"   처리됨: {migrated_count}개")
            
            await new_session.commit()
            print(f"✅ 대화 {migrated_count}개 마이그레이션 완료")
            
        except Exception as e:
            await new_session.rollback()
            print(f"❌ 대화 마이그레이션 실패: {e}")
            raise
        finally:
            await old_session.close()
            await new_session.close()
    
    async def migrate_memories(self):
        """메모리 데이터 마이그레이션"""
        print("\n🧠 메모리 데이터 마이그레이션 중...")
        
        old_session = self.old_session_factory()
        new_session = self.new_session_factory()
        
        try:
            # 기존 메모리 데이터 조회
            result = await old_session.execute(text("""
                SELECT id, user_id, persona_id, memory_type, title, content,
                       content_embedding, source_conversation_id,
                       importance_score, emotional_valence, context,
                       created_at, memory_date, keywords, tags
                FROM memories
            """))
            
            old_memories = result.fetchall()
            migrated_count = 0
            
            for old_memory in old_memories:
                # 새 메모리 객체 생성
                new_memory = Memory(
                    id=old_memory[0],
                    user_id=old_memory[1],
                    persona_id=old_memory[2],
                    memory_type=old_memory[3],
                    title=old_memory[4],
                    content=old_memory[5],
                    content_embedding=old_memory[6],
                    source_conversation_id=old_memory[7],
                    importance_score=old_memory[8],
                    emotional_valence=old_memory[9],
                    context=old_memory[10],
                    created_at=old_memory[11],
                    memory_date=old_memory[12],
                    keywords=old_memory[13],
                    tags=old_memory[14]
                )
                
                new_session.add(new_memory)
                migrated_count += 1
            
            await new_session.commit()
            print(f"✅ 메모리 {migrated_count}개 마이그레이션 완료")
            
        except Exception as e:
            await new_session.rollback()
            print(f"❌ 메모리 마이그레이션 실패: {e}")
            raise
        finally:
            await old_session.close()
            await new_session.close()
    
    async def migrate_api_calls(self):
        """API 호출 데이터 마이그레이션"""
        print("\n🔧 API 호출 데이터 마이그레이션 중...")
        
        old_session = self.old_session_factory()
        new_session = self.new_session_factory()
        
        try:
            # 기존 API 호출 데이터 조회
            result = await old_session.execute(text("""
                SELECT id, request_id, call_stage, user_id, session_id,
                       conversation_id, provider, model_name,
                       input_tokens, output_tokens, 
                       cost_per_input_token, cost_per_output_token,
                       processing_time_ms, request_data,
                       response_success, error_message,
                       created_at, call_date
                FROM llm_api_calls
            """))
            
            old_api_calls = result.fetchall()
            migrated_count = 0
            
            for old_call in old_api_calls:
                # 새 API 호출 객체 생성
                new_api_call = LLMAPICall(
                    id=old_call[0],
                    request_id=old_call[1],
                    call_stage=old_call[2],
                    user_id=old_call[3],
                    session_id=old_call[4],
                    conversation_id=old_call[5],
                    provider=old_call[6],
                    model_name=old_call[7],
                    input_tokens=old_call[8],
                    output_tokens=old_call[9],
                    cost_per_input_token=old_call[10],
                    cost_per_output_token=old_call[11],
                    processing_time_ms=old_call[12],
                    request_data=old_call[13],
                    response_success=old_call[14],
                    error_message=old_call[15],
                    created_at=old_call[16],
                    call_date=old_call[17]
                )
                
                new_session.add(new_api_call)
                migrated_count += 1
            
            await new_session.commit()
            print(f"✅ API 호출 {migrated_count}개 마이그레이션 완료")
            
        except Exception as e:
            await new_session.rollback()
            print(f"❌ API 호출 마이그레이션 실패: {e}")
            raise
        finally:
            await old_session.close()
            await new_session.close()
    
    async def verify_migration(self):
        """마이그레이션 결과 검증"""
        print("\n🔍 마이그레이션 결과 검증 중...")
        
        new_session = self.new_session_factory()
        try:
            # 새 데이터베이스 테이블별 레코드 수 확인
            tables = [
                'users', 'conversation_sessions', 'conversations', 
                'memories', 'llm_api_calls'
            ]
            
            for table in tables:
                result = await new_session.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.scalar()
                print(f"   {table}: {count}개")
            
            # 최근 대화 몇 개 확인
            result = await new_session.execute(text("""
                SELECT c.user_message, c.ai_response, c.created_at, cs.user_id
                FROM conversations c
                JOIN conversation_sessions cs ON c.session_id = cs.id
                ORDER BY c.created_at DESC
                LIMIT 3
            """))
            
            recent_conversations = result.fetchall()
            print(f"\n💬 최근 대화 샘플:")
            for i, conv in enumerate(recent_conversations, 1):
                print(f"   {i}. 사용자({conv[3]}): {conv[0][:30]}...")
                print(f"      AI 응답: {conv[1][:30]}...")
                print(f"      시간: {conv[2]}")
                print()
            
        finally:
            await new_session.close()
    
    async def close(self):
        """연결 종료"""
        if self.old_engine:
            await self.old_engine.dispose()
        if self.new_engine:
            await self.new_engine.dispose()


async def main():
    """메인 마이그레이션 함수"""
    print("🚀 PersonaChat 데이터베이스 마이그레이션 시작")
    print("=" * 60)
    
    migrator = DatabaseMigrator()
    
    try:
        # 초기화
        await migrator.initialize()
        
        # 기존 데이터 확인
        old_counts = await migrator.check_old_database()
        
        if sum(old_counts.values()) == 0:
            print("⚠️ 기존 데이터베이스에 마이그레이션할 데이터가 없습니다.")
            return
        
        # 마이그레이션 실행
        await migrator.migrate_users()
        await migrator.migrate_sessions()
        await migrator.migrate_conversations()
        await migrator.migrate_memories()
        await migrator.migrate_api_calls()
        
        # 결과 검증
        await migrator.verify_migration()
        
        print("\n🎉 데이터베이스 마이그레이션 완료!")
        print("✅ 이제 personachat_dev 데이터베이스를 사용할 수 있습니다.")
        
    except Exception as e:
        print(f"\n❌ 마이그레이션 실패: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await migrator.close()


if __name__ == "__main__":
    asyncio.run(main())