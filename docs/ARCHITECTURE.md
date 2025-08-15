# Character AI 시스템 아키텍처

## 🎯 시스템 개요

복잡한 관계 발전과 감정 시스템을 갖춘 Character AI 챗봇 시스템.
2단계 LLM 호출을 통한 심층 분석과 풍부한 응답 생성.

## 🔄 2단계 워크플로우

### Phase 1: 분석 단계 (Analysis Phase)
```
사용자 입력 
→ 컨텍스트 수집 (대화 기록, 관계 상태, 페르소나 정보)
→ 템플릿 + 동적 프롬프트 생성
→ LLM 호출 (구조화된 분석 결과)
→ 분석 결과 추출
```

**분석 항목:**
- 사용자 의도 파악
- 감정 상태 분석
- 필요한 과거 기억/사건 식별
- 페르소나에 대한 태도 분석
- 대화 맥락 파악

### Phase 2: 응답 생성 단계 (Response Generation Phase)
```
1차 분석 결과
→ 메모리 검색 (임베딩 기반)
→ 관련 컨텍스트 수집
→ 템플릿 + 동적 프롬프트 생성
→ LLM 호출 (구조화된 응답)
→ 응답 및 메타데이터 생성
```

**생성 항목:**
- 대화 응답
- 감정 변화
- 관계 수치 변화 (친밀도, 신뢰도 등)
- 외형 정보 (복장, 포즈, 배경)
- 이벤트 트리거
- 중요 기억 포인트

## 📁 프로젝트 구조

```
personachat/
├── templates/                  # 프롬프트 템플릿
│   ├── analysis/               # 1차 분석용 템플릿
│   │   ├── intent.yaml
│   │   ├── emotion.yaml
│   │   └── memory_needs.yaml
│   └── response/               # 2차 응답용 템플릿
│       ├── conversation.yaml
│       ├── relationship.yaml
│       └── appearance.yaml
│
├── personas/                   # 페르소나 정의
│   ├── default/
│   │   ├── profile.yaml       # 기본 정보
│   │   ├── personality.yaml   # 성격 특성
│   │   ├── appearance.yaml    # 외형 정보
│   │   └── relationship.yaml  # 관계 설정
│   └── [persona_name]/        # 각 페르소나별 폴더
│
├── app/
│   ├── core/
│   │   ├── templates.py       # 템플릿 엔진
│   │   ├── prompts.py         # 프롬프트 생성기
│   │   └── workflow.py        # 2단계 워크플로우
│   │
│   ├── models/
│   │   ├── schemas/
│   │   │   ├── analysis.py    # 1차 분석 스키마
│   │   │   ├── response.py    # 2차 응답 스키마
│   │   │   └── relationship.py # 관계 스키마
│   │   └── database.py        # DB 모델
│   │
│   ├── services/
│   │   ├── analysis_service.py    # 1차 분석 서비스
│   │   ├── response_service.py    # 2차 응답 서비스
│   │   ├── memory_service.py      # 메모리/임베딩 서비스
│   │   ├── relationship_service.py # 관계 관리 서비스
│   │   └── image_prompt_service.py # 이미지 프롬프트 생성
│   │
│   └── providers/              # LLM 제공자 (리팩토링 필요)
│       └── base_provider.py   # 동적 프롬프트 지원
```

## 📊 데이터베이스 스키마

### 1. Users (사용자)
```sql
- user_id (PK)
- username
- created_at
- preferences (JSON)
```

### 2. Personas (페르소나)
```sql
- persona_id (PK)
- name
- profile_path (파일 시스템 경로)
- created_at
- base_appearance (JSON)
```

### 3. Sessions (대화 세션)
```sql
- session_id (PK)
- user_id (FK)
- persona_id (FK)
- started_at
- last_activity
- context (JSON)
```

### 4. Conversations (대화 기록)
```sql
- conversation_id (PK)
- session_id (FK)
- user_id (FK)
- persona_id (FK)
- message_type (user/assistant/system)
- content (JSON - 구조화된 데이터)
- embedding (VECTOR)
- timestamp
- phase1_tokens (input/output)
- phase2_tokens (input/output)
```

### 5. Relationships (관계 상태)
```sql
- relationship_id (PK)
- user_id (FK)
- persona_id (FK)
- intimacy (FLOAT)
- trust (FLOAT)
- affection (FLOAT)
- respect (FLOAT)
- attraction (FLOAT)
- relationship_stage (ENUM)
- last_updated
```

### 6. RelationshipHistory (관계 변화 기록)
```sql
- history_id (PK)
- relationship_id (FK)
- conversation_id (FK)
- intimacy_delta
- trust_delta
- affection_delta
- respect_delta
- attraction_delta
- reason (TEXT)
- timestamp
```

### 7. Memories (중요 기억)
```sql
- memory_id (PK)
- session_id (FK)
- conversation_id (FK)
- memory_type (event/fact/emotion/promise)
- content (JSON)
- importance (1-10)
- embedding (VECTOR)
- created_at
```

### 8. Events (특별 이벤트)
```sql
- event_id (PK)
- session_id (FK)
- conversation_id (FK)
- event_type
- event_data (JSON)
- triggered_at
```

### 9. ImagePrompts (생성된 이미지 프롬프트)
```sql
- prompt_id (PK)
- conversation_id (FK)
- base_appearance (JSON)
- dynamic_appearance (JSON)
- final_prompt (TEXT)
- created_at
```

## 🔧 관계 발전 시스템

### 다차원 관계 수치
```python
class RelationshipMetrics:
    intimacy: float     # 친밀도 (0-100)
    trust: float        # 신뢰도 (0-100)
    affection: float    # 애정도 (0-100)
    respect: float      # 존경심 (0-100)
    attraction: float   # 매력도 (0-100)
```

### 관계 단계
```python
class RelationshipStage(Enum):
    STRANGER = "낯선 사람"
    ACQUAINTANCE = "아는 사이"
    FRIEND = "친구"
    CLOSE_FRIEND = "절친"
    ROMANTIC_INTEREST = "썸"
    DATING = "연인"
    COMMITTED = "진지한 연인"
    ENGAGED = "약혼"
    MARRIED = "부부"
    # 페르소나 설정에 따라 커스터마이징 가능
```

### 관계 변화 로직
- 각 대화마다 관계 수치 변화 계산
- 다차원 수치의 조합으로 관계 단계 결정
- 특정 이벤트로 급격한 변화 가능
- 시간 경과에 따른 자연스러운 변화

## 🎨 이미지 프롬프트 생성

### 구성 요소
1. **Base Appearance** (페르소나 파일에서)
   - 기본 외형 특징
   - 스타일 설정
   
2. **Dynamic Appearance** (2차 응답에서)
   - 현재 복장
   - 포즈/표정
   - 배경 설정
   
3. **Emotional State** (감정 상태 반영)
   - 표정 디테일
   - 바디 랭귀지

## 🔄 임베딩 & 검색 시스템

### 임베딩 대상
- 모든 대화 내용
- 중요 기억/이벤트
- 관계 변화 포인트

### 검색 플로우
1. 1차 분석에서 필요 메모리 식별
2. 벡터 유사도 검색
3. 시간/중요도 가중치 적용
4. 상위 N개 메모리 추출
5. 2차 프롬프트에 포함

## 📝 스키마 예시

### 1차 분석 스키마
```python
class AnalysisResult(BaseModel):
    intent: str                    # 사용자 의도
    emotion: str                   # 사용자 감정
    attitude_to_persona: str       # 페르소나에 대한 태도
    memory_queries: List[str]      # 검색할 기억 키워드
    context_needs: List[str]       # 필요한 컨텍스트 타입
    response_tone: str             # 권장 응답 톤
```

### 2차 응답 스키마
```python
class ResponseResult(BaseModel):
    # 대화 응답
    message: str
    emotion: str
    
    # 관계 변화
    relationship_changes: RelationshipDelta
    relationship_reason: str
    
    # 외형 정보
    outfit: str
    pose: str
    expression: str
    background: str
    
    # 메타데이터
    important_memory: Optional[str]
    triggered_event: Optional[str]
    next_suggestions: List[str]
```

## 🚀 구현 순서

1. **Phase 1: 기초 구조**
   - 템플릿 시스템 구축
   - 기본 스키마 정의
   - DB 모델 생성

2. **Phase 2: 워크플로우**
   - 2단계 호출 시스템
   - 동적 프롬프트 생성
   - 기본 분석/응답 서비스

3. **Phase 3: 관계 시스템**
   - 관계 메트릭 계산
   - 관계 단계 전환 로직
   - 히스토리 추적

4. **Phase 4: 메모리 시스템**
   - 임베딩 생성/저장
   - 벡터 검색 구현
   - 컨텍스트 통합

5. **Phase 5: 고급 기능**
   - 이벤트 시스템
   - 이미지 프롬프트 생성
   - 성능 최적화

## 📌 주요 고려사항

1. **토큰 관리**: 2단계 호출로 인한 비용 증가 관리
2. **응답 시간**: 2번 호출 + DB 쿼리 + 임베딩 검색 최적화
3. **일관성**: 페르소나 특성 유지
4. **확장성**: 새로운 페르소나/관계 타입 추가 용이성