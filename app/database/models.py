"""
PostgreSQL + pgvector용 데이터베이스 모델 정의
pgvector 확장 지원, 벡터 유사도 검색 최적화
"""

import os
import json
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from uuid import uuid4, UUID
from decimal import Decimal

from sqlalchemy import (
    Column, String, Text, Integer, Boolean, DateTime, Date, 
    DECIMAL, ForeignKey, Index, func, text
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB, ARRAY
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from pgvector.sqlalchemy import Vector

Base = declarative_base()

# ===== 1. 사용자 및 세션 관리 =====

class User(Base):
    """사용자 테이블"""
    __tablename__ = 'users'
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())
    user_metadata = Column(JSONB, default={})
    
    # 관계
    sessions = relationship("ConversationSession", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("Memory", back_populates="user", cascade="all, delete-orphan")


class ConversationSession(Base):
    """대화 세션 테이블"""
    __tablename__ = 'conversation_sessions'
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(String(255), ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    session_id = Column(String(255), nullable=False)
    persona_id = Column(String(100), nullable=False)
    
    # 관계 상태
    current_stage = Column(String(50), nullable=False, default='stranger')
    intimacy_level = Column(DECIMAL(5,2), default=5.0)
    trust_level = Column(DECIMAL(5,2), default=10.0)
    affection_level = Column(DECIMAL(5,2), default=15.0)
    respect_level = Column(DECIMAL(5,2), default=20.0)
    attraction_level = Column(DECIMAL(5,2), default=10.0)
    
    # 메타데이터
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())
    last_interaction_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)
    
    # 관계
    user = relationship("User", back_populates="sessions")
    conversations = relationship("Conversation", back_populates="session", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_sessions_user_session', 'user_id', 'session_id'),
        Index('idx_sessions_persona', 'persona_id'),
        Index('idx_sessions_active', 'is_active', 'last_interaction_at'),
        Index('idx_sessions_unique', 'user_id', 'session_id', 'persona_id', unique=True),
    )


# ===== 2. 대화 및 메모리 저장 =====

class Conversation(Base):
    """대화 기록 테이블"""
    __tablename__ = 'conversations'
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    session_id = Column(PGUUID(as_uuid=True), ForeignKey('conversation_sessions.id', ondelete='CASCADE'), nullable=False)
    
    # 사용자 입력
    user_message = Column(Text, nullable=False)
    user_message_embedding = Column(Vector(1536))  # OpenAI embedding 차원
    
    # 1차 분석 결과
    analysis_primary_emotion = Column(String(50))
    analysis_secondary_emotion = Column(String(50))
    analysis_emotion_intensity = Column(DECIMAL(3,2))
    analysis_intent = Column(String(100))
    analysis_topic = Column(String(100))
    analysis_keywords = Column(JSONB)
    analysis_mentioned_topics = Column(JSONB)
    
    # 관계 영향 분석
    intimacy_impact = Column(DECIMAL(5,2))
    trust_impact = Column(DECIMAL(5,2))
    affection_impact = Column(DECIMAL(5,2))
    respect_impact = Column(DECIMAL(5,2))
    attraction_impact = Column(DECIMAL(5,2))
    impact_reason = Column(Text)
    
    # 분석 메타데이터
    requires_memory_storage = Column(Boolean, default=False)
    is_important_moment = Column(Boolean, default=False)
    triggered_event = Column(String(100))
    analysis_confidence = Column(DECIMAL(3,2))
    
    # AI 응답
    ai_response = Column(Text, nullable=False)
    response_tone = Column(String(50))
    response_style = Column(String(50))
    emotional_state = Column(String(50))
    
    # 응답 세부사항
    emotional_expression = Column(JSONB)
    dialogue_actions = Column(JSONB)
    scene_context = Column(JSONB)
    outfit_choice = Column(JSONB)
    pose_and_gesture = Column(JSONB)
    conversation_hints = Column(JSONB)
    inner_thoughts = Column(Text)
    
    # 이미지 생성 정보
    image_generation_enabled = Column(Boolean, default=False)
    image_prompt = Column(Text)
    image_file_path = Column(Text)  # 로컬 저장 경로
    image_file_name = Column(String(255))  # 파일명
    image_url = Column(Text)  # 외부 URL (OpenAI)
    image_provider = Column(String(20))  # 'openai' or 'gemini'
    image_model = Column(String(100))  # 사용된 모델명
    image_generation_cost = Column(DECIMAL(8, 6))  # 이미지 생성 비용
    
    # 생성 메타데이터
    generation_confidence = Column(DECIMAL(3,2))
    used_events = Column(JSONB)
    reasoning_trace = Column(Text)
    
    # 시간 정보
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    conversation_date = Column(Date, server_default=text('CURRENT_DATE'))
    
    # 관계
    session = relationship("ConversationSession", back_populates="conversations")
    
    __table_args__ = (
        Index('idx_conversations_session', 'session_id'),
        Index('idx_conversations_date', 'conversation_date'),
        Index('idx_conversations_keywords', 'analysis_keywords', postgresql_using='gin'),
        Index('idx_conversations_embedding', 'user_message_embedding', postgresql_using='ivfflat'),
    )


class Memory(Base):
    """메모리 저장소 테이블"""
    __tablename__ = 'memories'
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(String(255), ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    persona_id = Column(String(100), nullable=False)
    
    # 메모리 정보
    memory_type = Column(String(50), nullable=False)  # 'conversation', 'event', 'preference', 'fact'
    title = Column(String(200))
    content = Column(Text, nullable=False)
    content_embedding = Column(Vector(1536))
    
    # 관련 대화
    source_conversation_id = Column(PGUUID(as_uuid=True), ForeignKey('conversations.id', ondelete='SET NULL'))
    
    # 메타데이터
    importance_score = Column(DECIMAL(3,2), default=0.5)  # 0.0-1.0
    emotional_valence = Column(DECIMAL(3,2), default=0.0)  # -1.0 ~ 1.0
    context = Column(JSONB, default={})
    
    # 시간 정보
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    memory_date = Column(Date, server_default=text('CURRENT_DATE'))
    
    # 검색 최적화
    keywords = Column(JSONB)
    tags = Column(ARRAY(String(100)))
    
    # 관계
    user = relationship("User", back_populates="memories")
    source_conversation = relationship("Conversation")
    
    __table_args__ = (
        Index('idx_memories_user_persona', 'user_id', 'persona_id'),
        Index('idx_memories_type', 'memory_type'),
        Index('idx_memories_importance', 'importance_score'),
        Index('idx_memories_date', 'memory_date'),
        Index('idx_memories_keywords', 'keywords', postgresql_using='gin'),
        Index('idx_memories_tags', 'tags', postgresql_using='gin'),
        Index('idx_memories_embedding', 'content_embedding', postgresql_using='ivfflat'),
    )


# ===== 3. 비용 추적 시스템 =====

class LLMAPICall(Base):
    """LLM/이미지 API 호출 기록 테이블 (통합)"""
    __tablename__ = 'llm_api_calls'
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # 호출 정보
    request_id = Column(String(255), unique=True, nullable=False)
    call_type = Column(String(20), nullable=False)  # 'llm' or 'image'
    call_stage = Column(Integer)  # LLM: 1(분석), 2(생성) | 이미지: NULL
    
    # 사용자/세션 정보 (optional - 삭제되어도 비용 기록은 유지)
    user_id = Column(String(255))  # NO FK - 사용자 삭제해도 비용 기록 유지
    session_id = Column(String(255))
    conversation_id = Column(PGUUID(as_uuid=True))
    
    # 모델 정보
    provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    
    # 토큰 및 비용 정보 (LLM용)
    input_tokens = Column(Integer, default=0)  # 이미지는 NULL
    output_tokens = Column(Integer, default=0)  # 이미지는 NULL
    cost_per_input_token = Column(DECIMAL(12, 9))  # 이미지는 NULL
    cost_per_output_token = Column(DECIMAL(12, 9))  # 이미지는 NULL
    
    # 직접 비용 정보 (공통)
    total_cost_usd = Column(DECIMAL(8, 6), nullable=False)  # 실제 청구 비용
    
    # 이미지 생성용 추가 정보 (call_type='image'일 때만 사용)
    image_prompt = Column(Text)
    image_size = Column(String(20))  # "1024x1024"
    image_quality = Column(String(20))  # "standard", "hd"
    image_aspect_ratio = Column(String(10))  # "1:1", "16:9"
    image_file_path = Column(Text)
    image_file_name = Column(String(255))
    
    # 성능 정보
    processing_time_ms = Column(Integer)
    
    # 요청/응답 정보
    request_data = Column(JSONB)  # 민감정보 제외한 요청 데이터
    response_success = Column(Boolean, nullable=False)
    error_message = Column(Text)
    
    # 시간 정보
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    call_date = Column(Date, server_default=text('CURRENT_DATE'))
    
    __table_args__ = (
        Index('idx_llm_calls_date', 'call_date'),
        Index('idx_llm_calls_user', 'user_id', 'call_date'),
        Index('idx_llm_calls_provider', 'provider', 'model_name', 'call_date'),
        Index('idx_llm_calls_type', 'call_type', 'call_date'),
        Index('idx_llm_calls_stage', 'call_stage', 'call_date'),
        Index('idx_llm_calls_conversation', 'conversation_id'),
        Index('idx_llm_calls_success', 'response_success', 'call_date'),
    )


class DailyCostSummary(Base):
    """일일 비용 요약 테이블"""
    __tablename__ = 'daily_cost_summary'
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # 날짜/사용자
    summary_date = Column(Date, nullable=False)
    user_id = Column(String(255))  # NULL이면 전체 시스템 요약
    
    # 모델별 통계
    provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    
    # API 호출 집계 정보
    total_calls = Column(Integer, nullable=False, default=0)
    
    # LLM 호출 정보
    llm_calls = Column(Integer, nullable=False, default=0)
    stage_1_calls = Column(Integer, nullable=False, default=0)  # LLM 분석
    stage_2_calls = Column(Integer, nullable=False, default=0)  # LLM 생성
    
    # 이미지 호출 정보
    image_calls = Column(Integer, nullable=False, default=0)
    
    # 토큰 정보 (LLM만)
    total_input_tokens = Column(Integer, nullable=False, default=0)
    total_output_tokens = Column(Integer, nullable=False, default=0)
    total_tokens = Column(Integer, nullable=False, default=0)
    
    # 비용 정보 (통합)
    total_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    llm_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    stage_1_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    stage_2_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    image_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    
    # 메타데이터
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('idx_daily_summary_date', 'summary_date'),
        Index('idx_daily_summary_user', 'user_id', 'summary_date'),
        Index('idx_daily_summary_provider', 'provider', 'model_name', 'summary_date'),
        Index('idx_daily_summary_unique', 'summary_date', 'user_id', 'provider', 'model_name', unique=True),
    )


# ===== 4. PostgreSQL 연결 설정 =====

class PostgreSQLDatabaseManager:
    """PostgreSQL 데이터베이스 관리 (단일 DB, 멀티 사용자)"""
    
    def __init__(self):
        # 환경변수에서 데이터베이스 설정 읽기
        self.database_host = os.getenv('DATABASE_HOST', 'localhost')
        self.database_port = os.getenv('DATABASE_PORT', '5432')
        self.database_user = os.getenv('DATABASE_USER', 'jonathanoh')
        self.database_password = os.getenv('DATABASE_PASSWORD', '')
        self.database_name = os.getenv('DATABASE_NAME', 'personachat')
        self.environment = os.getenv('ENVIRONMENT', 'development')
        
        # 환경별 데이터베이스 이름
        if self.environment == 'development':
            self.database_name = f"{self.database_name}_dev"
        elif self.environment == 'staging':
            self.database_name = f"{self.database_name}_staging"
        elif self.environment == 'production':
            self.database_name = f"{self.database_name}_prod"
        
        # 비밀번호가 있으면 포함, 없으면 제외
        auth_part = f"{self.database_user}:{self.database_password}@" if self.database_password else f"{self.database_user}@"
        
        # PostgreSQL 연결 URL 구성
        self.database_url = f"postgresql+asyncpg://{auth_part}{self.database_host}:{self.database_port}/{self.database_name}"
        self.sync_database_url = f"postgresql://{auth_part}{self.database_host}:{self.database_port}/{self.database_name}"
        
        self.engine = None
        self.sync_engine = None
        self.async_session_factory = None
        self.sync_session_factory = None
        
    async def initialize(self):
        """비동기 엔진 및 세션 팩토리 초기화"""
        if not self.engine:
            # 비동기 엔진
            self.engine = create_async_engine(
                self.database_url,
                echo=False,
                pool_size=10,
                max_overflow=20
            )
            
            self.async_session_factory = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # 동기 엔진 (호환성용)
            from sqlalchemy import create_engine
            self.sync_engine = create_engine(
                self.sync_database_url,
                echo=False,
                pool_size=5,
                max_overflow=10
            )
            
            self.sync_session_factory = sessionmaker(
                autocommit=False, 
                autoflush=False, 
                bind=self.sync_engine
            )
    
    async def get_session(self) -> AsyncSession:
        """비동기 데이터베이스 세션 반환"""
        if not self.async_session_factory:
            await self.initialize()
        return self.async_session_factory()
    
    def get_sync_session(self):
        """동기 데이터베이스 세션 반환 (기존 코드 호환성)"""
        if not self.sync_session_factory:
            # 동기 초기화
            from sqlalchemy import create_engine
            if not self.sync_engine:
                self.sync_engine = create_engine(
                    self.sync_database_url,
                    echo=False,
                    pool_size=5,
                    max_overflow=10
                )
                self.sync_session_factory = sessionmaker(
                    autocommit=False, 
                    autoflush=False, 
                    bind=self.sync_engine
                )
        return self.sync_session_factory()
    
    async def create_tables(self):
        """테이블 생성"""
        print(f"✅ 데이터베이스 스키마 확인 중 (환경: {self.environment}, DB: {self.database_name})")
    
    async def close(self):
        """연결 종료"""
        if self.engine:
            await self.engine.dispose()
        if self.sync_engine:
            self.sync_engine.dispose()


# ===== 5. 전역 매니저 인스턴스 =====

# 전역 PostgreSQL 데이터베이스 매니저 (단일 DB)
postgresql_db_manager = PostgreSQLDatabaseManager()

async def get_postgresql_db_manager() -> PostgreSQLDatabaseManager:
    """전역 PostgreSQL 데이터베이스 매니저 반환"""
    await postgresql_db_manager.initialize()
    return postgresql_db_manager

async def get_postgresql_db_session() -> AsyncSession:
    """PostgreSQL 데이터베이스 세션 생성 (FastAPI dependency 패턴)"""
    manager = await get_postgresql_db_manager()
    async with manager.get_session() as session:
        try:
            yield session
        finally:
            await session.close()

def get_sync_db_session():
    """동기 PostgreSQL 데이터베이스 세션 (기존 코드 호환성)"""
    session = postgresql_db_manager.get_sync_session()
    try:
        yield session
    finally:
        session.close()


# ===== 6. 유틸리티 함수들 =====

async def setup_postgresql_database():
    """PostgreSQL 데이터베이스 초기 설정"""
    manager = PostgreSQLDatabaseManager()
    print(f"🔧 PostgreSQL 데이터베이스 설정 확인 중 (환경: {manager.environment}, DB: {manager.database_name})...")
    
    await manager.initialize()
    
    # 연결 테스트
    try:
        session = await manager.get_session()
        try:
            result = await session.execute(text("SELECT 1"))
            test_value = result.scalar()
            if test_value == 1:
                print(f"✅ PostgreSQL 연결 성공 (환경: {manager.environment})")
            else:
                print(f"⚠️ PostgreSQL 연결 이상 (환경: {manager.environment})")
        finally:
            await session.close()
    except Exception as e:
        print(f"❌ PostgreSQL 연결 실패: {e}")
        raise
    finally:
        await manager.close()
    
    print(f"✅ PostgreSQL 데이터베이스 설정 완료 (환경: {manager.environment})")

async def create_sample_postgresql_data(user_id: str = "admin"):
    """PostgreSQL용 테스트 샘플 데이터 생성"""
    manager = PostgreSQLDatabaseManager()
    await manager.initialize()
    
    try:
        session = await manager.get_session()
        try:
            # 기존 사용자 확인
            from sqlalchemy import select
            result = await session.execute(select(User).where(User.user_id == user_id))
            existing_user = result.scalar_one_or_none()
            
            if not existing_user:
                # 샘플 사용자 생성
                user = User(
                    user_id=user_id,
                    user_metadata={"name": f"{user_id} 사용자", "created_by": "test"}
                )
                session.add(user)
                await session.commit()
                print(f"✅ 새 사용자 생성: {user_id}")
            else:
                user = existing_user
                print(f"ℹ️ 기존 사용자 사용: {user_id}")
            
            # 샘플 세션 생성
            conv_session = ConversationSession(
                user_id=user.user_id,
                session_id="test_session_001",
                persona_id="yuna",
                current_stage="friend",
                intimacy_level=Decimal('15.0'),
                trust_level=Decimal('20.0')
            )
            session.add(conv_session)
            await session.commit()
            
            print(f"✅ PostgreSQL 샘플 데이터 생성 완료 (user: {user_id})")
            return user, conv_session
        finally:
            await session.close()
    finally:
        await manager.close()


async def test_postgresql_connection():
    """PostgreSQL 연결 테스트"""
    print("🔧 PostgreSQL + pgvector 연결 테스트")
    
    try:
        # 연결 테스트
        await setup_postgresql_database()
        
        # 샘플 데이터 생성
        await create_sample_postgresql_data("admin")
        
        # 데이터 확인
        manager = await get_postgresql_db_manager()
        session = await manager.get_session()
        try:
            # 사용자 수 확인
            user_count_result = await session.execute(text("SELECT COUNT(*) FROM users"))
            user_count = user_count_result.scalar()
            
            # 세션 수 확인
            session_count_result = await session.execute(text("SELECT COUNT(*) FROM conversation_sessions"))
            session_count = session_count_result.scalar()
            
            # pgvector 확장 확인
            vector_result = await session.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
            vector_extension = vector_result.scalar()
            
            print(f"📊 사용자 수: {user_count}, 세션 수: {session_count}")
            print(f"🧮 pgvector 확장: {'활성화됨' if vector_extension else '비활성화됨'}")
            print(f"🏗️ 환경: {manager.environment}, DB: {manager.database_name}")
        finally:
            await session.close()
        
        print("🎉 PostgreSQL + pgvector 연결 테스트 완료!")
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_postgresql_connection())