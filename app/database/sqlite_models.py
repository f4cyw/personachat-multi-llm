"""
SQLite용 데이터베이스 모델 정의
사용자별 SQLite 데이터베이스 지원
"""

import os
import json
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from uuid import uuid4, UUID
from decimal import Decimal

from sqlalchemy import (
    Column, String, Text, Integer, Boolean, DateTime, Date, 
    DECIMAL, ForeignKey, Index, JSON,
    create_engine, text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func

Base = declarative_base()

# ===== 1. 사용자 및 세션 관리 =====

class User(Base):
    """사용자 테이블"""
    __tablename__ = 'users'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    user_metadata = Column(JSON, default=dict)
    
    # 관계
    sessions = relationship("ConversationSession", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("Memory", back_populates="user", cascade="all, delete-orphan")


class ConversationSession(Base):
    """대화 세션 테이블"""
    __tablename__ = 'conversation_sessions'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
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
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    last_interaction_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # 관계
    user = relationship("User", back_populates="sessions")
    conversations = relationship("Conversation", back_populates="session", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_sessions_user_session', 'user_id', 'session_id'),
        Index('idx_sessions_persona', 'persona_id'),
        Index('idx_sessions_active', 'is_active', 'last_interaction_at'),
    )


# ===== 2. 대화 및 메모리 저장 =====

class Conversation(Base):
    """대화 기록 테이블"""
    __tablename__ = 'conversations'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    session_id = Column(String, ForeignKey('conversation_sessions.id', ondelete='CASCADE'), nullable=False)
    
    # 사용자 입력
    user_message = Column(Text, nullable=False)
    user_message_embedding = Column(Text)  # JSON 배열로 저장
    
    # 1차 분석 결과
    analysis_primary_emotion = Column(String(50))
    analysis_secondary_emotion = Column(String(50))
    analysis_emotion_intensity = Column(DECIMAL(3,2))
    analysis_intent = Column(String(100))
    analysis_topic = Column(String(100))
    analysis_keywords = Column(JSON)
    analysis_mentioned_topics = Column(JSON)
    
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
    emotional_expression = Column(JSON)
    dialogue_actions = Column(JSON)
    scene_context = Column(JSON)
    outfit_choice = Column(JSON)
    pose_and_gesture = Column(JSON)
    conversation_hints = Column(JSON)
    inner_thoughts = Column(Text)
    
    # 이미지 정보
    image_prompt = Column(Text)
    image_url = Column(Text)
    
    # 생성 메타데이터
    generation_confidence = Column(DECIMAL(3,2))
    used_events = Column(JSON)
    reasoning_trace = Column(Text)
    
    # 시간 정보
    created_at = Column(DateTime, default=datetime.utcnow)
    conversation_date = Column(Date, default=date.today)
    
    # 관계
    session = relationship("ConversationSession", back_populates="conversations")
    
    __table_args__ = (
        Index('idx_conversations_session', 'session_id'),
        Index('idx_conversations_date', 'conversation_date'),
    )


class Memory(Base):
    """메모리 저장소 테이블"""
    __tablename__ = 'memories'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(255), ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    persona_id = Column(String(100), nullable=False)
    
    # 메모리 정보
    memory_type = Column(String(50), nullable=False)  # 'conversation', 'event', 'preference', 'fact'
    title = Column(String(200))
    content = Column(Text, nullable=False)
    content_embedding = Column(Text)  # JSON 배열로 저장
    
    # 관련 대화
    source_conversation_id = Column(String, ForeignKey('conversations.id', ondelete='SET NULL'))
    
    # 메타데이터
    importance_score = Column(DECIMAL(3,2), default=0.5)  # 0.0-1.0
    emotional_valence = Column(DECIMAL(3,2), default=0.0)  # -1.0 ~ 1.0
    context = Column(JSON, default=dict)
    
    # 시간 정보
    created_at = Column(DateTime, default=datetime.utcnow)
    memory_date = Column(Date, default=date.today)
    
    # 검색 최적화
    keywords = Column(JSON)
    tags = Column(JSON)  # JSON 배열로 저장
    
    # 관계
    user = relationship("User", back_populates="memories")
    source_conversation = relationship("Conversation")
    
    __table_args__ = (
        Index('idx_memories_user_persona', 'user_id', 'persona_id'),
        Index('idx_memories_type', 'memory_type'),
        Index('idx_memories_importance', 'importance_score'),
        Index('idx_memories_date', 'memory_date'),
    )


# ===== 3. 비용 추적 시스템 =====

class LLMAPICall(Base):
    """LLM API 호출 기록 테이블"""
    __tablename__ = 'llm_api_calls'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    
    # 호출 정보
    request_id = Column(String(255), unique=True, nullable=False)
    call_stage = Column(Integer, nullable=False)  # 1: 분석, 2: 생성
    
    # 사용자/세션 정보 (optional - 삭제되어도 비용 기록은 유지)
    user_id = Column(String(255))  # NO FK - 사용자 삭제해도 비용 기록 유지
    session_id = Column(String(255))
    conversation_id = Column(String)
    
    # 모델 정보
    provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    
    # 토큰 및 비용 정보
    input_tokens = Column(Integer, nullable=False, default=0)
    output_tokens = Column(Integer, nullable=False, default=0)
    
    # 비용 정보 (매우 정밀한 decimal)
    cost_per_input_token = Column(DECIMAL(12, 9), nullable=False)
    cost_per_output_token = Column(DECIMAL(12, 9), nullable=False)
    
    # 성능 정보
    processing_time_ms = Column(Integer)
    
    # 요청/응답 정보
    request_data = Column(JSON)  # 민감정보 제외한 요청 데이터
    response_success = Column(Boolean, nullable=False)
    error_message = Column(Text)
    
    # 시간 정보
    created_at = Column(DateTime, default=datetime.utcnow)
    call_date = Column(Date, default=date.today)
    
    @property
    def total_tokens(self):
        return self.input_tokens + self.output_tokens
    
    @property
    def input_cost(self):
        return float(self.input_tokens * self.cost_per_input_token)
    
    @property
    def output_cost(self):
        return float(self.output_tokens * self.cost_per_output_token)
    
    @property
    def total_cost(self):
        return self.input_cost + self.output_cost
    
    __table_args__ = (
        Index('idx_llm_calls_date', 'call_date'),
        Index('idx_llm_calls_user', 'user_id', 'call_date'),
        Index('idx_llm_calls_provider', 'provider', 'model_name', 'call_date'),
        Index('idx_llm_calls_stage', 'call_stage', 'call_date'),
        Index('idx_llm_calls_conversation', 'conversation_id'),
    )


class DailyCostSummary(Base):
    """일일 비용 요약 테이블"""
    __tablename__ = 'daily_cost_summary'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    
    # 날짜/사용자
    summary_date = Column(Date, nullable=False)
    user_id = Column(String(255))  # NULL이면 전체 시스템 요약
    
    # 모델별 통계
    provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    
    # 집계 정보
    total_calls = Column(Integer, nullable=False, default=0)
    stage_1_calls = Column(Integer, nullable=False, default=0)
    stage_2_calls = Column(Integer, nullable=False, default=0)
    
    total_input_tokens = Column(Integer, nullable=False, default=0)
    total_output_tokens = Column(Integer, nullable=False, default=0)
    total_tokens = Column(Integer, nullable=False, default=0)
    
    total_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    stage_1_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    stage_2_cost = Column(DECIMAL(10, 6), nullable=False, default=0)
    
    # 메타데이터
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_daily_summary_date', 'summary_date'),
        Index('idx_daily_summary_user', 'user_id', 'summary_date'),
        Index('idx_daily_summary_provider', 'provider', 'model_name', 'summary_date'),
    )


# ===== 4. 사용자별 데이터베이스 연결 설정 =====

class UserDatabaseManager:
    """사용자별 SQLite 데이터베이스 관리"""
    
    def __init__(self, base_path: str = "data/users"):
        self.base_path = base_path
        self.engines = {}  # 사용자별 엔진 캐시
        self.sessions = {}  # 사용자별 세션 팩토리 캐시
        
    def get_user_db_path(self, user_id: str) -> str:
        """사용자별 데이터베이스 파일 경로 반환"""
        user_dir = os.path.join(self.base_path, user_id)
        os.makedirs(user_dir, exist_ok=True)
        return os.path.join(user_dir, f"{user_id}.db")
    
    def get_engine(self, user_id: str):
        """사용자별 SQLite 엔진 반환"""
        if user_id not in self.engines:
            db_path = self.get_user_db_path(user_id)
            database_url = f"sqlite:///{db_path}"
            
            engine = create_engine(
                database_url,
                echo=False,  # SQL 로깅 비활성화
                connect_args={"check_same_thread": False}  # SQLite 멀티스레드 지원
            )
            
            self.engines[user_id] = engine
        
        return self.engines[user_id]
    
    def get_session_factory(self, user_id: str):
        """사용자별 세션 팩토리 반환"""
        if user_id not in self.sessions:
            engine = self.get_engine(user_id)
            self.sessions[user_id] = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        return self.sessions[user_id]
    
    def get_session(self, user_id: str):
        """사용자별 데이터베이스 세션 반환"""
        SessionLocal = self.get_session_factory(user_id)
        return SessionLocal()
    
    def create_tables(self, user_id: str):
        """사용자별 테이블 생성"""
        engine = self.get_engine(user_id)
        Base.metadata.create_all(bind=engine)
        print(f"✅ 사용자 {user_id} 테이블 생성 완료")
    
    def execute_schema(self, user_id: str, schema_file: str):
        """스키마 파일 실행"""
        if not os.path.exists(schema_file):
            print(f"❌ 스키마 파일을 찾을 수 없습니다: {schema_file}")
            return
        
        engine = self.get_engine(user_id)
        
        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        
        # SQL 실행 (SQLite는 여러 구문을 한 번에 실행할 수 있음)
        with engine.connect() as conn:
            try:
                # 세미콜론으로 분리하여 실행
                statements = [stmt.strip() for stmt in schema_sql.split(';') if stmt.strip()]
                for statement in statements:
                    if statement:
                        conn.execute(text(statement))
                conn.commit()
                print(f"✅ 사용자 {user_id} 스키마 적용 완료")
            except Exception as e:
                print(f"❌ 스키마 적용 실패: {e}")
                conn.rollback()
    
    def close_user_connections(self, user_id: str):
        """특정 사용자의 연결 종료"""
        if user_id in self.engines:
            self.engines[user_id].dispose()
            del self.engines[user_id]
        if user_id in self.sessions:
            del self.sessions[user_id]
    
    def close_all_connections(self):
        """모든 연결 종료"""
        for engine in self.engines.values():
            engine.dispose()
        self.engines.clear()
        self.sessions.clear()


# ===== 5. 전역 매니저 인스턴스 =====

# 전역 사용자 데이터베이스 매니저
user_db_manager = UserDatabaseManager()

def get_user_db_manager() -> UserDatabaseManager:
    """전역 사용자 데이터베이스 매니저 반환"""
    return user_db_manager

def get_user_db_session(user_id: str):
    """사용자별 데이터베이스 세션 생성 (FastAPI dependency 패턴)"""
    db = user_db_manager.get_session(user_id)
    try:
        yield db
    finally:
        db.close()


# ===== 6. 유틸리티 함수들 =====

def setup_user_database(user_id: str):
    """사용자 데이터베이스 초기 설정"""
    print(f"🔧 사용자 {user_id} 데이터베이스 설정 중...")
    
    # 테이블 생성
    user_db_manager.create_tables(user_id)
    
    # 스키마 적용 (트리거, 뷰 등)
    schema_file = os.path.join(os.path.dirname(__file__), '..', '..', 'database', 'sqlite_schema.sql')
    if os.path.exists(schema_file):
        user_db_manager.execute_schema(user_id, schema_file)
    
    print(f"✅ 사용자 {user_id} 데이터베이스 설정 완료")

def create_sample_data(user_id: str):
    """테스트용 샘플 데이터 생성"""
    with user_db_manager.get_session(user_id) as session:
        # 샘플 사용자 생성
        user = User(
            user_id=user_id,
            user_metadata={"name": f"{user_id} 사용자", "created_by": "test"}
        )
        session.add(user)
        session.commit()
        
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
        session.commit()
        
        print(f"✅ 사용자 {user_id} 샘플 데이터 생성 완료")
        return user, conv_session


if __name__ == "__main__":
    # 테스트 실행
    print("🔧 사용자별 SQLite 데이터베이스 테스트")
    
    test_user_id = "admin"
    
    try:
        # 사용자 데이터베이스 설정
        setup_user_database(test_user_id)
        
        # 샘플 데이터 생성
        create_sample_data(test_user_id)
        
        # 데이터 확인
        with user_db_manager.get_session(test_user_id) as session:
            user_count = session.query(User).count()
            session_count = session.query(ConversationSession).count()
            print(f"📊 사용자 수: {user_count}, 세션 수: {session_count}")
        
        print("🎉 사용자별 SQLite 데이터베이스 테스트 완료!")
        
    except Exception as e:
        print(f"❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 연결 정리
        user_db_manager.close_all_connections()