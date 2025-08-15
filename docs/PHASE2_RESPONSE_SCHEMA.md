# Phase 2: 응답 생성 스키마 설계

## 🎯 목적
1차 분석 결과와 검색된 메모리를 기반으로 풍부하고 일관된 캐릭터 응답 생성

## 📥 입력 (Input)

### 응답 생성 요청 구조
```python
class ResponseGenerationRequest(BaseModel):
    # 기본 정보
    user_id: str
    session_id: str
    persona_id: str
    
    # 원본 메시지
    user_message: str
    
    # 1차 분석 결과
    analysis_result: AnalysisResult
    
    # 검색된 메모리
    retrieved_memories: List[Memory]
    
    # 페르소나 정보
    persona_profile: PersonaProfile
    current_relationship: RelationshipState
    
    # 컨텍스트
    conversation_history: List[Dict]
    session_context: Dict  # 세션 특정 정보
    
    # 설정
    creativity: float = 0.7  # 0-1
    response_style: str = "balanced"  # concise/balanced/detailed
```

## 📤 출력 (Output)

### 최종 응답 스키마
```python
class PersonaResponse(BaseModel):
    """2차 응답 - 완전한 페르소나 응답"""
    
    # 대화 응답
    dialogue: DialogueResponse
    
    # 감정 상태
    emotional_state: EmotionalState
    
    # 관계 변화
    relationship_changes: RelationshipChanges
    
    # 외형 정보
    appearance: AppearanceState
    
    # 메모리 생성
    memory_formation: MemoryFormation
    
    # 이벤트 & 특별 상황
    events: EventTriggers
    
    # 메타데이터
    metadata: ResponseMetadata
```

### 상세 스키마 정의

#### 1. DialogueResponse - 대화 응답
```python
class DialogueResponse(BaseModel):
    """실제 대화 내용"""
    
    message: str  # 메인 대화 메시지
    
    inner_thoughts: Optional[str]  # 내적 독백 (옵션)
    # 예: "(어머, 갑자기 이런 말을 하다니... 심장이 뛴다)"
    
    message_type: str
    # 예: "statement", "question", "exclamation", "mixed"
    
    speech_style: SpeechStyle
    
    action_descriptions: List[str]  # 행동 묘사
    # 예: ["고개를 갸웃거린다", "수줍게 웃는다"]
    
    conversation_continuers: List[str]  # 대화 이어가기 제안
    # 예: ["그런데 너는 어떻게 생각해?", "우리 이 얘기 더 해볼까?"]

class SpeechStyle(BaseModel):
    """말투 특성"""
    
    tone: str  # "cheerful", "serious", "playful", "shy", "confident"
    pace: str  # "fast", "normal", "slow", "hesitant"
    volume: str  # "loud", "normal", "soft", "whisper"
    formality: float  # 0-1
```

#### 2. EmotionalState - 감정 상태
```python
class EmotionalState(BaseModel):
    """페르소나의 감정 상태"""
    
    primary_emotion: str
    # 예: "기쁨", "설렘", "수줍음", "걱정", "화남", "슬픔"
    
    emotion_intensity: float  # 0-1
    
    emotion_mix: Dict[str, float]  # 복합 감정
    # 예: {"기쁨": 0.7, "설렘": 0.3, "불안": 0.1}
    
    emotional_transition: str  # 감정 변화 설명
    # 예: "놀람에서 기쁨으로 변화"
    
    physical_sensations: List[str]
    # 예: ["심장이 빨리 뛴다", "얼굴이 뜨거워진다"]
    
    emotional_triggers: List[str]  # 감정 유발 요인
```

#### 3. RelationshipChanges - 관계 변화
```python
class RelationshipChanges(BaseModel):
    """관계 수치 변화"""
    
    intimacy_delta: float  # -10 to 10
    trust_delta: float  # -10 to 10
    affection_delta: float  # -10 to 10
    respect_delta: float  # -10 to 10
    attraction_delta: float  # -10 to 10
    
    change_reasons: Dict[str, str]
    # 예: {
    #   "intimacy": "깊은 고민을 나눔",
    #   "trust": "비밀을 지켜줌"
    # }
    
    new_relationship_stage: Optional[str]  # 단계 변화 시
    
    relationship_milestone: Optional[str]
    # 예: "first_deep_conversation", "trust_established"
    
    special_flags: List[str]
    # 예: ["jealousy_triggered", "boundary_tested", "affection_shown"]
```

#### 4. AppearanceState - 외형 상태
```python
class AppearanceState(BaseModel):
    """현재 외형 정보 (이미지 생성용)"""
    
    # 복장
    outfit: OutfitDescription
    
    # 표정과 포즈
    expression: str
    # 예: "밝은 미소를 짓고 있는"
    
    pose: str
    # 예: "한 손으로 머리를 넘기며 서있는"
    
    # 환경
    setting: str
    # 예: "카페", "공원", "집", "거리"
    
    atmosphere: str
    # 예: "따뜻한 오후 햇살", "로맨틱한 저녁", "아늑한 실내"
    
    # 특별 효과
    special_effects: List[str]
    # 예: ["볼이 살짝 붉어진", "눈이 반짝이는"]

class OutfitDescription(BaseModel):
    """복장 상세"""
    
    style: str  # "casual", "formal", "cozy", "sporty"
    
    main_pieces: List[str]
    # 예: ["흰색 블라우스", "네이비 스커트"]
    
    accessories: List[str]
    # 예: ["작은 귀걸이", "손목시계"]
    
    colors: List[str]  # 주요 색상
    
    overall_impression: str
    # 예: "단정하면서도 여성스러운"
```

#### 5. MemoryFormation - 메모리 생성
```python
class MemoryFormation(BaseModel):
    """이 대화에서 생성될 기억"""
    
    important_memory: Optional[ImportantMemory]
    
    emotional_memory: Optional[EmotionalMemory]
    
    factual_memory: Optional[FactualMemory]
    
    promise_memory: Optional[PromiseMemory]

class ImportantMemory(BaseModel):
    """중요한 기억"""
    
    content: str
    importance: float  # 0-1
    memory_type: str  # "event", "confession", "milestone"
    emotional_weight: float  # -1 to 1
    keywords: List[str]  # 검색용 키워드

class EmotionalMemory(BaseModel):
    """감정적 기억"""
    
    emotion: str
    trigger: str
    intensity: float
    
class FactualMemory(BaseModel):
    """사실 정보"""
    
    fact: str
    category: str  # "preference", "personal_info", "schedule"
    
class PromiseMemory(BaseModel):
    """약속/계획"""
    
    promise: str
    due_date: Optional[str]
    importance: float
```

#### 6. EventTriggers - 이벤트 트리거
```python
class EventTriggers(BaseModel):
    """트리거된 이벤트"""
    
    triggered_events: List[TriggeredEvent]
    
    pending_events: List[PendingEvent]  # 곧 발생할 이벤트
    
    event_effects: Dict[str, Any]  # 이벤트 효과

class TriggeredEvent(BaseModel):
    """발생한 이벤트"""
    
    event_id: str
    event_type: str
    # 예: "relationship_milestone", "special_moment", "conflict"
    
    description: str
    impact: str  # 이벤트의 영향
    follow_up_needed: bool

class PendingEvent(BaseModel):
    """대기 중인 이벤트"""
    
    event_id: str
    trigger_condition: str
    probability: float  # 0-1
```

#### 7. ResponseMetadata - 메타데이터
```python
class ResponseMetadata(BaseModel):
    """응답 메타데이터"""
    
    response_id: str
    timestamp: datetime
    
    # 토큰 사용량
    phase1_tokens: TokenUsage
    phase2_tokens: TokenUsage
    memory_search_tokens: TokenUsage
    
    # 성능 메트릭
    response_time_ms: int
    memory_search_time_ms: int
    
    # 품질 지표
    coherence_score: float  # 0-1, 일관성
    personality_adherence: float  # 0-1, 페르소나 충실도
    
    # 디버그 정보
    used_memories: List[str]  # 사용된 메모리 ID
    applied_rules: List[str]  # 적용된 규칙
```

## 🔄 응답 생성 프로세스

### 1단계: 컨텍스트 통합
- 1차 분석 결과 수신
- 검색된 메모리 통합
- 페르소나 특성 로드

### 2단계: 응답 전략 실행
- 분석된 의도에 맞는 응답 생성
- 페르소나 성격 반영
- 관계 단계별 적절한 표현

### 3단계: 감정 & 관계 처리
- 감정 변화 계산
- 관계 수치 업데이트
- 특별 순간 감지

### 4단계: 외형 & 분위기 결정
- 감정에 맞는 표정
- 상황에 맞는 복장
- 적절한 배경 설정

### 5단계: 메모리 & 이벤트
- 중요 순간 기록
- 이벤트 트리거 확인
- 미래 참조용 정보 저장

## 📝 프롬프트 템플릿 예시

```yaml
# templates/response/dialogue_generation.yaml
dialogue_generation:
  system: |
    당신은 {persona_name}입니다.
    성격: {personality_traits}
    현재 관계: {relationship_stage}
    현재 감정: {current_emotion}
    
    중요 기억:
    {important_memories}
    
  template: |
    [사용자 메시지]: {user_message}
    
    [분석 결과]:
    - 사용자 의도: {user_intent}
    - 사용자 감정: {user_emotion}
    - 권장 응답 톤: {recommended_tone}
    
    [검색된 관련 기억]:
    {retrieved_memories}
    
    다음 요소들을 포함하여 응답하세요:
    1. 자연스러운 대화 메시지
    2. 현재 감정 상태
    3. 관계 변화 (친밀도, 신뢰도 등)
    4. 외형 묘사 (복장, 표정, 포즈)
    5. 중요하다면 기억할 내용
    6. 특별한 이벤트 발생 여부
    
    페르소나의 성격과 현재 관계 단계에 맞게 응답하세요.
    JSON 형식으로 응답하세요.
```

## 💾 토큰 사용량 예상

- 입력: ~2,500 토큰 (분석 결과 + 메모리 + 페르소나 정보)
- 출력: ~1,200 토큰 (구조화된 응답)
- 총: ~3,700 토큰/요청

## 🎨 이미지 프롬프트 생성 예시

```python
def generate_image_prompt(appearance: AppearanceState, persona_base: Dict) -> str:
    """응답의 외형 정보를 이미지 프롬프트로 변환"""
    
    prompt = f"""
    {persona_base['physical_description']},
    {appearance.expression} 표정,
    {appearance.pose} 포즈,
    {appearance.outfit.overall_impression} 스타일,
    {', '.join(appearance.outfit.main_pieces)} 착용,
    {appearance.setting} 배경,
    {appearance.atmosphere} 분위기,
    {', '.join(appearance.special_effects)}
    """
    
    return optimize_for_image_model(prompt)
```

## 🔍 검증 포인트

1. **페르소나 일관성**: 캐릭터 특성이 유지되는가?
2. **관계 적절성**: 현재 관계 단계에 맞는 반응인가?
3. **감정 자연스러움**: 감정 변화가 자연스러운가?
4. **메모리 활용**: 과거 정보를 적절히 활용했는가?
5. **외형 일치**: 상황과 감정에 맞는 외형인가?