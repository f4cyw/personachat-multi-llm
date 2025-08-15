-- PersonaChat Database Schema
-- PostgreSQL with pgvector extension for embedding storage

-- Enable pgvector extension for embedding vectors
CREATE EXTENSION IF NOT EXISTS vector;

-- ===== 1. 사용자 및 세션 관리 =====

-- 사용자 테이블
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) UNIQUE NOT NULL, -- 클라이언트에서 제공하는 사용자 ID
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}'::jsonb -- 추가 사용자 정보
);

-- 대화 세션 테이블 (세션별 관계 관리)
CREATE TABLE conversation_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    session_id VARCHAR(255) NOT NULL, -- 클라이언트 세션 ID
    persona_id VARCHAR(100) NOT NULL, -- 사용중인 페르소나 ID
    
    -- 현재 관계 상태
    current_stage VARCHAR(50) NOT NULL DEFAULT 'stranger',
    intimacy_level DECIMAL(5,2) DEFAULT 5.0,
    trust_level DECIMAL(5,2) DEFAULT 10.0,
    affection_level DECIMAL(5,2) DEFAULT 15.0,
    respect_level DECIMAL(5,2) DEFAULT 20.0,
    attraction_level DECIMAL(5,2) DEFAULT 10.0,
    
    -- 세션 메타데이터
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_interaction_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT true,
    
    UNIQUE(user_id, session_id, persona_id)
);

-- ===== 2. 대화 및 메모리 저장 =====

-- 대화 기록 테이블
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES conversation_sessions(id) ON DELETE CASCADE,
    
    -- 사용자 입력
    user_message TEXT NOT NULL,
    user_message_embedding vector(1536), -- OpenAI ada-002 차원
    
    -- 1차 분석 결과
    analysis_primary_emotion VARCHAR(50),
    analysis_secondary_emotion VARCHAR(50),
    analysis_emotion_intensity DECIMAL(3,2),
    analysis_intent VARCHAR(100),
    analysis_topic VARCHAR(100),
    analysis_keywords JSONB, -- 키워드 배열
    analysis_mentioned_topics JSONB,
    
    -- 관계 영향 분석
    intimacy_impact DECIMAL(5,2),
    trust_impact DECIMAL(5,2),
    affection_impact DECIMAL(5,2),
    respect_impact DECIMAL(5,2),
    attraction_impact DECIMAL(5,2),
    impact_reason TEXT,
    
    -- 분석 메타데이터
    requires_memory_storage BOOLEAN DEFAULT false,
    is_important_moment BOOLEAN DEFAULT false,
    triggered_event VARCHAR(100),
    analysis_confidence DECIMAL(3,2),
    
    -- AI 응답
    ai_response TEXT NOT NULL,
    response_tone VARCHAR(50),
    response_style VARCHAR(50),
    emotional_state VARCHAR(50),
    
    -- 응답 세부사항 (JSON으로 저장)
    emotional_expression JSONB,
    dialogue_actions JSONB,
    scene_context JSONB,
    outfit_choice JSONB,
    pose_and_gesture JSONB,
    conversation_hints JSONB,
    inner_thoughts TEXT,
    
    -- 이미지 정보
    image_prompt TEXT,
    image_url TEXT, -- 생성된 이미지 URL (선택사항)
    
    -- 생성 메타데이터
    generation_confidence DECIMAL(3,2),
    used_events JSONB,
    reasoning_trace TEXT,
    
    -- 시간 정보
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 인덱스용
    conversation_date DATE GENERATED ALWAYS AS (created_at::date) STORED
);

-- 메모리 저장소 테이블 (중요한 대화나 이벤트)
CREATE TABLE memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    persona_id VARCHAR(100) NOT NULL,
    
    -- 메모리 정보
    memory_type VARCHAR(50) NOT NULL, -- 'conversation', 'event', 'preference', 'fact'
    title VARCHAR(200),
    content TEXT NOT NULL,
    content_embedding vector(1536),
    
    -- 관련 대화 (선택사항)
    source_conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    
    -- 메타데이터
    importance_score DECIMAL(3,2) DEFAULT 0.5, -- 0.0-1.0
    emotional_valence DECIMAL(3,2) DEFAULT 0.0, -- -1.0(부정) ~ 1.0(긍정)
    context JSONB DEFAULT '{}'::jsonb,
    
    -- 시간 정보
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    memory_date DATE GENERATED ALWAYS AS (created_at::date) STORED,
    
    -- 검색 최적화
    keywords JSONB, -- 키워드 배열
    tags VARCHAR(100)[] -- PostgreSQL 배열
);

-- ===== 3. 비용 추적 시스템 (세션과 독립적) =====

-- LLM API 호출 기록 테이블
CREATE TABLE llm_api_calls (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 호출 정보
    request_id VARCHAR(255) UNIQUE NOT NULL, -- LLM 클라이언트에서 생성
    call_stage INTEGER NOT NULL, -- 1: 분석, 2: 생성
    
    -- 사용자/세션 정보 (선택적 - 삭제되어도 비용 기록은 유지)
    user_id VARCHAR(255), -- REFERENCES 없음 - 사용자 삭제해도 비용 기록 유지
    session_id VARCHAR(255), -- 세션 삭제해도 비용 기록 유지
    conversation_id UUID, -- 대화 삭제해도 비용 기록 유지
    
    -- 모델 정보
    provider VARCHAR(50) NOT NULL, -- openai, anthropic, gemini 등
    model_name VARCHAR(100) NOT NULL,
    
    -- 토큰 및 비용 정보
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens INTEGER GENERATED ALWAYS AS (input_tokens + output_tokens) STORED,
    
    -- 비용 정보
    cost_per_input_token DECIMAL(12, 9) NOT NULL, -- 매우 정밀한 비용
    cost_per_output_token DECIMAL(12, 9) NOT NULL,
    input_cost DECIMAL(10, 6) GENERATED ALWAYS AS (input_tokens * cost_per_input_token) STORED,
    output_cost DECIMAL(10, 6) GENERATED ALWAYS AS (output_tokens * cost_per_output_token) STORED,
    total_cost DECIMAL(10, 6) GENERATED ALWAYS AS (input_cost + output_cost) STORED,
    
    -- 성능 정보
    processing_time_ms INTEGER,
    
    -- 요청/응답 정보 (디버깅용)
    request_data JSONB, -- 요청 데이터 (민감 정보 제외)
    response_success BOOLEAN NOT NULL,
    error_message TEXT,
    
    -- 시간 정보
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    call_date DATE GENERATED ALWAYS AS (created_at::date) STORED
);

-- 일일 비용 요약 테이블 (성능 최적화용)
CREATE TABLE daily_cost_summary (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 날짜/사용자
    summary_date DATE NOT NULL,
    user_id VARCHAR(255), -- NULL이면 전체 시스템 요약
    
    -- 모델별 통계
    provider VARCHAR(50) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    
    -- 집계 정보
    total_calls INTEGER NOT NULL DEFAULT 0,
    stage_1_calls INTEGER NOT NULL DEFAULT 0, -- 1차 분석 호출수
    stage_2_calls INTEGER NOT NULL DEFAULT 0, -- 2차 생성 호출수
    
    total_input_tokens BIGINT NOT NULL DEFAULT 0,
    total_output_tokens BIGINT NOT NULL DEFAULT 0,
    total_tokens BIGINT NOT NULL DEFAULT 0,
    
    total_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    stage_1_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    stage_2_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    
    -- 메타데이터
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(summary_date, user_id, provider, model_name)
);

-- ===== 4. 인덱스 생성 =====

-- 사용자 관련 인덱스
CREATE INDEX idx_users_user_id ON users(user_id);

-- 세션 관련 인덱스
CREATE INDEX idx_sessions_user_session ON conversation_sessions(user_id, session_id);
CREATE INDEX idx_sessions_persona ON conversation_sessions(persona_id);
CREATE INDEX idx_sessions_active ON conversation_sessions(is_active, last_interaction_at);

-- 대화 관련 인덱스
CREATE INDEX idx_conversations_session ON conversations(session_id);
CREATE INDEX idx_conversations_date ON conversations(conversation_date);
CREATE INDEX idx_conversations_keywords ON conversations USING GIN(analysis_keywords);
CREATE INDEX idx_conversations_embedding ON conversations USING ivfflat (user_message_embedding vector_cosine_ops);

-- 메모리 관련 인덱스
CREATE INDEX idx_memories_user_persona ON memories(user_id, persona_id);
CREATE INDEX idx_memories_type ON memories(memory_type);
CREATE INDEX idx_memories_importance ON memories(importance_score DESC);
CREATE INDEX idx_memories_date ON memories(memory_date);
CREATE INDEX idx_memories_keywords ON memories USING GIN(keywords);
CREATE INDEX idx_memories_tags ON memories USING GIN(tags);
CREATE INDEX idx_memories_embedding ON memories USING ivfflat (content_embedding vector_cosine_ops);

-- 비용 추적 관련 인덱스
CREATE INDEX idx_llm_calls_date ON llm_api_calls(call_date);
CREATE INDEX idx_llm_calls_user ON llm_api_calls(user_id, call_date);
CREATE INDEX idx_llm_calls_provider ON llm_api_calls(provider, model_name, call_date);
CREATE INDEX idx_llm_calls_stage ON llm_api_calls(call_stage, call_date);
CREATE INDEX idx_llm_calls_conversation ON llm_api_calls(conversation_id);

-- 일일 요약 관련 인덱스
CREATE INDEX idx_daily_summary_date ON daily_cost_summary(summary_date);
CREATE INDEX idx_daily_summary_user ON daily_cost_summary(user_id, summary_date);
CREATE INDEX idx_daily_summary_provider ON daily_cost_summary(provider, model_name, summary_date);

-- ===== 5. 트리거 함수 (자동 업데이트) =====

-- 세션 업데이트 트리거
CREATE OR REPLACE FUNCTION update_session_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    NEW.last_interaction_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_session_update
    BEFORE UPDATE ON conversation_sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_session_timestamp();

-- 일일 요약 업데이트 트리거
CREATE OR REPLACE FUNCTION update_daily_cost_summary()
RETURNS TRIGGER AS $$
BEGIN
    -- 사용자별 일일 요약 업데이트
    INSERT INTO daily_cost_summary (
        summary_date, user_id, provider, model_name,
        total_calls, 
        stage_1_calls, 
        stage_2_calls,
        total_input_tokens, 
        total_output_tokens, 
        total_tokens,
        total_cost,
        stage_1_cost,
        stage_2_cost
    )
    VALUES (
        NEW.call_date,
        NEW.user_id,
        NEW.provider,
        NEW.model_name,
        1,
        CASE WHEN NEW.call_stage = 1 THEN 1 ELSE 0 END,
        CASE WHEN NEW.call_stage = 2 THEN 1 ELSE 0 END,
        NEW.input_tokens,
        NEW.output_tokens,
        NEW.total_tokens,
        NEW.total_cost,
        CASE WHEN NEW.call_stage = 1 THEN NEW.total_cost ELSE 0 END,
        CASE WHEN NEW.call_stage = 2 THEN NEW.total_cost ELSE 0 END
    )
    ON CONFLICT (summary_date, user_id, provider, model_name)
    DO UPDATE SET
        total_calls = daily_cost_summary.total_calls + 1,
        stage_1_calls = daily_cost_summary.stage_1_calls + 
            CASE WHEN NEW.call_stage = 1 THEN 1 ELSE 0 END,
        stage_2_calls = daily_cost_summary.stage_2_calls + 
            CASE WHEN NEW.call_stage = 2 THEN 1 ELSE 0 END,
        total_input_tokens = daily_cost_summary.total_input_tokens + NEW.input_tokens,
        total_output_tokens = daily_cost_summary.total_output_tokens + NEW.output_tokens,
        total_tokens = daily_cost_summary.total_tokens + NEW.total_tokens,
        total_cost = daily_cost_summary.total_cost + NEW.total_cost,
        stage_1_cost = daily_cost_summary.stage_1_cost + 
            CASE WHEN NEW.call_stage = 1 THEN NEW.total_cost ELSE 0 END,
        stage_2_cost = daily_cost_summary.stage_2_cost + 
            CASE WHEN NEW.call_stage = 2 THEN NEW.total_cost ELSE 0 END,
        updated_at = CURRENT_TIMESTAMP;
    
    -- 전체 시스템 일일 요약 업데이트 (user_id = NULL)
    INSERT INTO daily_cost_summary (
        summary_date, user_id, provider, model_name,
        total_calls, stage_1_calls, stage_2_calls,
        total_input_tokens, total_output_tokens, total_tokens,
        total_cost, stage_1_cost, stage_2_cost
    )
    VALUES (
        NEW.call_date, NULL, NEW.provider, NEW.model_name,
        1,
        CASE WHEN NEW.call_stage = 1 THEN 1 ELSE 0 END,
        CASE WHEN NEW.call_stage = 2 THEN 1 ELSE 0 END,
        NEW.input_tokens, NEW.output_tokens, NEW.total_tokens,
        NEW.total_cost,
        CASE WHEN NEW.call_stage = 1 THEN NEW.total_cost ELSE 0 END,
        CASE WHEN NEW.call_stage = 2 THEN NEW.total_cost ELSE 0 END
    )
    ON CONFLICT (summary_date, user_id, provider, model_name)
    DO UPDATE SET
        total_calls = daily_cost_summary.total_calls + 1,
        stage_1_calls = daily_cost_summary.stage_1_calls + 
            CASE WHEN NEW.call_stage = 1 THEN 1 ELSE 0 END,
        stage_2_calls = daily_cost_summary.stage_2_calls + 
            CASE WHEN NEW.call_stage = 2 THEN 1 ELSE 0 END,
        total_input_tokens = daily_cost_summary.total_input_tokens + NEW.input_tokens,
        total_output_tokens = daily_cost_summary.total_output_tokens + NEW.output_tokens,
        total_tokens = daily_cost_summary.total_tokens + NEW.total_tokens,
        total_cost = daily_cost_summary.total_cost + NEW.total_cost,
        stage_1_cost = daily_cost_summary.stage_1_cost + 
            CASE WHEN NEW.call_stage = 1 THEN NEW.total_cost ELSE 0 END,
        stage_2_cost = daily_cost_summary.stage_2_cost + 
            CASE WHEN NEW.call_stage = 2 THEN NEW.total_cost ELSE 0 END,
        updated_at = CURRENT_TIMESTAMP;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_daily_summary
    AFTER INSERT ON llm_api_calls
    FOR EACH ROW
    EXECUTE FUNCTION update_daily_cost_summary();

-- ===== 6. 유용한 뷰 생성 =====

-- 최근 대화 뷰 (임베딩 검색 최적화)
CREATE VIEW recent_conversations AS
SELECT 
    c.*,
    cs.user_id,
    cs.persona_id,
    cs.session_id as session_identifier
FROM conversations c
JOIN conversation_sessions cs ON c.session_id = cs.id
WHERE c.created_at >= CURRENT_TIMESTAMP - INTERVAL '30 days';

-- 사용자별 비용 요약 뷰
CREATE VIEW user_cost_summary AS
SELECT 
    user_id,
    provider,
    model_name,
    SUM(total_calls) as total_calls,
    SUM(total_input_tokens) as total_input_tokens,
    SUM(total_output_tokens) as total_output_tokens,
    SUM(total_cost) as total_cost,
    SUM(stage_1_cost) as analysis_cost,
    SUM(stage_2_cost) as generation_cost,
    MIN(summary_date) as first_usage_date,
    MAX(summary_date) as last_usage_date
FROM daily_cost_summary
WHERE user_id IS NOT NULL
GROUP BY user_id, provider, model_name;

-- 메모리 검색 뷰 (키워드 + 임베딩 혼합 검색용)
CREATE VIEW searchable_memories AS
SELECT 
    m.*,
    COALESCE(array_to_string(m.tags, ' '), '') || ' ' || 
    COALESCE((m.keywords->>0), '') || ' ' ||
    m.title || ' ' || 
    m.content as search_text
FROM memories m
WHERE importance_score > 0.3; -- 중요도 필터링