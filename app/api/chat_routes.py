"""
PersonaChat API 라우터
프론트엔드와 백엔드 간의 통신 엔드포인트
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import uuid
import json
from datetime import datetime

from app.services.database_service import DatabaseService
from app.services.persona_service import persona_service
from app.services.query_storage_service import query_storage_service
from app.llm.llm_client import llm_service
from app.database.models import PostgreSQLDatabaseManager
from app.schemas.llm_schemas import LLMConfig, LLMProvider, UserAnalysis, PersonaResponse
from app.config import config

router = APIRouter(tags=["chat"])

# 요청/응답 모델
class ChatRequest(BaseModel):
    user_id: str
    session_id: str
    user_message: str
    persona_id: str
    llm_provider: str = Field(default_factory=lambda: config.llm_provider)  # .env에서 설정된 기본 프로바이더 사용
    temperature: float = Field(default=0.7, ge=0.0, le=1.0)

class ChatResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class PersonaSummary(BaseModel):
    id: str
    name: str
    age: int
    occupation: str
    personality: Dict[str, Any]

# 서비스 인스턴스
db_service = DatabaseService()

def create_provider_config(provider: str, temperature: float, config_type: str = "analysis") -> LLMConfig:
    """프로바이더별 LLM 설정 생성"""
    from app.config import config
    
    # 프로바이더별 설정 매핑
    provider_map = {
        "openai": {
            "provider": LLMProvider.OPENAI,
            "model": config.openai_model,
            "cost_input": 0.00000015,
            "cost_output": 0.0000006
        },
        "gemini": {
            "provider": LLMProvider.GEMINI,
            "model": config.gemini_model,
            "cost_input": 0.0000000375,
            "cost_output": 0.00000015
        },
        "openrouter": {
            "provider": LLMProvider.OPENROUTER,
            "model": config.openrouter_model,
            "cost_input": 0.00000015,
            "cost_output": 0.0000006
        },
        "anthropic": {
            "provider": LLMProvider.ANTHROPIC,
            "model": config.anthropic_model,
            "cost_input": 0.000003,
            "cost_output": 0.000015
        },
        "grok": {
            "provider": LLMProvider.GROK,
            "model": config.grok_model,
            "cost_input": 0.000005,
            "cost_output": 0.000015
        },
        "deepseek": {
            "provider": LLMProvider.DEEPSEEK,
            "model": config.deepseek_model,
            "cost_input": 0.00000014,
            "cost_output": 0.00000028
        }
    }
    
    if provider not in provider_map:
        provider = "openai"  # 기본값
    
    provider_info = provider_map[provider]
    
    # 설정 타입에 따른 토큰 수 조정 (PersonaResponse 스키마 크기 고려)
    if provider == "gemini":
        # PersonaResponse 스키마에 적정한 토큰 수 (실제 사용량 기준)
        max_tokens = 2000 if config_type == "analysis" else 6000  # ⭐ 적정 수준으로 조정 (여유분 포함)
    elif provider == "openrouter":
        max_tokens = 2000 if config_type == "analysis" else 4000  # OpenRouter 증가
    else:
        max_tokens = 1000 if config_type == "analysis" else 2000
    
    return LLMConfig(
        provider=provider_info["provider"],
        model_name=provider_info["model"],
        temperature=temperature,
        max_tokens=max_tokens,
        cost_per_input_token=provider_info["cost_input"],
        cost_per_output_token=provider_info["cost_output"]
    )

@router.get("/personas", response_model=List[PersonaSummary])
async def get_personas():
    """사용 가능한 페르소나 목록 반환"""
    try:
        available_personas = persona_service.get_available_personas()
        personas_data = []
        
        for persona_id in available_personas:
            persona = persona_service.get_persona(persona_id)
            if persona:
                # 페르소나 요약 정보 생성
                summary = PersonaSummary(
                    id=persona_id,
                    name=persona.profile.name,
                    age=persona.profile.age,
                    occupation=persona.profile.occupation,
                    personality={
                        "mbti": persona.personality.mbti,
                        "traits": {
                            "positive": [{"trait": trait.trait, "strength": trait.strength} 
                                       for trait in persona.personality.traits.positive[:3]]
                        },
                        "interests": persona.personality.interests.get("loves", [])[:3],
                        "speaking_style": persona.personality.speaking_style.vocabulary
                    }
                )
                personas_data.append(summary)
        
        return personas_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"페르소나 로드 실패: {str(e)}")

@router.post("/chat/send", response_model=ChatResponse)
async def send_message(request: ChatRequest, background_tasks: BackgroundTasks):
    """채팅 메시지 전송 및 AI 응답 생성"""
    try:
        # 1. 페르소나 로드
        persona = persona_service.get_persona(request.persona_id)
        if not persona:
            return ChatResponse(
                success=False,
                error=f"페르소나를 찾을 수 없습니다: {request.persona_id}"
            )
        
        # 2. 대화 ID 생성
        conversation_id = str(uuid.uuid4())
        
        # 3. 1차 분석 LLM 호출 (.env에서 설정된 프로바이더 사용)
        analysis_result = await call_analysis_llm(
            persona, request.user_message, request.user_id, 
            request.session_id, conversation_id, request.llm_provider
        )
        
        if not analysis_result["success"]:
            return ChatResponse(
                success=False,
                error=f"1차 분석 실패: {analysis_result['error']}"
            )
        
        # 4. 2차 생성 LLM 호출
        generation_result = await call_generation_llm(
            persona, request.user_message, analysis_result["data"],
            request.user_id, request.session_id, conversation_id,
            request.llm_provider, request.temperature
        )
        
        if not generation_result["success"]:
            return ChatResponse(
                success=False,
                error=f"2차 생성 실패: {generation_result['error']}"
            )
        
        # 5. 데이터베이스 저장 (백그라운드 태스크)
        background_tasks.add_task(
            save_conversation_to_db,
            request.user_id, request.session_id, conversation_id,
            request.persona_id, request.user_message,
            analysis_result["data"], generation_result["data"]
        )
        
        # 6. 응답 데이터 구성
        response_data = {
            "conversation_id": conversation_id,
            "ai_response": generation_result["data"]["main_response"],
            "ai_emotion": generation_result["data"]["emotional_state"],
            "thinking_process": generation_result["data"].get("inner_thoughts", ""),
            "image_prompt": generation_result["data"]["image_prompt"],
            "analysis_confidence": analysis_result["data"].get("confidence", 0.85),
            "generation_confidence": 0.90,
            "total_tokens": analysis_result["tokens"] + generation_result["tokens"],
            "total_cost": analysis_result["cost"] + generation_result["cost"]
        }
        
        return ChatResponse(success=True, data=response_data)
        
    except Exception as e:
        return ChatResponse(
            success=False,
            error=f"메시지 처리 중 오류: {str(e)}"
        )

@router.get("/stats/{user_id}")
async def get_user_stats(user_id: str):
    """사용자 통계 정보 반환"""
    try:
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            
            # 메시지 수 및 비용 통계
            result = await session.execute(text("""
                SELECT 
                    COUNT(DISTINCT c.id) as total_messages,
                    COUNT(DISTINCT cs.id) as session_count,
                    COALESCE(SUM(api.total_cost), 0) as total_cost
                FROM conversation_sessions cs
                LEFT JOIN conversations c ON c.session_id = cs.id
                LEFT JOIN llm_api_calls api ON api.user_id = cs.user_id
                WHERE cs.user_id = :user_id
            """), {"user_id": user_id})
            
            stats = result.fetchone()
            
            return {
                "total_messages": stats[0] or 0,
                "session_count": stats[1] or 0,
                "total_cost": float(stats[2] or 0)
            }
            
        finally:
            await session.close()
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"통계 조회 실패: {str(e)}")

@router.get("/persona/{persona_id}/details")
async def get_persona_details(persona_id: str):
    """페르소나 상세 정보 반환"""
    try:
        persona = persona_service.get_persona(persona_id)
        if not persona:
            raise HTTPException(status_code=404, detail="페르소나를 찾을 수 없습니다")
        
        return {
            "profile": {
                "name": persona.profile.name,
                "age": persona.profile.age,
                "occupation": persona.profile.occupation,
                "location": persona.profile.location
            },
            "personality": {
                "mbti": persona.personality.mbti,
                "traits": {
                    "positive": [{"trait": trait.trait, "strength": trait.strength} 
                               for trait in persona.personality.traits.positive],
                    "negative": [{"trait": trait.trait, "strength": trait.strength} 
                               for trait in persona.personality.traits.negative]
                },
                "interests": persona.personality.interests,
                "values": persona.personality.values,
                "speaking_style": {
                    "vocabulary": persona.personality.speaking_style.vocabulary,
                    "catchphrases": persona.personality.speaking_style.catchphrases
                }
            },
            "appearance": {
                "physical": {
                    "height": persona.appearance.physical.height,
                    "hair": persona.appearance.physical.hair,
                    "eyes": persona.appearance.physical.eyes
                },
                "style": persona.appearance.style
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"페르소나 조회 실패: {str(e)}")

@router.get("/queries/daily-stats")
async def get_daily_query_stats(date: Optional[str] = None):
    """일일 쿼리 통계 조회"""
    try:
        stats = query_storage_service.get_daily_statistics(date)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"쿼리 통계 조회 실패: {str(e)}")

@router.get("/queries/conversation/{conversation_id}")
async def get_conversation_queries(conversation_id: str):
    """특정 대화의 모든 쿼리 조회"""
    try:
        queries = query_storage_service.get_conversation_queries(conversation_id)
        return {"conversation_id": conversation_id, "queries": queries}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"대화 쿼리 조회 실패: {str(e)}")

# 헬퍼 함수들

async def call_analysis_llm(persona, user_message, user_id, session_id, conversation_id, provider=None, temperature=0.7):
    """1차 분석 LLM 호출"""
    # provider가 지정되지 않으면 .env 설정 사용
    if provider is None:
        provider = config.llm_provider
    try:
        analysis_messages = [
            {
                "role": "system", 
                "content": f"""당신은 {persona.profile.name}({persona.profile.age}세, {persona.personality.mbti})의 감정과 의도를 분석하는 AI입니다.

페르소나 정보:
- 성격: {', '.join([trait.trait for trait in persona.personality.traits.positive[:3]])}
- 관심사: {', '.join(persona.personality.interests.get('loves', [])[:3])}
- 가치관: {', '.join(persona.personality.values[:3])}
- 말하기 스타일: {persona.personality.speaking_style.vocabulary}

사용자의 메시지를 분석하여 다음 정보를 JSON 형태로 반환하세요:
{{
  "primary_emotion": "유나가 느낄 감정 (기쁨, 설렘, 호기심, 부끄러움 등)",
  "intent": "사용자의 의도 (데이트 제안, 친구 만남, 취미 공유 등)",
  "confidence": 0.85,
  "persona_reaction": "유나의 예상 반응 (긍정적/부정적/복합적)",
  "relationship_context": "관계 맥락 (친구, 연인, 처음 만남 등)",
  "response_tone": "유나가 사용할 응답 톤"
}}"""
            },
            {
                "role": "user", 
                "content": user_message
            }
        ]
        
        # 프로바이더별 설정 생성
        analysis_config = create_provider_config(provider, temperature, "analysis")
        
        response = await llm_service.call_analysis_llm(
            messages=analysis_messages,
            json_schema=UserAnalysis.model_json_schema(),
            config_override=analysis_config,
            user_id=user_id,
            session_id=session_id,
            conversation_id=conversation_id
        )
        
        if response.success:
            try:
                # LLM 프로바이더가 반환하는 데이터 구조 확인
                if isinstance(response.data, dict):
                    # 이미 파싱된 딕셔너리인 경우 (새로운 프로바이더 구조)
                    if 'primary_emotion' in response.data or 'intent' in response.data:
                        analysis_data = response.data.copy()
                        # 토큰 및 비용 정보 제거 (별도로 처리됨)
                        analysis_data.pop('tokens_used', None)
                        analysis_data.pop('cost', None)
                    # content 필드가 있는 경우 (레거시 구조)
                    elif 'content' in response.data:
                        analysis_data = json.loads(response.data.get('content', '{}'))
                    else:
                        # 빈 딕셔너리로 fallback
                        analysis_data = {}
                else:
                    # 문자열인 경우 JSON 파싱 시도
                    analysis_data = json.loads(str(response.data) if response.data else '{}')
                
                # ⭐ 1차 분석 쿼리 저장
                query_storage_service.save_analysis_query(
                    user_id=user_id,
                    session_id=session_id, 
                    conversation_id=conversation_id,
                    persona_id=persona.profile.name,
                    messages=analysis_messages,
                    response=analysis_data,
                    provider=provider,
                    tokens_used=response.tokens_used or 0,
                    cost=response.cost_usd or 0.0
                )
                
                return {
                    "success": True,
                    "data": analysis_data,
                    "tokens": response.tokens_used,
                    "cost": response.cost_usd
                }
            except json.JSONDecodeError:
                return {
                    "success": False,
                    "error": "분석 결과 JSON 파싱 실패"
                }
        else:
            return {
                "success": False,
                "error": response.error
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

async def call_generation_llm(persona, user_message, analysis_data, user_id, session_id, conversation_id, provider=None, temperature=0.7):
    """2차 생성 LLM 호출"""
    # provider가 지정되지 않으면 .env 설정 사용
    if provider is None:
        provider = config.llm_provider
    try:
        # 페르소나 외형 정보 추출 (단순화된 구조)
        appearance = persona.appearance
        physical = appearance.physical if appearance.physical else None
        
        # 단순화된 구조에 맞게 외형 정보 생성
        if appearance.core_description:
            appearance_description = appearance.core_description
        else:
            appearance_description = "Young Korean woman"
            
        hair_info = physical.hair if physical and physical.hair else "shoulder-length dark brown wavy hair"
        eyes_info = physical.eyes if physical and physical.eyes else "warm brown almond-shaped eyes"
        outfit_info = "casual comfortable clothing"
        style_info = "Korean casual fashion"
        
        generation_messages = [
            {
                "role": "system",
                "content": f"""당신은 {persona.profile.name}입니다.

당신의 정보:
- 나이: {persona.profile.age}세
- 성격: {persona.personality.mbti}, {', '.join([trait.trait for trait in persona.personality.traits.positive[:3]])}
- 관심사: {', '.join(persona.personality.interests.get('loves', []))}
- 말하기 스타일: {persona.personality.speaking_style.vocabulary}
- 자주 쓰는 표현: {', '.join(persona.personality.speaking_style.catchphrases)}

외형 정보:
- 머리카락: {hair_info}
- 눈: {eyes_info}
- 의상: {outfit_info}
- 스타일: {style_info}
- 키: {physical.height}
- 체형: {physical.body_type}

사용자 분석 결과:
- 감정: {analysis_data.get('primary_emotion', '기쁨')}
- 의도: {analysis_data.get('intent', '친구 만남')}
- 관계: {analysis_data.get('relationship_context', '친구')}

다음 형태의 JSON으로 응답하세요:
{{
  "main_response": "자연스럽고 감정이 담긴 응답 (한국어, 친근한 톤)",
  "response_tone": "응답 톤 (warm, playful, romantic, supportive, casual, serious, flirty, caring, excited, gentle, confident, shy)",
  "response_style": "응답 스타일 (conversational, storytelling, questioning, reassuring, teasing, informative, emotional, humorous)",
  "emotional_state": "페르소나의 감정 상태 (happy, sad, angry, excited, nervous, romantic, friendly, confused, surprised, neutral)",
  "emotional_expression": {{
    "facial_expression": "표정 묘사",
    "body_language": "몸짓 표현", 
    "voice_tone": "목소리 톤"
  }},
  "dialogue_actions": [
    {{
      "action_type": "액션 타입 (question, statement, suggestion, compliment, tease, concern)",
      "content": "액션 내용",
      "intensity": 0.7
    }}
  ],
  "scene_context": {{
    "location": "현재 장소",
    "time_of_day": "시간대", 
    "atmosphere": "분위기",
    "lighting": "조명 상태"
  }},
  "outfit_choice": {{
    "outfit_type": "의상 타입",
    "top": "상의",
    "bottom": "하의",
    "shoes": "신발",
    "accessories": ["악세서리들"],
    "style_reason": "의상 선택 이유"
  }},
  "pose_and_gesture": {{
    "main_pose": "주요 포즈",
    "hand_position": "손 위치",
    "body_orientation": "몸 방향",
    "pose_reason": "포즈 선택 이유"
  }},
  "conversation_hints": ["다음 대화 힌트들"],
  "inner_thoughts": "페르소나의 내부 생각 (선택적)"
}}"""
            },
            {
                "role": "user",
                "content": user_message
            }
        ]
        
        # 프로바이더별 설정 생성
        generation_config = create_provider_config(provider, temperature, "generation")
        
        response = await llm_service.call_generation_llm(
            messages=generation_messages,
            json_schema=PersonaResponse.model_json_schema(),
            config_override=generation_config,
            user_id=user_id,
            session_id=session_id,
            conversation_id=conversation_id
        )
        
        if response.success:
            try:
                # LLM 프로바이더가 반환하는 데이터 구조 확인
                if isinstance(response.data, dict):
                    # 이미 파싱된 딕셔너리인 경우 (새로운 프로바이더 구조)
                    if 'main_response' in response.data:
                        generation_data = response.data.copy()
                        # 토큰 및 비용 정보 제거 (별도로 처리됨)
                        generation_data.pop('tokens_used', None)
                        generation_data.pop('cost', None)
                    # content 필드가 있는 경우 (레거시 구조)
                    elif 'content' in response.data:
                        generation_data = json.loads(response.data.get('content', '{}'))
                    else:
                        # 빈 딕셔너리로 fallback
                        generation_data = {}
                else:
                    # 문자열인 경우 JSON 파싱 시도
                    generation_data = json.loads(str(response.data) if response.data else '{}')
                
                # ⭐ 중요: 서버에서 완전한 이미지 프롬프트 재생성
                from app.schemas.llm_schemas import generate_image_prompt
                from app.schemas.llm_schemas import SceneContext, OutfitChoice, PoseAndGesture, EmotionalExpression
                
                # 페르소나 외형 정보 추출
                persona_appearance = {}
                if hasattr(persona, 'appearance') and persona.appearance:
                    if hasattr(persona.appearance, 'model_dump'):
                        persona_appearance = persona.appearance.model_dump()
                    else:
                        persona_appearance = dict(persona.appearance) if persona.appearance else {}
                
                print(f"🎨 페르소나 외형 정보: {persona_appearance}")
                
                # ⭐ 타입 안전 검사: generation_data가 딕셔너리인지 확인
                if not isinstance(generation_data, dict):
                    print(f"❌ generation_data가 딕셔너리가 아님: {type(generation_data)}")
                    print(f"📄 generation_data 내용: {generation_data}")
                    return {
                        "success": False,
                        "error": "Generation data type mismatch"
                    }
                
                # LLM이 생성한 구조화된 비주얼 데이터 파싱 (안전한 딕셔너리 접근)
                scene_data = generation_data.get('scene_context', {})
                outfit_data = generation_data.get('outfit_choice', {})
                pose_data = generation_data.get('pose_and_gesture', {})
                expression_data = generation_data.get('emotional_expression', {})
                
                # ⭐ 각 데이터가 딕셔너리인지 확인 (중첩된 객체들도 안전하게 처리)
                if not isinstance(scene_data, dict):
                    scene_data = {}
                if not isinstance(outfit_data, dict):
                    outfit_data = {}
                if not isinstance(pose_data, dict):
                    pose_data = {}
                if not isinstance(expression_data, dict):
                    expression_data = {}
                
                # Pydantic 모델로 변환 (기본값 포함)
                scene_context = SceneContext(
                    location=scene_data.get('location', 'cozy neighborhood cafe'),
                    time_of_day=scene_data.get('time_of_day', 'afternoon'),
                    atmosphere=scene_data.get('atmosphere', 'warm and welcoming'),
                    lighting=scene_data.get('lighting', 'natural soft sunlight'),
                    weather=scene_data.get('weather')
                )
                
                outfit_choice = OutfitChoice(
                    outfit_type=outfit_data.get('outfit_type', 'casual'),
                    top=outfit_data.get('top', 'comfortable sweater'),
                    bottom=outfit_data.get('bottom', 'casual pants'), 
                    shoes=outfit_data.get('shoes', 'comfortable sneakers'),
                    accessories=outfit_data.get('accessories', []),
                    style_reason=outfit_data.get('style_reason', '편안한 일상 스타일')
                )
                
                pose_and_gesture = PoseAndGesture(
                    main_pose=pose_data.get('main_pose', 'sitting at cafe table'),
                    hand_position=pose_data.get('hand_position', 'hands resting naturally'),
                    body_orientation=pose_data.get('body_orientation', 'facing forward'),
                    special_gesture=pose_data.get('special_gesture'),
                    pose_reason=pose_data.get('pose_reason', '자연스럽고 편안한 자세')
                )
                
                emotional_expression = EmotionalExpression(
                    facial_expression=expression_data.get('facial_expression', 'gentle warm smile'),
                    body_language=expression_data.get('body_language', 'relaxed and approachable'),
                    voice_tone=expression_data.get('voice_tone', 'friendly and warm')
                )
                
                # 완전한 이미지 프롬프트 생성
                complete_image_prompt = generate_image_prompt(
                    persona_appearance=persona_appearance,
                    scene_context=scene_context,
                    outfit_choice=outfit_choice,
                    pose_and_gesture=pose_and_gesture,
                    emotional_expression=emotional_expression
                )
                
                print(f"🖼️ 완전한 이미지 프롬프트 생성: {complete_image_prompt}")
                
                # 서버에서 생성한 완전한 이미지 프롬프트를 추가
                generation_data["image_prompt"] = complete_image_prompt
                
                print(f"🔄 LLM 생성 데이터: {list(generation_data.keys())}")
                print(f"📝 메시지: {generation_data.get('main_response', 'N/A')}")
                print(f"😊 감정: {generation_data.get('emotional_state', 'N/A')}")
                print(f"🎬 장면정보: {scene_data}")
                print(f"👕 의상정보: {outfit_data}")
                print(f"🤸 포즈정보: {pose_data}")
                print(f"😄 표정정보: {expression_data}")
                
                # ⭐ 2차 생성 쿼리 저장
                query_storage_service.save_generation_query(
                    user_id=user_id,
                    session_id=session_id,
                    conversation_id=conversation_id,
                    persona_id=persona.profile.name,
                    messages=generation_messages,
                    response=generation_data,
                    provider=provider,
                    tokens_used=response.tokens_used or 0,
                    cost=response.cost_usd or 0.0
                )
                
                return {
                    "success": True,
                    "data": generation_data,
                    "tokens": response.tokens_used,
                    "cost": response.cost_usd
                }
            except json.JSONDecodeError:
                return {
                    "success": False,
                    "error": "생성 결과 JSON 파싱 실패"
                }
        else:
            return {
                "success": False,
                "error": response.error
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

async def save_conversation_to_db(user_id, session_id, conversation_id, persona_id, user_message, analysis_data, generation_data):
    """대화 데이터베이스 저장 (백그라운드 태스크)"""
    try:
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            
            # 사용자 생성/업데이트
            await session.execute(text("""
                INSERT INTO users (user_id, user_metadata)
                VALUES (:user_id, :metadata)
                ON CONFLICT (user_id) DO UPDATE SET user_metadata = EXCLUDED.user_metadata
            """), {
                "user_id": user_id,
                "metadata": f'{{"source": "web_gui", "persona": "{persona_id}"}}'
            })
            
            # 세션 생성/조회
            result = await session.execute(text("""
                INSERT INTO conversation_sessions 
                (user_id, session_id, persona_id, current_stage, intimacy_level)
                VALUES (:user_id, :session_id, :persona_id, 'friend', 15.0)
                ON CONFLICT (user_id, session_id) DO UPDATE SET 
                    persona_id = EXCLUDED.persona_id,
                    updated_at = NOW()
                RETURNING id
            """), {
                "user_id": user_id,
                "session_id": session_id,
                "persona_id": persona_id
            })
            session_uuid = result.scalar()
            
            # 대화 저장
            await session.execute(text("""
                INSERT INTO conversations 
                (id, session_id, user_message, ai_response, 
                 analysis_primary_emotion, analysis_intent, analysis_confidence,
                 generation_confidence, image_prompt)
                VALUES (:conv_id, :session_id, :user_msg, :ai_response,
                        :emotion, :intent, :analysis_conf, :gen_conf, :img_prompt)
            """), {
                "conv_id": conversation_id,
                "session_id": session_uuid,
                "user_msg": user_message,
                "ai_response": generation_data["main_response"],
                "emotion": analysis_data.get('primary_emotion', '중립'),
                "intent": analysis_data.get('intent', '대화'),
                "analysis_conf": analysis_data.get('confidence', 0.85),
                "gen_conf": 0.90,
                "img_prompt": generation_data["image_prompt"]
            })
            
            await session.commit()
            
        except Exception as e:
            await session.rollback()
            print(f"❌ DB 저장 실패: {e}")
        finally:
            await session.close()
            
    except Exception as e:
        print(f"❌ DB 연결 실패: {e}")