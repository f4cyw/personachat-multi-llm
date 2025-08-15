-- PersonaChat PostgreSQL + pgvector 스키마
-- 단일 DB, 멀티 사용자 구조

-- pgvector 확장 활성화
CREATE EXTENSION IF NOT EXISTS vector;

-- ===== 1. 사용자 및 세션 관리 =====

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    user_metadata JSONB DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS conversation_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) REFERENCES users(user_id) ON DELETE CASCADE NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    persona_id VARCHAR(100) NOT NULL,
    
    -- 관계 상태
    current_stage VARCHAR(50) NOT NULL DEFAULT 'stranger',
    intimacy_level DECIMAL(5,2) DEFAULT 5.0,
    trust_level DECIMAL(5,2) DEFAULT 10.0,
    affection_level DECIMAL(5,2) DEFAULT 15.0,
    respect_level DECIMAL(5,2) DEFAULT 20.0,
    attraction_level DECIMAL(5,2) DEFAULT 10.0,
    
    -- 메타데이터
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_interaction_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);

-- ===== 2. 대화 및 메모리 저장 =====

CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES conversation_sessions(id) ON DELETE CASCADE NOT NULL,
    
    -- 사용자 입력
    user_message TEXT NOT NULL,
    user_message_embedding VECTOR(1536),  -- OpenAI embedding 차원
    
    -- 1차 분석 결과
    analysis_primary_emotion VARCHAR(50),
    analysis_secondary_emotion VARCHAR(50),
    analysis_emotion_intensity DECIMAL(3,2),
    analysis_intent VARCHAR(100),
    analysis_topic VARCHAR(100),
    analysis_keywords JSONB,
    analysis_mentioned_topics JSONB,
    
    -- 관계 영향 분석
    intimacy_impact DECIMAL(5,2),
    trust_impact DECIMAL(5,2),
    affection_impact DECIMAL(5,2),
    respect_impact DECIMAL(5,2),
    attraction_impact DECIMAL(5,2),
    impact_reason TEXT,
    
    -- 분석 메타데이터
    requires_memory_storage BOOLEAN DEFAULT FALSE,
    is_important_moment BOOLEAN DEFAULT FALSE,
    triggered_event VARCHAR(100),
    analysis_confidence DECIMAL(3,2),
    
    -- AI 응답
    ai_response TEXT NOT NULL,
    response_tone VARCHAR(50),
    response_style VARCHAR(50),
    emotional_state VARCHAR(50),
    
    -- 응답 세부사항
    emotional_expression JSONB,
    dialogue_actions JSONB,
    scene_context JSONB,
    outfit_choice JSONB,
    pose_and_gesture JSONB,
    conversation_hints JSONB,
    inner_thoughts TEXT,
    
    -- 이미지 정보
    image_prompt TEXT,
    image_url TEXT,
    
    -- 생성 메타데이터
    generation_confidence DECIMAL(3,2),
    used_events JSONB,
    reasoning_trace TEXT,
    
    -- 시간 정보
    created_at TIMESTAMPTZ DEFAULT NOW(),
    conversation_date DATE DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) REFERENCES users(user_id) ON DELETE CASCADE NOT NULL,
    persona_id VARCHAR(100) NOT NULL,
    
    -- 메모리 정보
    memory_type VARCHAR(50) NOT NULL,  -- 'conversation', 'event', 'preference', 'fact'
    title VARCHAR(200),
    content TEXT NOT NULL,
    content_embedding VECTOR(1536),
    
    -- 관련 대화
    source_conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    
    -- 메타데이터
    importance_score DECIMAL(3,2) DEFAULT 0.5,  -- 0.0-1.0
    emotional_valence DECIMAL(3,2) DEFAULT 0.0,  -- -1.0 ~ 1.0
    context JSONB DEFAULT '{}',
    
    -- 시간 정보
    created_at TIMESTAMPTZ DEFAULT NOW(),
    memory_date DATE DEFAULT CURRENT_DATE,
    
    -- 검색 최적화
    keywords JSONB,
    tags TEXT[]
);

-- ===== 3. 비용 추적 시스템 =====

CREATE TABLE IF NOT EXISTS llm_api_calls (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 호출 정보
    request_id VARCHAR(255) UNIQUE NOT NULL,
    call_stage INTEGER NOT NULL,  -- 1: 분석, 2: 생성
    
    -- 사용자/세션 정보 (optional - 삭제되어도 비용 기록은 유지)
    user_id VARCHAR(255),  -- NO FK - 사용자 삭제해도 비용 기록 유지
    session_id VARCHAR(255),
    conversation_id UUID,
    
    -- 모델 정보
    provider VARCHAR(50) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    
    -- 토큰 및 비용 정보
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens INTEGER NOT NULL DEFAULT 0,
    
    -- 비용 정보 (매우 정밀한 decimal)
    cost_per_input_token DECIMAL(12, 9) NOT NULL,
    cost_per_output_token DECIMAL(12, 9) NOT NULL,
    input_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    output_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    total_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    
    -- 성능 정보
    processing_time_ms INTEGER,
    
    -- 요청/응답 정보
    request_data JSONB,  -- 민감정보 제외한 요청 데이터
    response_success BOOLEAN NOT NULL,
    error_message TEXT,
    
    -- 시간 정보
    created_at TIMESTAMPTZ DEFAULT NOW(),
    call_date DATE DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS daily_cost_summary (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 날짜/사용자
    summary_date DATE NOT NULL,
    user_id VARCHAR(255),  -- NULL이면 전체 시스템 요약
    
    -- 모델별 통계
    provider VARCHAR(50) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    
    -- 집계 정보
    total_calls INTEGER NOT NULL DEFAULT 0,
    stage_1_calls INTEGER NOT NULL DEFAULT 0,
    stage_2_calls INTEGER NOT NULL DEFAULT 0,
    
    total_input_tokens BIGINT NOT NULL DEFAULT 0,
    total_output_tokens BIGINT NOT NULL DEFAULT 0,
    total_tokens BIGINT NOT NULL DEFAULT 0,
    
    total_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    stage_1_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    stage_2_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    
    -- 메타데이터
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ===== 4. 인덱스 설정 =====

-- 사용자 및 세션 인덱스
CREATE INDEX IF NOT EXISTS idx_sessions_user_session ON conversation_sessions(user_id, session_id);
CREATE INDEX IF NOT EXISTS idx_sessions_persona ON conversation_sessions(persona_id);
CREATE INDEX IF NOT EXISTS idx_sessions_active ON conversation_sessions(is_active, last_interaction_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_sessions_unique ON conversation_sessions(user_id, session_id, persona_id);

-- 대화 인덱스
CREATE INDEX IF NOT EXISTS idx_conversations_session ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_conversations_date ON conversations(conversation_date);
CREATE INDEX IF NOT EXISTS idx_conversations_keywords ON conversations USING gin(analysis_keywords);
CREATE INDEX IF NOT EXISTS idx_conversations_embedding ON conversations USING ivfflat(user_message_embedding);

-- 메모리 인덱스
CREATE INDEX IF NOT EXISTS idx_memories_user_persona ON memories(user_id, persona_id);
CREATE INDEX IF NOT EXISTS idx_memories_type ON memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_memories_importance ON memories(importance_score);
CREATE INDEX IF NOT EXISTS idx_memories_date ON memories(memory_date);
CREATE INDEX IF NOT EXISTS idx_memories_keywords ON memories USING gin(keywords);
CREATE INDEX IF NOT EXISTS idx_memories_tags ON memories USING gin(tags);
CREATE INDEX IF NOT EXISTS idx_memories_embedding ON memories USING ivfflat(content_embedding);

-- API 호출 인덱스
CREATE INDEX IF NOT EXISTS idx_llm_calls_date ON llm_api_calls(call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_user ON llm_api_calls(user_id, call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_provider ON llm_api_calls(provider, model_name, call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_stage ON llm_api_calls(call_stage, call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_conversation ON llm_api_calls(conversation_id);

-- 일일 요약 인덱스
CREATE INDEX IF NOT EXISTS idx_daily_summary_date ON daily_cost_summary(summary_date);
CREATE INDEX IF NOT EXISTS idx_daily_summary_user ON daily_cost_summary(user_id, summary_date);
CREATE INDEX IF NOT EXISTS idx_daily_summary_provider ON daily_cost_summary(provider, model_name, summary_date);
CREATE UNIQUE INDEX IF NOT EXISTS idx_daily_summary_unique ON daily_cost_summary(summary_date, user_id, provider, model_name);

-- ===== 5. 트리거 및 함수 =====

-- total_tokens 자동 계산 트리거
CREATE OR REPLACE FUNCTION update_llm_call_totals()
RETURNS TRIGGER AS $$
BEGIN
    NEW.total_tokens = NEW.input_tokens + NEW.output_tokens;
    NEW.input_cost = NEW.input_tokens * NEW.cost_per_input_token;
    NEW.output_cost = NEW.output_tokens * NEW.cost_per_output_token;
    NEW.total_cost = NEW.input_cost + NEW.output_cost;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_llm_call_totals
    BEFORE INSERT OR UPDATE ON llm_api_calls
    FOR EACH ROW
    EXECUTE FUNCTION update_llm_call_totals();