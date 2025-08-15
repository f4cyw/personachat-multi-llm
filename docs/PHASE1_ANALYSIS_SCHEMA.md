# Phase 1: 분석 스키마 설계

## 🎯 목적
사용자 메시지를 심층 분석하여 최적의 응답 생성을 위한 정보 추출

## 📥 입력 (Input)

### 분석 요청 구조
```python
class AnalysisRequest(BaseModel):
    # 기본 정보
    user_id: str
    session_id: str
    persona_id: str
    
    # 사용자 메시지
    user_message: str
    
    # 컨텍스트
    conversation_history: List[Dict]  # 최근 N개 대화
    current_relationship: RelationshipState
    current_emotion: str  # 페르소나의 현재 감정
    
    # 설정
    analysis_depth: str = "normal"  # light/normal/deep
```

## 📤 출력 (Output)

### 분석 결과 스키마
```python
class AnalysisResult(BaseModel):
    """1차 분석 결과 - 사용자 대화 분석"""
    
    # 의도 분석
    user_intent: UserIntent
    
    # 감정 분석
    user_emotion: EmotionAnalysis
    
    # 태도 분석
    attitude_toward_persona: AttitudeAnalysis
    
    # 메모리 검색 요구사항
    memory_requirements: MemoryRequirements
    
    # 응답 가이드라인
    response_guidelines: ResponseGuidelines
    
    # 관계 영향 예측
    relationship_impact: RelationshipImpact
    
    # 특별 상황 감지
    special_situations: List[SpecialSituation]
```

### 상세 스키마 정의

#### 1. UserIntent - 사용자 의도
```python
class UserIntent(BaseModel):
    """사용자가 원하는 것"""
    
    primary_intent: str  # 주요 의도
    # 예: "질문", "감정표현", "제안", "요청", "농담", "위로요청", "정보공유"
    
    secondary_intents: List[str] = []  # 부차적 의도들
    
    topic: str  # 대화 주제
    # 예: "일상", "관계", "과거", "미래", "감정", "취미", "일/학업"
    
    expects_response_type: str
    # 예: "공감", "조언", "정보", "행동", "감정반응", "의견"
    
    urgency: float  # 0-1, 응답 긴급도
    importance: float  # 0-1, 중요도
```

#### 2. EmotionAnalysis - 감정 분석
```python
class EmotionAnalysis(BaseModel):
    """사용자의 감정 상태"""
    
    primary_emotion: str
    # 예: "기쁨", "슬픔", "분노", "두려움", "놀람", "혐오", "중립"
    
    emotion_intensity: float  # 0-1, 감정 강도
    
    emotion_valence: float  # -1 to 1, 부정적-긍정적
    
    emotional_context: str
    # 예: "스트레스받음", "흥분됨", "우울함", "만족함", "불안함"
    
    emotional_triggers: List[str]  # 감정 유발 요인들
```

#### 3. AttitudeAnalysis - 태도 분석
```python
class AttitudeAnalysis(BaseModel):
    """페르소나에 대한 사용자의 태도"""
    
    affection_level: float  # -1 to 1, 적대적-애정적
    
    respect_level: float  # 0-1, 존중 정도
    
    interest_level: float  # 0-1, 관심 정도
    
    trust_expression: float  # 0-1, 신뢰 표현
    
    intimacy_attempt: float  # 0-1, 친밀감 시도
    
    behavior_patterns: List[str]
    # 예: ["flirting", "testing", "opening_up", "distancing", "challenging"]
```

#### 4. MemoryRequirements - 메모리 검색 요구사항
```python
class MemoryRequirements(BaseModel):
    """필요한 과거 정보"""
    
    needs_memory_search: bool
    
    memory_queries: List[MemoryQuery]
    
    time_range: Optional[str]
    # 예: "recent", "last_week", "specific_date", "all_time"
    
    memory_importance_threshold: float = 0.5  # 0-1

class MemoryQuery(BaseModel):
    """개별 메모리 검색 쿼리"""
    
    query_type: str
    # 예: "event", "promise", "shared_experience", "personal_info", "preference"
    
    keywords: List[str]  # 검색 키워드
    
    context: str  # 검색 맥락
    
    relevance_score: float  # 0-1, 관련성 중요도
```

#### 5. ResponseGuidelines - 응답 가이드라인
```python
class ResponseGuidelines(BaseModel):
    """응답 생성 가이드"""
    
    tone: str
    # 예: "playful", "serious", "comforting", "professional", "intimate"
    
    formality_level: float  # 0-1, 캐주얼-격식
    
    emotional_response_needed: bool
    
    suggested_emotions: List[str]  # 권장 감정 표현
    
    response_length: str  # "short", "medium", "long"
    
    should_ask_question: bool  # 질문으로 대화 이어가기
    
    should_share_memory: bool  # 과거 경험 공유하기
    
    physical_closeness: float  # 0-1, 물리적 거리감 표현
```

#### 6. RelationshipImpact - 관계 영향 예측
```python
class RelationshipImpact(BaseModel):
    """이 대화가 관계에 미칠 영향"""
    
    predicted_changes: Dict[str, float]
    # {
    #   "intimacy": 0.5,    # -10 to 10
    #   "trust": 1.0,       # -10 to 10
    #   "affection": 0.3,   # -10 to 10
    #   "respect": 0.0,     # -10 to 10
    #   "attraction": 0.2   # -10 to 10
    # }
    
    change_reason: str  # 변화 이유 설명
    
    relationship_milestone: Optional[str]
    # 예: "first_confession", "first_fight", "deepening_trust"
    
    risk_factors: List[str]
    # 예: ["trust_test", "boundary_crossing", "emotional_vulnerability"]
```

#### 7. SpecialSituation - 특별 상황
```python
class SpecialSituation(BaseModel):
    """특별히 주의가 필요한 상황"""
    
    situation_type: str
    # 예: "confession", "conflict", "celebration", "crisis", "milestone"
    
    severity: float  # 0-1, 상황의 중요도
    
    recommended_action: str
    
    context: str  # 상황 설명
```

## 🔄 분석 프로세스

### 1단계: 텍스트 분석
- 자연어 처리로 기본 의도 파악
- 감정 키워드 추출
- 주제 분류

### 2단계: 컨텍스트 통합
- 대화 기록과 연결
- 현재 관계 상태 고려
- 페르소나 특성 반영

### 3단계: 메모리 필요성 판단
- 과거 참조 여부 확인
- 약속/계획 확인
- 공유 경험 검색 필요성

### 4단계: 응답 전략 수립
- 적절한 톤 결정
- 감정 반응 수준 결정
- 관계 발전 방향 예측

## 📝 프롬프트 템플릿 예시

```yaml
# templates/analysis/user_intent.yaml
user_intent_analysis:
  system: |
    당신은 대화 분석 전문가입니다.
    사용자의 메시지를 분석하여 의도와 감정을 파악하세요.
    
  template: |
    [현재 관계]: {relationship_stage}
    [페르소나]: {persona_name}
    [최근 대화]:
    {conversation_history}
    
    [사용자 메시지]: {user_message}
    
    다음 항목들을 분석하세요:
    1. 사용자의 주요 의도
    2. 감정 상태와 강도
    3. 페르소나에 대한 태도
    4. 필요한 과거 정보
    5. 권장 응답 방식
    6. 관계에 미칠 영향
    
    JSON 형식으로 응답하세요.
```

## 💾 토큰 사용량 예상

- 입력: ~1,500 토큰 (대화 기록 포함)
- 출력: ~800 토큰 (구조화된 분석 결과)
- 총: ~2,300 토큰/요청

## 🔍 검증 포인트

1. **의도 정확도**: 사용자가 원하는 것을 정확히 파악했는가?
2. **감정 민감도**: 미묘한 감정 변화를 감지했는가?
3. **메모리 관련성**: 필요한 과거 정보를 올바르게 식별했는가?
4. **관계 예측**: 관계 변화 예측이 합리적인가?
5. **특수 상황**: 중요한 순간을 놓치지 않았는가?