"""
LLM 호출용 스키마 설계
Context7 best practices 기반 견고한 스키마 구조
"""

from datetime import datetime
from typing import Dict, List, Optional, Union, Literal, Any
from pydantic import BaseModel, Field, ConfigDict, field_validator
from enum import Enum

# ===== 1차 LLM 호출: 대화 분석 스키마 =====

class EmotionType(str, Enum):
    """감정 타입"""
    # 긍정적 감정
    HAPPY = "happy"
    EXCITED = "excited"
    ROMANTIC = "romantic"
    FRIENDLY = "friendly"
    CARING = "caring"
    PLAYFUL = "playful"
    CONFIDENT = "confident"
    CONTENT = "content"
    CALM = "calm"
    
    # 부정적 감정
    SAD = "sad"
    ANGRY = "angry"
    NERVOUS = "nervous"
    CONFUSED = "confused"
    SHY = "shy"
    WORRIED = "worried"
    FRUSTRATED = "frustrated"
    DISAPPOINTED = "disappointed"
    
    # 중성/기타
    SURPRISED = "surprised"
    NEUTRAL = "neutral"


class IntentCategory(str, Enum):
    """의도 카테고리"""
    GREETING = "greeting"
    QUESTION = "question"
    CONFESSION = "confession"
    COMPLIMENT = "compliment"
    COMPLAINT = "complaint"
    ADVICE_SEEKING = "advice_seeking"
    SHARING = "sharing"
    INVITATION = "invitation"
    GOODBYE = "goodbye"
    FLIRTING = "flirting"
    CASUAL_TALK = "casual_talk"
    EMOTIONAL_SUPPORT = "emotional_support"


class TopicCategory(str, Enum):
    """대화 주제"""
    PERSONAL_LIFE = "personal_life"
    WORK_CAREER = "work_career"
    HOBBIES = "hobbies"
    RELATIONSHIPS = "relationships"
    DREAMS_GOALS = "dreams_goals"
    DAILY_ROUTINE = "daily_routine"
    ENTERTAINMENT = "entertainment"
    FOOD = "food"
    TRAVEL = "travel"
    FASHION_STYLE = "fashion_style"
    HEALTH_FITNESS = "health_fitness"
    FAMILY = "family"
    FRIENDS = "friends"
    MEMORIES = "memories"
    FUTURE_PLANS = "future_plans"
    OTHER = "other"


class MemoryRelevance(BaseModel):
    """기억 관련성"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    memory_id: Optional[str] = Field(None, description="관련된 기억의 ID")
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="관련성 점수")
    reason: str = Field(..., min_length=1, max_length=200, description="관련성 이유")


class UserAnalysis(BaseModel):
    """사용자 대화 분석 결과"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 기본 분석
    primary_emotion: EmotionType = Field(..., description="주요 감정")
    secondary_emotion: Optional[EmotionType] = Field(None, description="부차적 감정")
    emotion_intensity: float = Field(..., ge=0.0, le=1.0, description="감정 강도")
    
    intent: IntentCategory = Field(..., description="대화 의도")
    topic: TopicCategory = Field(..., description="대화 주제")
    
    # 관계 영향 분석
    intimacy_impact: float = Field(..., ge=-10.0, le=10.0, description="친밀도 영향")
    trust_impact: float = Field(..., ge=-10.0, le=10.0, description="신뢰도 영향")
    affection_impact: float = Field(..., ge=-10.0, le=10.0, description="호감도 영향")
    respect_impact: float = Field(..., ge=-10.0, le=10.0, description="존중도 영향")
    attraction_impact: float = Field(..., ge=-10.0, le=10.0, description="매력도 영향")
    impact_reason: str = Field(..., min_length=10, max_length=300, description="영향 이유")
    
    # 키워드 및 관련성
    keywords: List[str] = Field(..., min_length=1, max_length=10, description="대화 키워드")
    mentioned_topics: List[str] = Field(default_factory=list, max_length=5, description="언급된 구체적 주제들")
    
    # 기억 관련성은 1차에서는 처리하지 않음 (2차에서 검색 후 처리)
    # relevant_memories는 2차 요청 스키마로 이동
    
    # 특별 플래그
    requires_memory_storage: bool = Field(..., description="새로운 기억 저장 필요 여부")
    is_important_moment: bool = Field(..., description="중요한 순간 여부")
    triggers_event: Optional[str] = Field(None, max_length=100, description="트리거되는 이벤트 ID")
    
    @field_validator('keywords')
    @classmethod
    def validate_keywords(cls, v):
        if not v:
            raise ValueError('최소 하나의 키워드가 필요합니다')
        return [kw.strip() for kw in v if kw.strip()]


class ConversationAnalysisRequest(BaseModel):
    """1차 LLM 호출 요청"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    user_message: str = Field(..., min_length=1, max_length=2000, description="사용자 메시지")
    persona_id: str = Field(..., min_length=1, description="페르소나 ID")
    session_id: str = Field(..., min_length=1, description="세션 ID")
    
    # 컨텍스트
    current_stage: str = Field(..., description="현재 관계 단계")
    conversation_history: List[Dict[str, str]] = Field(
        default_factory=list, 
        max_length=10, 
        description="최근 대화 기록"
    )
    
    # 페르소나 컨텍스트 (요약본)
    persona_traits: Dict[str, Any] = Field(..., description="페르소나 주요 특성")
    relationship_context: Dict[str, Any] = Field(..., description="현재 관계 상태")


class ConversationAnalysisResponse(BaseModel):
    """1차 LLM 호출 응답"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    analysis: UserAnalysis = Field(..., description="사용자 대화 분석")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="분석 신뢰도")
    processing_notes: Optional[str] = Field(None, max_length=500, description="처리 노트")


# ===== 2차 LLM 호출: 응답 생성 스키마 =====

class ResponseTone(str, Enum):
    """응답 톤"""
    WARM = "warm"
    PLAYFUL = "playful"
    ROMANTIC = "romantic"
    SUPPORTIVE = "supportive"
    CASUAL = "casual"
    SERIOUS = "serious"
    FLIRTY = "flirty"
    CARING = "caring"
    EXCITED = "excited"
    GENTLE = "gentle"
    CONFIDENT = "confident"
    SHY = "shy"


class ResponseStyle(str, Enum):
    """응답 스타일"""
    CONVERSATIONAL = "conversational"
    STORYTELLING = "storytelling"
    QUESTIONING = "questioning"
    REASSURING = "reassuring"
    TEASING = "teasing"
    INFORMATIVE = "informative"
    EMOTIONAL = "emotional"
    HUMOROUS = "humorous"


class EmotionalExpression(BaseModel):
    """감정 표현 방식"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    facial_expression: str = Field(..., min_length=1, max_length=100, description="표정 묘사")
    body_language: str = Field(..., min_length=1, max_length=100, description="몸짓 표현")
    voice_tone: str = Field(..., min_length=1, max_length=100, description="목소리 톤")


class SceneContext(BaseModel):
    """현재 장면 컨텍스트"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    location: str = Field(..., min_length=1, max_length=100, description="현재 장소")
    time_of_day: str = Field(..., min_length=1, max_length=50, description="시간대")
    weather: Optional[str] = Field(None, max_length=50, description="날씨 상황")
    atmosphere: str = Field(..., min_length=1, max_length=100, description="분위기")
    lighting: str = Field(..., min_length=1, max_length=100, description="조명 상태")


class OutfitChoice(BaseModel):
    """의상 선택"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    outfit_type: str = Field(..., min_length=1, max_length=50, description="의상 타입")
    top: str = Field(..., min_length=1, max_length=100, description="상의")
    bottom: str = Field(..., min_length=1, max_length=100, description="하의") 
    shoes: str = Field(..., min_length=1, max_length=100, description="신발")
    accessories: List[str] = Field(default_factory=list, max_length=5, description="악세서리")
    style_reason: str = Field(..., min_length=10, max_length=200, description="의상 선택 이유")


class PoseAndGesture(BaseModel):
    """포즈와 제스처"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    main_pose: str = Field(..., min_length=1, max_length=100, description="주요 포즈")
    hand_position: str = Field(..., min_length=1, max_length=100, description="손 위치")
    body_orientation: str = Field(..., min_length=1, max_length=100, description="몸 방향")
    special_gesture: Optional[str] = Field(None, max_length=100, description="특별한 제스처")
    pose_reason: str = Field(..., min_length=10, max_length=200, description="포즈 선택 이유")


class DialogueAction(BaseModel):
    """대화 액션"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    action_type: Literal["question", "statement", "suggestion", "compliment", "tease", "concern"] = Field(
        ..., description="액션 타입"
    )
    content: str = Field(..., min_length=1, max_length=300, description="액션 내용")
    intensity: float = Field(..., ge=0.1, le=1.0, description="액션 강도")

    @field_validator('action_type', mode='before')
    @classmethod
    def normalize_action_type(cls, v):
        """액션 타입을 대소문자 무시하고 정규화"""
        if isinstance(v, str):
            v_lower = v.lower()
            valid_types = ["question", "statement", "suggestion", "compliment", "tease", "concern"]
            for valid_type in valid_types:
                if valid_type.lower() == v_lower:
                    return valid_type
        return v


class PersonaResponse(BaseModel):
    """페르소나 응답 생성 결과"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True
    )
    
    # 기본 응답
    main_response: str = Field(..., min_length=10, max_length=800, description="주요 응답 텍스트")
    
    # 톤 및 스타일
    response_tone: ResponseTone = Field(..., description="응답 톤")
    response_style: ResponseStyle = Field(..., description="응답 스타일")
    
    # 감정 및 표현
    emotional_state: EmotionType = Field(..., description="페르소나의 감정 상태")
    emotional_expression: EmotionalExpression = Field(..., description="감정 표현 방식")
    
    # 대화 액션
    dialogue_actions: List[DialogueAction] = Field(
        ..., min_length=1, max_length=3, description="대화에서 취하는 액션들"
    )
    
    # 이미지 생성용 상세 정보 (서버에서 페르소나 외형과 조합됨)
    scene_context: SceneContext = Field(..., description="현재 장면 컨텍스트")
    outfit_choice: OutfitChoice = Field(..., description="선택한 의상")
    pose_and_gesture: PoseAndGesture = Field(..., description="포즈와 제스처")
    
    # 주: image_prompt는 서버에서 페르소나 appearance + 위 정보들로 자동 생성
    
    # 후속 대화 힌트
    conversation_hints: List[str] = Field(
        default_factory=list, max_length=3, description="다음 대화 유도를 위한 힌트"
    )
    
    # 내부 생각 (선택적)
    inner_thoughts: Optional[str] = Field(None, max_length=200, description="페르소나의 내부 생각")

    @field_validator('response_tone', mode='before')
    @classmethod
    def normalize_response_tone(cls, v):
        """응답 톤을 대소문자 무시하고 정규화"""
        if isinstance(v, str):
            # 소문자로 변환하여 매칭 시도
            v_lower = v.lower()
            for tone in ResponseTone:
                if tone.value.lower() == v_lower:
                    return tone.value
        return v
    
    @field_validator('response_style', mode='before')
    @classmethod
    def normalize_response_style(cls, v):
        """응답 스타일을 대소문자 무시하고 정규화"""
        if isinstance(v, str):
            v_lower = v.lower()
            for style in ResponseStyle:
                if style.value.lower() == v_lower:
                    return style.value
        return v
    
    @field_validator('emotional_state', mode='before')
    @classmethod
    def normalize_emotional_state(cls, v):
        """감정 상태를 대소문자 무시하고 정규화"""
        if isinstance(v, str):
            v_lower = v.lower()
            for emotion in EmotionType:
                if emotion.value.lower() == v_lower:
                    return emotion.value
        return v

    @field_validator('dialogue_actions')
    @classmethod
    def validate_actions(cls, v):
        if not v:
            raise ValueError('최소 하나의 대화 액션이 필요합니다')
        return v


class ResponseGenerationRequest(BaseModel):
    """2차 LLM 호출 요청"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    # 1차 분석 결과
    user_analysis: UserAnalysis = Field(..., description="1차 분석 결과")
    original_message: str = Field(..., min_length=1, description="원본 사용자 메시지")
    
    # 페르소나 정보
    persona_id: str = Field(..., description="페르소나 ID")
    session_id: str = Field(..., description="세션 ID")
    conversation_id: Optional[str] = Field(None, description="대화 ID")
    
    # 관계 상태
    current_stage: str = Field(..., description="현재 관계 단계")
    relationship_metrics: Dict[str, float] = Field(..., description="현재 관계 지표")
    
    # 컨텍스트
    persona_profile: Dict[str, Any] = Field(..., description="페르소나 전체 프로필")
    conversation_history: List[Dict[str, str]] = Field(default_factory=list, max_length=5)
    
    # 검색된 정보들 (1차 분석 후 서버에서 수집)
    relevant_memories: List[Dict[str, Any]] = Field(default_factory=list, description="검색된 관련 기억들")
    similar_conversations: List[Dict[str, Any]] = Field(default_factory=list, description="유사한 과거 대화들")
    triggered_events: List[str] = Field(default_factory=list, description="트리거된 이벤트들")
    available_dialogue_hints: List[str] = Field(default_factory=list, description="사용 가능한 대화 힌트")


class ResponseGenerationResponse(BaseModel):
    """2차 LLM 호출 응답"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    response: PersonaResponse = Field(..., description="생성된 페르소나 응답")
    generation_confidence: float = Field(..., ge=0.0, le=1.0, description="생성 신뢰도")
    used_events: List[str] = Field(default_factory=list, description="사용된 이벤트 ID들")
    
    # 서버사이드 생성 정보
    image_prompt: Optional[str] = Field(None, max_length=2000, description="서버에서 생성된 이미지 프롬프트")
    
    # 디버그 정보
    reasoning_trace: Optional[str] = Field(None, max_length=1000, description="생성 과정 추적")


# ===== 통합 응답 스키마 =====

class FullConversationResponse(BaseModel):
    """전체 대화 처리 응답"""
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )
    
    # 기본 정보
    session_id: str = Field(..., description="세션 ID")
    persona_id: str = Field(..., description="페르소나 ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="처리 시간")
    
    # 1차 분석 결과
    user_analysis: UserAnalysis = Field(..., description="사용자 분석 결과")
    
    # 2차 생성 결과
    persona_response: PersonaResponse = Field(..., description="페르소나 응답")
    
    # 관계 변화
    relationship_changes: Dict[str, float] = Field(..., description="관계 지표 변화")
    new_relationship_stage: Optional[str] = Field(None, description="새로운 관계 단계")
    
    # 메타데이터
    processing_time_ms: Optional[int] = Field(None, ge=0, description="처리 시간(ms)")
    total_tokens_used: Optional[int] = Field(None, ge=0, description="사용된 총 토큰")
    cost_usd: Optional[float] = Field(None, ge=0.0, description="API 비용(USD)")


# ===== LLM 프로바이더 설정 =====

class LLMProvider(str, Enum):
    """지원하는 LLM 프로바이더"""
    OPENAI = "openai"
    GEMINI = "gemini" 
    ANTHROPIC = "anthropic"
    GROK = "grok"
    DEEPSEEK = "deepseek"
    OPENROUTER = "openrouter"


class LLMConfig(BaseModel):
    """LLM 호출 설정"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    provider: LLMProvider = Field(..., description="LLM 프로바이더")
    model_name: str = Field(..., min_length=1, description="모델명")
    
    # 파라미터
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="창의성")
    max_tokens: int = Field(default=1000, ge=100, le=32000, description="최대 토큰")
    top_p: Optional[float] = Field(default=0.9, ge=0.0, le=1.0, description="Top-p 샘플링")
    
    # 비용 정보
    cost_per_input_token: Optional[float] = Field(None, ge=0.0, description="입력 토큰당 비용")
    cost_per_output_token: Optional[float] = Field(None, ge=0.0, description="출력 토큰당 비용")


# ===== 에러 처리 =====

class LLMError(BaseModel):
    """LLM 호출 에러"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    error_type: Literal["validation", "api", "timeout", "rate_limit", "parsing"] = Field(
        ..., description="에러 타입"
    )
    error_message: str = Field(..., min_length=1, description="에러 메시지")
    error_details: Optional[Dict[str, Any]] = Field(None, description="상세 정보")
    retry_possible: bool = Field(default=True, description="재시도 가능 여부")
    suggested_action: Optional[str] = Field(None, description="권장 조치")


class LLMResponse(BaseModel):
    """LLM 호출 기본 응답 포맷"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    success: bool = Field(..., description="성공 여부")
    data: Optional[Dict[str, Any]] = Field(
        None, description="응답 데이터 (원시 JSON)"
    )
    error: Optional[LLMError] = Field(None, description="에러 정보")
    
    # 메타데이터
    request_id: str = Field(..., description="요청 ID")
    provider: LLMProvider = Field(..., description="사용된 프로바이더")
    model_name: str = Field(..., description="사용된 모델명")
    tokens_used: Optional[int] = Field(None, ge=0, description="사용된 토큰")
    processing_time_ms: Optional[int] = Field(None, ge=0, description="처리 시간")
    cost_usd: Optional[float] = Field(None, ge=0.0, description="비용")
    
    # 캐싱 최적화 관련 정보
    cache_hit: Optional[bool] = Field(None, description="캐시 히트 여부")
    cached_tokens: Optional[int] = Field(None, ge=0, description="캐시된 토큰 수")
    fresh_tokens: Optional[int] = Field(None, ge=0, description="새로 생성된 토큰 수")
    cache_savings_usd: Optional[float] = Field(None, ge=0.0, description="캐시로 절약된 비용")


# 스키마 검증을 위한 유틸리티 함수들
def validate_analysis_schema() -> Dict[str, Any]:
    """1차 분석 스키마 JSON Schema 반환"""
    return ConversationAnalysisResponse.model_json_schema()


def validate_response_schema() -> Dict[str, Any]:
    """2차 응답 스키마 JSON Schema 반환"""
    return ResponseGenerationResponse.model_json_schema()


def get_full_schema_info() -> Dict[str, Any]:
    """전체 스키마 정보 반환"""
    from pydantic.json_schema import models_json_schema
    
    models = [
        (ConversationAnalysisRequest, 'validation'),
        (ConversationAnalysisResponse, 'validation'),
        (ResponseGenerationRequest, 'validation'), 
        (ResponseGenerationResponse, 'validation'),
        (FullConversationResponse, 'validation'),
        (LLMResponse, 'validation')
    ]
    
    _, schema = models_json_schema(models, title='PersonaChat LLM Schemas')
    return schema


def generate_image_prompt(
    persona_appearance: Dict[str, Any], 
    scene_context: SceneContext,
    outfit_choice: OutfitChoice,
    pose_and_gesture: PoseAndGesture,
    emotional_expression: EmotionalExpression
) -> str:
    """
    페르소나 외형 정보와 현재 상황 정보를 조합하여 이미지 프롬프트 생성
    
    Args:
        persona_appearance: 페르소나의 외형 정보 (appearance.yaml에서 로드)
        scene_context: 현재 장면 컨텍스트
        outfit_choice: 선택된 의상
        pose_and_gesture: 포즈와 제스처
        emotional_expression: 감정 표현
    
    Returns:
        완성된 이미지 생성 프롬프트 문자열
    """
    
    # ⭐ 핵심: 페르소나의 고유 외모 특징 먼저 추출
    core_description = persona_appearance.get('core_description', '')
    
    # 추가 상세 정보
    physical = persona_appearance.get('physical', {})
    
    # 기본 외형 설명 구성 - 모든 상세 정보를 포함하여 완전한 외모 프롬프트 생성
    appearance_desc = []
    
    # 1. 핵심 설명 추가 (있는 경우)
    if core_description:
        appearance_desc.append(core_description)
    
    # 2. 모든 상세 정보 추가 (중복되더라도 강조 효과)
    # ethnicity 정보
    if physical.get('ethnicity'):
        appearance_desc.append(f"{physical['ethnicity']} ethnicity")
    
    # 나이 외모
    if physical.get('age_appearance'):
        appearance_desc.append(f"{physical['age_appearance']} appearance")
    
    # 키와 체형
    if physical.get('height'):
        appearance_desc.append(f"{physical['height']} tall")
    if physical.get('body_type'):
        appearance_desc.append(f"{physical['body_type']} body type")
    
    # 얼굴 형태
    if physical.get('face_shape'):
        appearance_desc.append(physical['face_shape'])
    
    # 피부톤
    if physical.get('skin_tone'):
        appearance_desc.append(physical['skin_tone'])
    
    # 눈 정보
    if physical.get('eyes'):
        appearance_desc.append(physical['eyes'])
    
    # 눈썹
    if physical.get('eyebrows'):
        appearance_desc.append(physical['eyebrows'])
    
    # 머리 정보
    if physical.get('hair'):
        appearance_desc.append(physical['hair'])
    
    # 미소
    if physical.get('smile'):
        appearance_desc.append(physical['smile'])
    
    # 전체적인 분위기
    if physical.get('overall_vibe'):
        appearance_desc.append(physical['overall_vibe'])
    
    # fallback - 아무 정보가 없는 경우만
    if not appearance_desc:
        appearance_desc.append("A beautiful young Korean woman")
    
    # 의상 설명
    outfit_desc = []
    outfit_desc.append(f"wearing {outfit_choice.top}")
    outfit_desc.append(f"{outfit_choice.bottom}")
    outfit_desc.append(f"{outfit_choice.shoes}")
    
    # 액세서리 추가
    if outfit_choice.accessories:
        accessories_str = ", ".join(outfit_choice.accessories)
        outfit_desc.append(f"accessories: {accessories_str}")
    
    # 포즈 및 제스처
    pose_desc = []
    pose_desc.append(pose_and_gesture.main_pose)
    pose_desc.append(pose_and_gesture.hand_position)
    pose_desc.append(pose_and_gesture.body_orientation)
    
    if pose_and_gesture.special_gesture:
        pose_desc.append(pose_and_gesture.special_gesture)
    
    # 장면 설정
    scene_desc = []
    scene_desc.append(f"in {scene_context.location}")
    scene_desc.append(f"during {scene_context.time_of_day}")
    scene_desc.append(f"{scene_context.lighting}")
    scene_desc.append(f"{scene_context.atmosphere} atmosphere")
    
    if scene_context.weather:
        scene_desc.append(f"{scene_context.weather} weather")
    
    # 감정 표현
    emotion_desc = []
    emotion_desc.append(emotional_expression.facial_expression)
    
    # 이미지 스타일 정보 추출
    image_style = persona_appearance.get('image_style', {})
    
    # ⭐ 핵심: art_style 먼저 추출 (photorealistic vs illustration 등)
    art_style = image_style.get('art_style', 'photorealistic')
    
    # 품질 태그
    quality_tags = image_style.get('quality_tags', ["high quality", "detailed"])
    quality_str = ", ".join(quality_tags)
    
    # 스타일 수정자
    style_modifiers = image_style.get('style_modifiers', [])
    style_str = ", ".join(style_modifiers) if style_modifiers else ""
    
    # 색조 정보
    color_tone = image_style.get('color_tone', '')
    
    # 최종 프롬프트 조합
    prompt_parts = []
    
    # 페르소나 고유 외모 (가장 중요한 부분)
    if appearance_desc:
        prompt_parts.extend(appearance_desc)
    else:
        prompt_parts.append("A beautiful young Korean woman")
    
    # 상황별 요소들
    if outfit_desc:
        prompt_parts.append(", ".join(outfit_desc))
    if pose_desc:
        prompt_parts.append(", ".join(pose_desc))
    if scene_desc:
        prompt_parts.append(", ".join(scene_desc))
    if emotion_desc:
        prompt_parts.append(", ".join(emotion_desc))
    
    # 스타일 정보
    prompt_parts.append(art_style)  # ⭐ 핵심: photorealistic 스타일
    prompt_parts.append(quality_str)
    
    # 색조 및 스타일 수정자 추가
    if color_tone:
        prompt_parts.append(color_tone)
    if style_str:
        prompt_parts.append(style_str)
    
    # 빈 부분 제거 및 조합
    final_prompt = ", ".join([part for part in prompt_parts if part.strip()])
    
    # 길이 제한 (최대 1000자로 확장)
    if len(final_prompt) > 1000:
        final_prompt = final_prompt[:997] + "..."
    
    return final_prompt


if __name__ == "__main__":
    # 스키마 테스트 및 출력
    print("🔧 LLM 스키마 정보:")
    print(f"1차 분석 필드 수: {len(ConversationAnalysisResponse.model_fields)}")
    print(f"2차 응답 필드 수: {len(ResponseGenerationResponse.model_fields)}")
    
    # JSON Schema 생성 테스트
    analysis_schema = validate_analysis_schema()
    response_schema = validate_response_schema()
    
    print(f"✅ 1차 분석 스키마 생성 완료: {len(analysis_schema)} 프로퍼티")
    print(f"✅ 2차 응답 스키마 생성 완료: {len(response_schema)} 프로퍼티")
    
    # 스키마 유효성 확인
    try:
        # 더미 데이터로 검증
        dummy_analysis = UserAnalysis(
            primary_emotion=EmotionType.HAPPY,
            emotion_intensity=0.7,
            intent=IntentCategory.GREETING,
            topic=TopicCategory.PERSONAL_LIFE,
            intimacy_impact=2.0,
            trust_impact=1.5,
            affection_impact=2.5,
            respect_impact=1.0,
            attraction_impact=1.5,
            impact_reason="친근한 인사로 긍정적인 첫인상",
            keywords=["안녕", "만나서 반가워"],
            requires_memory_storage=True,
            is_important_moment=False
        )
        
        print(f"✅ UserAnalysis 스키마 검증 성공")
        
        dummy_response = PersonaResponse(
            main_response="안녕하세요! 만나서 정말 반가워요. 오늘 어떻게 지내셨어요?",
            response_tone=ResponseTone.WARM,
            response_style=ResponseStyle.CONVERSATIONAL,
            emotional_state=EmotionType.HAPPY,
            emotional_expression=EmotionalExpression(
                facial_expression="밝은 미소",
                body_language="자연스러운 자세",
                voice_tone="따뜻하고 친근한 목소리"
            ),
            dialogue_actions=[
                DialogueAction(
                    action_type="question",
                    content="오늘 어떻게 지내셨어요?",
                    intensity=0.7
                )
            ],
            scene_context=SceneContext(
                location="cozy neighborhood cafe",
                time_of_day="afternoon", 
                atmosphere="warm and welcoming",
                lighting="natural soft sunlight"
            ),
            outfit_choice=OutfitChoice(
                outfit_type="casual",
                top="cream knit sweater",
                bottom="beige pants",
                shoes="white sneakers",
                accessories=["simple necklace"],
                style_reason="편안한 첫 만남 스타일"
            ),
            pose_and_gesture=PoseAndGesture(
                main_pose="sitting at cafe table",
                hand_position="hands on table",
                body_orientation="leaning forward",
                pose_reason="관심과 친근함 표현"
            )
        )
        
        print(f"✅ PersonaResponse 스키마 검증 성공")
        print("\n🎉 모든 스키마 검증 완료!")
        
    except Exception as e:
        print(f"❌ 스키마 검증 실패: {e}")