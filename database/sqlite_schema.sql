-- SQLite용 데이터베이스 스키마
-- PersonaChat 프로젝트용 사용자별 SQLite 데이터베이스

-- SQLite 설정
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ===== 1. 사용자 및 세션 관리 =====

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT UNIQUE NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    user_metadata JSON DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS conversation_sessions (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    persona_id TEXT NOT NULL,
    
    -- 관계 상태
    current_stage TEXT NOT NULL DEFAULT 'stranger',
    intimacy_level DECIMAL(5,2) DEFAULT 5.0,
    trust_level DECIMAL(5,2) DEFAULT 10.0,
    affection_level DECIMAL(5,2) DEFAULT 15.0,
    respect_level DECIMAL(5,2) DEFAULT 20.0,
    attraction_level DECIMAL(5,2) DEFAULT 10.0,
    
    -- 메타데이터
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_interaction_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1,
    
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE(user_id, session_id, persona_id)
);

-- ===== 2. 대화 및 메모리 저장 =====

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    session_id TEXT NOT NULL,
    
    -- 사용자 입력
    user_message TEXT NOT NULL,
    user_message_embedding TEXT, -- JSON 배열로 저장
    
    -- 1차 분석 결과
    analysis_primary_emotion TEXT,
    analysis_secondary_emotion TEXT,
    analysis_emotion_intensity DECIMAL(3,2),
    analysis_intent TEXT,
    analysis_topic TEXT,
    analysis_keywords JSON,
    analysis_mentioned_topics JSON,
    
    -- 관계 영향 분석
    intimacy_impact DECIMAL(5,2),
    trust_impact DECIMAL(5,2),
    affection_impact DECIMAL(5,2),
    respect_impact DECIMAL(5,2),
    attraction_impact DECIMAL(5,2),
    impact_reason TEXT,
    
    -- 분석 메타데이터
    requires_memory_storage BOOLEAN DEFAULT 0,
    is_important_moment BOOLEAN DEFAULT 0,
    triggered_event TEXT,
    analysis_confidence DECIMAL(3,2),
    
    -- AI 응답
    ai_response TEXT NOT NULL,
    response_tone TEXT,
    response_style TEXT,
    emotional_state TEXT,
    
    -- 응답 세부사항 (JSON으로 저장)
    emotional_expression JSON,
    dialogue_actions JSON,
    scene_context JSON,
    outfit_choice JSON,
    pose_and_gesture JSON,
    conversation_hints JSON,
    inner_thoughts TEXT,
    
    -- 이미지 정보
    image_prompt TEXT,
    image_url TEXT,
    
    -- 생성 메타데이터
    generation_confidence DECIMAL(3,2),
    used_events JSON,
    reasoning_trace TEXT,
    
    -- 시간 정보
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    conversation_date DATE DEFAULT (date('now')),
    
    FOREIGN KEY (session_id) REFERENCES conversation_sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL,
    persona_id TEXT NOT NULL,
    
    -- 메모리 정보
    memory_type TEXT NOT NULL, -- 'conversation', 'event', 'preference', 'fact'
    title TEXT,
    content TEXT NOT NULL,
    content_embedding TEXT, -- JSON 배열로 저장
    
    -- 관련 대화
    source_conversation_id TEXT,
    
    -- 메타데이터
    importance_score DECIMAL(3,2) DEFAULT 0.5, -- 0.0-1.0
    emotional_valence DECIMAL(3,2) DEFAULT 0.0, -- -1.0 ~ 1.0
    context JSON DEFAULT '{}',
    
    -- 시간 정보
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    memory_date DATE DEFAULT (date('now')),
    
    -- 검색 최적화
    keywords JSON,
    tags JSON, -- JSON 배열로 저장
    
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (source_conversation_id) REFERENCES conversations(id) ON DELETE SET NULL
);

-- ===== 3. 비용 추적 시스템 =====

CREATE TABLE IF NOT EXISTS llm_api_calls (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    
    -- 호출 정보
    request_id TEXT UNIQUE NOT NULL,
    call_stage INTEGER NOT NULL, -- 1: 분석, 2: 생성
    
    -- 사용자/세션 정보 (optional - 삭제되어도 비용 기록은 유지)
    user_id TEXT, -- NO FK - 사용자 삭제해도 비용 기록 유지
    session_id TEXT,
    conversation_id TEXT,
    
    -- 모델 정보
    provider TEXT NOT NULL,
    model_name TEXT NOT NULL,
    
    -- 토큰 및 비용 정보
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens INTEGER GENERATED ALWAYS AS (input_tokens + output_tokens) STORED,
    
    -- 비용 정보 (매우 정밀한 decimal)
    cost_per_input_token DECIMAL(12, 9) NOT NULL,
    cost_per_output_token DECIMAL(12, 9) NOT NULL,
    input_cost DECIMAL(10, 6) GENERATED ALWAYS AS (input_tokens * cost_per_input_token) STORED,
    output_cost DECIMAL(10, 6) GENERATED ALWAYS AS (output_tokens * cost_per_output_token) STORED,
    total_cost DECIMAL(10, 6) GENERATED ALWAYS AS (input_cost + output_cost) STORED,
    
    -- 성능 정보
    processing_time_ms INTEGER,
    
    -- 요청/응답 정보
    request_data JSON, -- 민감정보 제외한 요청 데이터
    response_success BOOLEAN NOT NULL,
    error_message TEXT,
    
    -- 시간 정보
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    call_date DATE DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS daily_cost_summary (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    
    -- 날짜/사용자
    summary_date DATE NOT NULL,
    user_id TEXT, -- NULL이면 전체 시스템 요약
    
    -- 모델별 통계
    provider TEXT NOT NULL,
    model_name TEXT NOT NULL,
    
    -- 집계 정보
    total_calls INTEGER NOT NULL DEFAULT 0,
    stage_1_calls INTEGER NOT NULL DEFAULT 0,
    stage_2_calls INTEGER NOT NULL DEFAULT 0,
    
    total_input_tokens INTEGER NOT NULL DEFAULT 0,
    total_output_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens INTEGER NOT NULL DEFAULT 0,
    
    total_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    stage_1_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    stage_2_cost DECIMAL(10, 6) NOT NULL DEFAULT 0,
    
    -- 메타데이터
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(summary_date, user_id, provider, model_name)
);

-- ===== 4. 인덱스 생성 =====

-- 사용자 및 세션 인덱스
CREATE INDEX IF NOT EXISTS idx_sessions_user_session ON conversation_sessions(user_id, session_id);
CREATE INDEX IF NOT EXISTS idx_sessions_persona ON conversation_sessions(persona_id);
CREATE INDEX IF NOT EXISTS idx_sessions_active ON conversation_sessions(is_active, last_interaction_at);

-- 대화 인덱스
CREATE INDEX IF NOT EXISTS idx_conversations_session ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_conversations_date ON conversations(conversation_date);
CREATE INDEX IF NOT EXISTS idx_conversations_keywords ON conversations(analysis_keywords);

-- 메모리 인덱스
CREATE INDEX IF NOT EXISTS idx_memories_user_persona ON memories(user_id, persona_id);
CREATE INDEX IF NOT EXISTS idx_memories_type ON memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_memories_importance ON memories(importance_score);
CREATE INDEX IF NOT EXISTS idx_memories_date ON memories(memory_date);
CREATE INDEX IF NOT EXISTS idx_memories_keywords ON memories(keywords);
CREATE INDEX IF NOT EXISTS idx_memories_tags ON memories(tags);

-- API 호출 인덱스
CREATE INDEX IF NOT EXISTS idx_llm_calls_date ON llm_api_calls(call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_user ON llm_api_calls(user_id, call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_provider ON llm_api_calls(provider, model_name, call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_stage ON llm_api_calls(call_stage, call_date);
CREATE INDEX IF NOT EXISTS idx_llm_calls_conversation ON llm_api_calls(conversation_id);

-- 비용 요약 인덱스
CREATE INDEX IF NOT EXISTS idx_daily_summary_date ON daily_cost_summary(summary_date);
CREATE INDEX IF NOT EXISTS idx_daily_summary_user ON daily_cost_summary(user_id, summary_date);
CREATE INDEX IF NOT EXISTS idx_daily_summary_provider ON daily_cost_summary(provider, model_name, summary_date);

-- ===== 5. 트리거 생성 (비용 자동 집계) =====

CREATE TRIGGER IF NOT EXISTS update_daily_cost_summary
AFTER INSERT ON llm_api_calls
BEGIN
    INSERT OR REPLACE INTO daily_cost_summary (
        summary_date, user_id, provider, model_name,
        total_calls, stage_1_calls, stage_2_calls,
        total_input_tokens, total_output_tokens, total_tokens,
        total_cost, stage_1_cost, stage_2_cost,
        updated_at
    )
    SELECT 
        NEW.call_date,
        NEW.user_id,
        NEW.provider,
        NEW.model_name,
        COUNT(*),
        SUM(CASE WHEN call_stage = 1 THEN 1 ELSE 0 END),
        SUM(CASE WHEN call_stage = 2 THEN 1 ELSE 0 END),
        SUM(input_tokens),
        SUM(output_tokens),
        SUM(total_tokens),
        SUM(total_cost),
        SUM(CASE WHEN call_stage = 1 THEN total_cost ELSE 0 END),
        SUM(CASE WHEN call_stage = 2 THEN total_cost ELSE 0 END),
        CURRENT_TIMESTAMP
    FROM llm_api_calls 
    WHERE call_date = NEW.call_date 
      AND (user_id = NEW.user_id OR (user_id IS NULL AND NEW.user_id IS NULL))
      AND provider = NEW.provider 
      AND model_name = NEW.model_name;
END;

-- ===== 6. 뷰 생성 (편의 기능) =====

CREATE VIEW IF NOT EXISTS conversation_summary AS
SELECT 
    c.id,
    c.session_id,
    cs.user_id,
    cs.persona_id,
    c.user_message,
    c.ai_response,
    c.analysis_primary_emotion,
    c.analysis_intent,
    c.analysis_keywords,
    c.requires_memory_storage,
    c.is_important_moment,
    c.created_at
FROM conversations c
JOIN conversation_sessions cs ON c.session_id = cs.id
ORDER BY c.created_at DESC;

CREATE VIEW IF NOT EXISTS memory_summary AS
SELECT 
    m.id,
    m.user_id,
    m.persona_id,
    m.memory_type,
    m.title,
    m.importance_score,
    m.emotional_valence,
    m.keywords,
    m.tags,
    m.created_at
FROM memories m
ORDER BY m.importance_score DESC, m.created_at DESC;

CREATE VIEW IF NOT EXISTS cost_summary AS
SELECT 
    provider,
    model_name,
    COUNT(*) as total_calls,
    SUM(input_tokens) as total_input_tokens,
    SUM(output_tokens) as total_output_tokens,
    SUM(total_tokens) as total_tokens,
    SUM(total_cost) as total_cost,
    AVG(total_cost) as avg_cost_per_call,
    MIN(created_at) as first_call,
    MAX(created_at) as last_call
FROM llm_api_calls
GROUP BY provider, model_name
ORDER BY total_cost DESC;

-- 완료
SELECT 'SQLite 스키마 생성 완료' as status;