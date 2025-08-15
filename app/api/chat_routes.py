"""
PersonaChat API 라우터
프론트엔드와 백엔드 간의 통신 엔드포인트
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import uuid
import json
import os
from datetime import datetime
from pathlib import Path

from app.services.database_service import DatabaseService
from app.services.persona_service import persona_service
from app.services.query_storage_service import query_storage_service
from app.services.image_generation_service import get_image_service
from app.llm.llm_client import llm_service
from app.llm.analysis_service import analysis_service
from app.llm.generation_service import generation_service
from app.database.models import PostgreSQLDatabaseManager
from app.schemas.llm_schemas import LLMConfig, LLMProvider, UserAnalysis, PersonaResponse, ConversationAnalysisRequest, ResponseGenerationRequest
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
    image_generation_enabled: bool = Field(default=False)  # 이미지 생성 활성화 여부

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
        
        # 3. 세션 존재 확인 및 생성 (대화 조회 전에 세션이 존재해야 함)
        await ensure_session_exists(request.user_id, request.session_id, request.persona_id)
        
        # 4. 컨텍스트 데이터 준비 (1차 분석용)
        conversation_history = await get_recent_conversations(request.user_id, request.session_id, limit=5)
        relationship_status = await get_relationship_status(request.user_id, request.persona_id)
        
        # 4. 1차 분석 LLM 호출 (컨텍스트 포함)
        analysis_result = await call_analysis_llm(
            persona, request.user_message, request.user_id, 
            request.session_id, conversation_id, request.llm_provider,
            conversation_history, relationship_status
        )
        
        if not analysis_result["success"]:
            return ChatResponse(
                success=False,
                error=f"1차 분석 실패: {analysis_result['error']}"
            )
        
        # 5. 서버 처리: 분석 결과를 기반으로 메모리 및 관련 정보 검색
        analysis_data = analysis_result["data"]
        
        # 키워드 기반 메모리 검색
        keywords = analysis_data.get("keywords", [])
        print(f"🔍 메모리 검색 시작: persona_id={request.persona_id}, keywords={keywords}")
        relevant_memories = await search_relevant_memories_by_keywords(
            request.persona_id, keywords, request.user_message, request.user_id, request.session_id
        )
        print(f"✅ 메모리 검색 완료: {len(relevant_memories)}개 메모리 발견")
        
        # 유사한 과거 대화 검색
        similar_conversations = await search_similar_conversations(
            request.user_id, request.persona_id, analysis_data.get("topic", "")
        )
        
        # 트리거된 이벤트 확인
        triggered_events = []
        if analysis_data.get("triggers_event"):
            triggered_events = await get_triggered_events(
                request.persona_id, analysis_data.get("triggers_event")
            )
        
        # 6. 2차 생성 LLM 호출 (모든 컨텍스트 포함)
        generation_result = await call_generation_llm(
            persona, request.user_message, analysis_data,
            request.user_id, request.session_id, conversation_id,
            request.llm_provider, request.temperature,
            conversation_history, relationship_status,
            relevant_memories, similar_conversations, triggered_events
        )
        
        if not generation_result["success"]:
            return ChatResponse(
                success=False,
                error=f"2차 생성 실패: {generation_result['error']}"
            )
        
        # 5. 이미지 생성 처리 (이미지 생성이 활성화된 경우)
        image_data = {}
        if request.image_generation_enabled and generation_result["data"].get("image_prompt"):
            try:
                print(f"🖼️ 이미지 생성 시작: image_prompt='{generation_result['data']['image_prompt'][:100]}...'")
                
                image_service = await get_image_service()
                
                # 이미지 생성을 위한 대화 데이터 구성
                conversation_data = {
                    "image_prompt": generation_result["data"]["image_prompt"],
                    "ai_response": generation_result["data"]["main_response"],
                    "conversation_id": conversation_id
                }
                
                # 이미지 생성 호출
                image_result = await image_service.generate_image_for_conversation(
                    conversation_data=conversation_data,
                    user_id=request.user_id,
                    session_id=request.session_id,
                    provider="auto"  # 기본 프로바이더 사용 (gemini)
                )
                
                if image_result["success"]:
                    image_data = {
                        "image_file_path": image_result.get("file_path"),
                        "image_file_name": image_result.get("file_name"),
                        "image_url": image_result.get("image_url"),
                        "image_provider": image_result.get("provider"),
                        "image_model": image_result.get("model"),
                        "image_generation_cost": image_result.get("cost_usd", 0)
                    }
                    print(f"✅ 이미지 생성 완료: provider={image_result.get('provider')}, cost=${image_result.get('cost_usd', 0):.4f}")
                else:
                    print(f"❌ 이미지 생성 실패: {image_result.get('error')}")
                    
            except Exception as img_error:
                print(f"❌ 이미지 생성 처리 실패: {img_error}")
                import traceback
                traceback.print_exc()
        
        # 6. 데이터베이스 저장 (백그라운드 태스크) - 이미지 정보 포함
        background_tasks.add_task(
            save_conversation_to_db,
            request.user_id, request.session_id, conversation_id,
            request.persona_id, request.user_message,
            analysis_result["data"], generation_result["data"],
            generation_result["data"]["image_prompt"],  # 이미지 프롬프트 추가
            image_data  # 이미지 생성 결과 추가
        )
        
        # 7. 응답 데이터 구성 (이미지 정보 포함)
        response_data = {
            "conversation_id": conversation_id,
            "ai_response": generation_result["data"]["main_response"],
            "ai_emotion": generation_result["data"]["emotional_state"],
            "thinking_process": generation_result["data"].get("inner_thoughts", ""),
            "image_prompt": generation_result["data"]["image_prompt"],
            "analysis_confidence": analysis_result["data"].get("confidence", 0.85),
            "generation_confidence": 0.90,
            "total_tokens": analysis_result["tokens"] + generation_result["tokens"],
            "total_cost": analysis_result["cost"] + generation_result["cost"] + image_data.get("image_generation_cost", 0)
        }
        
        # 이미지 정보를 응답에 추가
        if image_data:
            response_data.update({
                "image_file_path": image_data.get("image_file_path"),
                "image_url": image_data.get("image_url"),
                "image_provider": image_data.get("image_provider")
            })
        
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

@router.get("/generated_images/{user_id}/{filename}")
async def serve_generated_image(user_id: str, filename: str):
    """생성된 이미지 파일 서빙"""
    try:
        # 이미지 파일 경로 구성
        image_path = Path("generated_images") / user_id / filename
        
        # 보안 검사: 경로 조작 공격 방지
        if not str(image_path).startswith("generated_images/"):
            raise HTTPException(status_code=403, detail="접근 권한이 없습니다")
        
        # 파일 존재 확인
        if not image_path.exists() or not image_path.is_file():
            raise HTTPException(status_code=404, detail="이미지를 찾을 수 없습니다")
        
        # 파일 형식 검증
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
        file_ext = image_path.suffix.lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(status_code=415, detail="지원하지 않는 이미지 형식입니다")
        
        # MIME 타입 결정
        media_type_map = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg', 
            '.png': 'image/png',
            '.webp': 'image/webp'
        }
        media_type = media_type_map.get(file_ext, 'image/jpeg')
        
        # 파일 반환
        return FileResponse(
            path=str(image_path),
            media_type=media_type,
            filename=filename,
            headers={
                "Cache-Control": "public, max-age=3600",  # 1시간 캐시
                "X-Content-Type-Options": "nosniff"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 이미지 서빙 실패: {e}")
        raise HTTPException(status_code=500, detail=f"이미지 서빙 실패: {str(e)}")

# 헬퍼 함수들

def determine_relationship_stage(intimacy: float, trust: float, affection: float, respect: float, attraction: float) -> str:
    """관계 지표를 기반으로 관계 단계 결정"""
    # 평균 관계 점수 계산 (attraction은 romantic 관계에서만 중요)
    relationship_score = (intimacy + trust + affection + respect) / 4
    
    # 관계 단계 결정 로직
    if relationship_score >= 80:
        return "close_friend" if attraction < 50 else "lover"
    elif relationship_score >= 60:
        return "good_friend" if attraction < 40 else "romantic_interest"
    elif relationship_score >= 40:
        return "friend" if attraction < 30 else "interested"
    elif relationship_score >= 20:
        return "familiar" if attraction < 20 else "attracted"
    else:
        return "acquaintance"

async def ensure_session_exists(user_id: str, session_id: str, persona_id: str):
    """세션이 존재하지 않으면 생성"""
    try:
        print(f"🔄 세션 존재 확인: user_id={user_id}, session_id={session_id}, persona_id={persona_id}")
        
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            
            # 먼저 user가 존재하는지 확인하고 없으면 생성
            user_result = await session.execute(text("""
                SELECT user_id FROM users WHERE user_id = :user_id
            """), {"user_id": user_id})
            
            user_row = user_result.fetchone()
            if not user_row:
                print(f"🔄 사용자 생성: {user_id}")
                # users 테이블에 사용자 추가 (user_id 컬럼에 값을 넣어야 함)
                await session.execute(text("""
                    INSERT INTO users (user_id, created_at) 
                    VALUES (:user_id, NOW())
                    ON CONFLICT (user_id) DO NOTHING
                """), {"user_id": user_id})
                await session.commit()
                print(f"✅ 사용자 생성 완료: {user_id}")
            
            # 세션 존재 확인
            existing_session = await session.execute(text("""
                SELECT id FROM conversation_sessions 
                WHERE user_id = :user_id AND session_id = :session_id AND persona_id = :persona_id
            """), {
                "user_id": user_id,
                "session_id": session_id,
                "persona_id": persona_id
            })
            
            session_row = existing_session.fetchone()
            if not session_row:
                print(f"🔄 새 conversation_session 생성: user_id={user_id}, session_id={session_id}, persona_id={persona_id}")
                # 세션이 없으면 생성
                await session.execute(text("""
                    INSERT INTO conversation_sessions (
                        user_id, session_id, persona_id, is_active, 
                        intimacy_level, trust_level, affection_level, respect_level, attraction_level,
                        current_stage, created_at, last_interaction_at
                    ) VALUES (
                        :user_id, :session_id, :persona_id, true,
                        15.0, 20.0, 15.0, 50.0, 10.0,
                        'acquaintance', NOW(), NOW()
                    )
                """), {
                    "user_id": user_id,
                    "session_id": session_id,
                    "persona_id": persona_id
                })
                await session.commit()
                print(f"✅ conversation_session 생성 완료")
            else:
                print(f"✅ 기존 conversation_session 존재: id={session_row[0]}")
            
        finally:
            await session.close()
            
    except Exception as e:
        print(f"❌ 세션 확인/생성 실패: {e}")
        import traceback
        traceback.print_exc()

async def get_recent_conversations(user_id: str, session_id: str, limit: int = 5):
    """최근 대화 내역 가져오기"""
    try:
        print(f"🔍 DB 대화 히스토리 조회 시작: user_id={user_id}, session_id={session_id}, limit={limit}")
        
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            
            # 세션 확인을 위한 로그 추가
            session_check = await session.execute(text("""
                SELECT id, user_id, session_id, persona_id FROM conversation_sessions 
                WHERE user_id = :user_id AND session_id = :session_id
            """), {
                "user_id": user_id,
                "session_id": session_id
            })
            session_rows = session_check.fetchall()
            print(f"🔍 세션 검색 결과: {len(session_rows)}개")
            for row in session_rows:
                print(f"  - DB id: {row[0]}, user_id: {row[1]}, session_id: {row[2]}, persona_id: {row[3]}")
            
            result = await session.execute(text("""
                SELECT c.user_message, c.ai_response, c.created_at
                FROM conversations c
                JOIN conversation_sessions cs ON c.session_id = cs.id
                WHERE cs.user_id = :user_id AND cs.session_id = :session_id
                ORDER BY c.created_at DESC
                LIMIT :limit
            """), {
                "user_id": user_id,
                "session_id": session_id,
                "limit": limit
            })
            
            conversations = []
            rows = result.fetchall()
            print(f"🔍 DB에서 조회된 대화 수: {len(rows)}")
            
            for i, row in enumerate(rows):
                conv = {
                    "user_message": row[0],
                    "ai_response": row[1],
                    "created_at": row[2]
                }
                conversations.append(conv)
                print(f"🔍 대화 {i+1}: user_message='{row[0][:50]}...', ai_response='{row[1][:50]}...'")
            
            # 시간순으로 정렬 (오래된 것 먼저)
            final_conversations = list(reversed(conversations))
            print(f"✅ 최종 반환되는 대화 히스토리 수: {len(final_conversations)}")
            return final_conversations
            
        finally:
            await session.close()
    except Exception as e:
        print(f"❌ 대화 히스토리 가져오기 실패: {e}")
        import traceback
        traceback.print_exc()
        return []

async def search_relevant_memories(persona_id: str, user_message: str):
    """관련 메모리 검색 (페르소나별 기억)"""
    try:
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            # 키워드 기반 메모리 검색 (실제로는 벡터 검색이 더 좋음)
            keywords = user_message.split()[:5]  # 간단한 키워드 추출
            
            result = await session.execute(text("""
                SELECT id, title, content, keywords, emotional_valence
                FROM memories
                WHERE persona_id = :persona_id
                AND (
                    content ILIKE ANY(:keywords)
                    OR keywords::text ILIKE ANY(:keywords)
                )
                ORDER BY importance_score DESC, created_at DESC
                LIMIT 5
            """), {
                "persona_id": persona_id,
                "keywords": [f"%{kw}%" for kw in keywords]
            })
            
            memories = []
            for row in result.fetchall():
                memories.append({
                    "id": row[0],
                    "title": row[1],
                    "content": row[2],
                    "keywords": row[3],
                    "emotional_valence": row[4]
                })
            
            return memories
            
        finally:
            await session.close()
    except Exception as e:
        print(f"메모리 검색 실패: {e}")
        return []

async def get_relationship_status(user_id: str, persona_id: str):
    """현재 관계 상태 가져오기 - conversation_sessions 테이블에서"""
    try:
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            result = await session.execute(text("""
                SELECT 
                    COALESCE(cs.intimacy_level, 15.0) as intimacy,
                    COALESCE(cs.trust_level, 20.0) as trust,
                    COALESCE(cs.affection_level, 15.0) as affection,
                    COALESCE(cs.respect_level, 50.0) as respect,
                    COALESCE(cs.attraction_level, 10.0) as attraction,
                    COALESCE(cs.current_stage, 'acquaintance') as stage
                FROM conversation_sessions cs
                WHERE cs.user_id = :user_id AND cs.persona_id = :persona_id
                AND cs.is_active = true
                ORDER BY cs.last_interaction_at DESC
                LIMIT 1
            """), {
                "user_id": user_id,
                "persona_id": persona_id
            })
            
            row = result.fetchone()
            if row:
                return {
                    "intimacy": float(row[0]),
                    "trust": float(row[1]),
                    "affection": float(row[2]),
                    "respect": float(row[3]),
                    "attraction": float(row[4]),
                    "stage": row[5]
                }
            else:
                # 기본값 반환
                return {
                    "intimacy": 15.0,
                    "trust": 20.0,
                    "affection": 15.0,
                    "respect": 50.0,
                    "attraction": 10.0,
                    "stage": "acquaintance"
                }
            
        finally:
            await session.close()
    except Exception as e:
        print(f"관계 상태 가져오기 실패: {e}")
        # 기본값 반환
        return {
            "intimacy": 15.0,
            "trust": 20.0,
            "affection": 15.0,
            "respect": 50.0,
            "attraction": 10.0,
            "stage": "acquaintance"
        }

async def search_relevant_memories_by_keywords(persona_id: str, keywords: List[str], user_message: str, user_id: str = None, session_id: str = None):
    """키워드 기반 메모리 검색"""
    try:
        print(f"🔍 메모리 검색 함수 진입: persona_id={persona_id}")
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            
            # 키워드와 원본 메시지 단어 조합
            all_keywords = keywords + user_message.split()[:3]
            print(f"🔍 검색 키워드: {all_keywords}")
            
            # 먼저 memories 테이블 존재 여부 확인
            table_check = await session.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'memories'
                );
            """))
            table_exists = table_check.fetchone()[0]
            print(f"🔍 memories 테이블 존재: {table_exists}")
            
            if not table_exists:
                print(f"❌ memories 테이블이 존재하지 않음")
                return []
            
            # memories 테이블의 총 개수 확인
            count_result = await session.execute(text("""
                SELECT COUNT(*) FROM memories
            """))
            total_memories = count_result.fetchone()[0]
            print(f"🔍 전체 메모리 개수: {total_memories}")
            
            result = await session.execute(text("""
                SELECT m.id, m.title, m.content, m.keywords, m.emotional_valence,
                       CASE WHEN c.session_id = cs.id THEN 1 ELSE 0 END as same_session
                FROM memories m
                LEFT JOIN conversations c ON m.source_conversation_id = c.id
                LEFT JOIN conversation_sessions cs ON c.session_id = cs.id AND cs.user_id = :user_id AND cs.session_id = :session_id
                WHERE m.persona_id = :persona_id
                AND (
                    m.content ILIKE ANY(:keywords)
                    OR m.keywords::text ILIKE ANY(:keywords)
                )
                ORDER BY same_session DESC, m.importance_score DESC, m.created_at DESC
                LIMIT 5
            """), {
                "persona_id": persona_id,
                "user_id": user_id or "unknown",
                "session_id": session_id or "unknown",
                "keywords": [f"%{kw}%" for kw in all_keywords]
            })
            
            memories = []
            for row in result.fetchall():
                memories.append({
                    "id": row[0],
                    "title": row[1],
                    "content": row[2],
                    "keywords": row[3],
                    "emotional_valence": row[4]
                })
            
            return memories
            
        finally:
            await session.close()
    except Exception as e:
        print(f"키워드 기반 메모리 검색 실패: {e}")
        return []

async def search_similar_conversations(user_id: str, persona_id: str, topic: str):
    """유사한 과거 대화 검색"""
    try:
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            from sqlalchemy import text
            
            # 주제가 유사한 대화 검색
            result = await session.execute(text("""
                SELECT c.user_message, c.ai_response, c.analysis_primary_emotion, c.created_at
                FROM conversations c
                JOIN conversation_sessions cs ON c.session_id = cs.id
                WHERE cs.user_id = :user_id 
                AND cs.persona_id = :persona_id
                AND c.created_at < NOW() - INTERVAL '1 day'
                ORDER BY c.created_at DESC
                LIMIT 3
            """), {
                "user_id": user_id,
                "persona_id": persona_id
            })
            
            conversations = []
            for row in result.fetchall():
                conversations.append({
                    "user_message": row[0],
                    "ai_response": row[1],
                    "emotion": row[2],
                    "created_at": row[3]
                })
            
            return conversations
            
        finally:
            await session.close()
    except Exception as e:
        print(f"유사 대화 검색 실패: {e}")
        return []

async def get_triggered_events(persona_id: str, event_id: str):
    """트리거된 이벤트 가져오기"""
    # 이벤트 시스템이 구현되면 활성화
    return []

async def call_analysis_llm(persona, user_message, user_id, session_id, conversation_id, 
                          provider=None, conversation_history=None, relationship_status=None, temperature=0.7):
    """1차 분석 LLM 호출 - Analysis Service 사용"""
    try:
        print(f"🚀 API에서 Analysis Service 호출 시작")
        
        # 관계 상태 정보 준비
        if not relationship_status:
            relationship_status = {
                "intimacy": 15.0,
                "trust": 20.0,
                "affection": 15.0,
                "respect": 50.0,
                "attraction": 10.0,
                "stage": "acquaintance"
            }
        
        # 대화 히스토리 포맷팅
        formatted_history = []
        if conversation_history:
            for conv in conversation_history[-3:]:  # 최근 3개만
                # timestamp를 문자열로 변환 (datetime 객체인 경우)
                timestamp = conv.get('created_at', datetime.now())
                if hasattr(timestamp, 'isoformat'):
                    timestamp_str = timestamp.isoformat()
                else:
                    timestamp_str = str(timestamp)
                    
                formatted_history.append({
                    "user": conv.get('user_message', ''),
                    "assistant": conv.get('ai_response', ''),
                    "timestamp": timestamp_str
                })
        
        # 페르소나 특성 정보 준비
        persona_traits = {
            "name": persona.profile.name,
            "age": persona.profile.age,
            "occupation": persona.profile.occupation,
            "mbti": persona.personality.mbti,
            "relationship_type": persona.profile.relationship_type,
            "speaking_style": persona.personality.speaking_style.vocabulary if hasattr(persona.personality, 'speaking_style') else "casual"
        }
        
        # 관계 컨텍스트 정보 준비
        relationship_context = {
            "intimacy": relationship_status.get('intimacy', 15.0),
            "trust": relationship_status.get('trust', 20.0), 
            "affection": relationship_status.get('affection', 15.0),
            "respect": relationship_status.get('respect', 50.0),
            "attraction": relationship_status.get('attraction', 10.0),
            "stage": relationship_status.get('stage', 'acquaintance'),
            "conversation_count": len(formatted_history)
        }
        
        # Analysis Service 요청 생성
        analysis_request = ConversationAnalysisRequest(
            user_message=user_message,
            persona_id=persona.profile.id,  # Use ID instead of name
            session_id=session_id,
            conversation_history=formatted_history,
            current_stage=relationship_status.get('stage', 'acquaintance'),
            persona_traits=persona_traits,
            relationship_context=relationship_context
        )
        
        print(f"✅ ConversationAnalysisRequest 생성 완료")
        
        # Analysis Service 호출
        analysis_result = await analysis_service.analyze_conversation(analysis_request)
        
        print(f"✅ Analysis Service 호출 완료: {type(analysis_result)}")
        
        # 결과 변환
        if analysis_result:
            analysis_data = analysis_result.analysis.model_dump()
            
            return {
                "success": True,
                "data": analysis_data,
                "tokens": 0,  # Analysis Service에서 토큰 정보를 별도로 관리
                "cost": 0.0   # Analysis Service에서 비용 정보를 별도로 관리
            }
        else:
            return {
                "success": False,
                "error": "Analysis Service 결과가 None"
            }
            
    except Exception as e:
        print(f"🚨 API Analysis Service 호출 실패: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }

async def call_generation_llm(persona, user_message, analysis_data, user_id, session_id, conversation_id, 
                            provider=None, temperature=0.7, conversation_history=None, relationship_status=None,
                            relevant_memories=None, similar_conversations=None, triggered_events=None):
    """2차 생성 LLM 호출 - Generation Service 사용"""
    try:
        print(f"🚀 API에서 Generation Service 호출 시작")
        
        # analysis_data를 UserAnalysis 객체로 변환
        if isinstance(analysis_data, dict):
            from app.schemas.llm_schemas import UserAnalysis
            user_analysis = UserAnalysis(**analysis_data)
        else:
            user_analysis = analysis_data
        
        # 관계 상태 메트릭스 처리
        if not relationship_status:
            relationship_status = {
                "intimacy": 15.0, "trust": 20.0, "affection": 15.0,
                "respect": 50.0, "attraction": 10.0, "stage": "acquaintance"
            }
        
        # 관계 메트릭스와 스테이지 분리
        relationship_metrics = {
            "intimacy": float(relationship_status.get('intimacy', 15.0)),
            "trust": float(relationship_status.get('trust', 20.0)),
            "affection": float(relationship_status.get('affection', 15.0)),
            "respect": float(relationship_status.get('respect', 50.0)),
            "attraction": float(relationship_status.get('attraction', 10.0))
        }
        current_stage = relationship_status.get('stage', 'acquaintance')
        
        # 페르소나 프로필 정보 준비
        persona_profile = {
            "name": persona.profile.name,
            "age": persona.profile.age,
            "occupation": persona.profile.occupation,
            "relationship_type": persona.profile.relationship_type,
            "personality": {
                "mbti": persona.personality.mbti,
                "traits": {
                    "positive": [{"trait": trait.trait, "strength": trait.strength} 
                               for trait in persona.personality.traits.positive[:5]] if hasattr(persona.personality, 'traits') else [],
                    "negative": [{"trait": trait.trait, "strength": trait.strength} 
                               for trait in persona.personality.traits.negative[:3]] if hasattr(persona.personality, 'traits') else []
                },
                "speaking_style": persona.personality.speaking_style.vocabulary if hasattr(persona.personality, 'speaking_style') else "casual"
            },
            "appearance": persona.appearance.model_dump() if hasattr(persona.appearance, 'model_dump') else {},
            "background": persona.profile.background if hasattr(persona.profile, 'background') else {}
        }
        
        # conversation_history timestamp 변환 처리
        formatted_conv_history = []
        if conversation_history:
            for conv in conversation_history:
                # datetime 객체를 문자열로 변환
                conv_formatted = conv.copy()
                if 'created_at' in conv_formatted and hasattr(conv_formatted['created_at'], 'isoformat'):
                    conv_formatted['created_at'] = conv_formatted['created_at'].isoformat()
                formatted_conv_history.append(conv_formatted)
        
        # Generation Service 요청 생성
        generation_request = ResponseGenerationRequest(
            original_message=user_message,
            user_analysis=user_analysis,
            persona_id=persona.profile.id,  # Use ID instead of name
            session_id=session_id,
            conversation_id=conversation_id,
            conversation_history=formatted_conv_history,
            relationship_metrics=relationship_metrics,
            current_stage=current_stage,
            persona_profile=persona_profile,
            relevant_memories=relevant_memories or [],
            similar_conversations=similar_conversations or [],
            triggered_events=triggered_events or [],
            available_dialogue_hints=[]
        )
        
        # Generation Service 호출
        generation_result = await generation_service.generate_response(generation_request)
        
        # 성공 응답 구성
        response_data = generation_result.response.model_dump()
        response_data["image_prompt"] = generation_result.image_prompt
        
        return {
            "success": True,
            "data": response_data,
            "tokens": 0,  # Generation Service에서 계산됨
            "cost": 0.0   # Generation Service에서 계산됨
        }
        
    except Exception as e:
        print(f"🚨 API Generation Service 호출 실패: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }

async def save_conversation_to_db(user_id, session_id, conversation_id, persona_id, user_message, analysis_data, generation_data, image_prompt, image_data=None):
    """대화 데이터베이스 저장 (백그라운드 태스크)"""
    try:
        from app.database.models import PostgreSQLDatabaseManager
        from sqlalchemy import text
        import json
        
        # 데이터베이스 연결
        db_manager = PostgreSQLDatabaseManager()
        session = await db_manager.get_session()
        
        try:
            # 세션의 DB ID 가져오기 (이미 ensure_session_exists에서 생성됨)
            session_result = await session.execute(text("""
                SELECT id FROM conversation_sessions 
                WHERE user_id = :user_id AND session_id = :session_id AND persona_id = :persona_id
            """), {
                "user_id": user_id,
                "session_id": session_id,
                "persona_id": persona_id
            })
            
            db_session_id = session_result.fetchone()[0]
            print(f"🔍 DB session_id: {db_session_id}")
            
            # 1. 대화 기록 저장 (이미지 정보 포함)
            await session.execute(text("""
                INSERT INTO conversations (
                    id, session_id, user_message, ai_response, 
                    analysis_primary_emotion, analysis_confidence, generation_confidence,
                    emotional_state, inner_thoughts, image_prompt, 
                    image_generation_enabled, image_file_path, image_file_name,
                    image_url, image_provider, image_model, image_generation_cost,
                    created_at
                )
                VALUES (
                    :id, :session_id, :user_message, :ai_response, 
                    :analysis_primary_emotion, :analysis_confidence, :generation_confidence,
                    :emotional_state, :inner_thoughts, :image_prompt,
                    :image_generation_enabled, :image_file_path, :image_file_name,
                    :image_url, :image_provider, :image_model, :image_generation_cost,
                    NOW()
                )
            """), {
                "id": conversation_id,
                "session_id": db_session_id,  # DB session_id (UUID) 사용
                "user_message": user_message,
                "ai_response": generation_data.get("main_response", ""),
                "analysis_primary_emotion": analysis_data.get("primary_emotion", "neutral"),
                "analysis_confidence": analysis_data.get("confidence", 0.8),
                "generation_confidence": 0.9,
                "emotional_state": generation_data.get("emotional_state", "neutral"),
                "inner_thoughts": generation_data.get("inner_thoughts", ""),
                "image_prompt": image_prompt,
                # 이미지 생성 관련 필드들
                "image_generation_enabled": image_data is not None,
                "image_file_path": image_data.get("image_file_path") if image_data else None,
                "image_file_name": image_data.get("image_file_name") if image_data else None,
                "image_url": image_data.get("image_url") if image_data else None,
                "image_provider": image_data.get("image_provider") if image_data else None,
                "image_model": image_data.get("image_model") if image_data else None,
                "image_generation_cost": image_data.get("image_generation_cost", 0.0) if image_data else 0.0
            })
            
            # 2. 관계 상태 업데이트
            if analysis_data:
                # 현재 관계 상태 조회
                current_result = await session.execute(text("""
                    SELECT intimacy_level, trust_level, affection_level, respect_level, attraction_level
                    FROM conversation_sessions 
                    WHERE user_id = :user_id AND persona_id = :persona_id AND is_active = true
                    ORDER BY last_interaction_at DESC LIMIT 1
                """), {"user_id": user_id, "persona_id": persona_id})
                
                current_row = current_result.fetchone()
                if current_row:
                    # 현재 값들
                    current_intimacy = float(current_row[0])
                    current_trust = float(current_row[1])
                    current_affection = float(current_row[2])
                    current_respect = float(current_row[3])
                    current_attraction = float(current_row[4])
                    
                    # 원시 영향도 가져오기
                    raw_intimacy_impact = analysis_data.get("intimacy_impact", 0.0)
                    raw_trust_impact = analysis_data.get("trust_impact", 0.0)
                    raw_affection_impact = analysis_data.get("affection_impact", 0.0)
                    raw_respect_impact = analysis_data.get("respect_impact", 0.0)
                    raw_attraction_impact = analysis_data.get("attraction_impact", 0.0)
                    
                    # 변화량 제한 (현실적인 발전을 위해)
                    def limit_change(impact, current_value):
                        # 관계 수치가 높을수록 변화 저항 증가
                        resistance_factor = 1 - (current_value / 200)  # 100에 가까울수록 저항 증가
                        limited_impact = impact * max(0.1, resistance_factor)
                        
                        # 절대 한계: 한 번에 최대 2.0까지만 변화
                        return max(-2.0, min(2.0, limited_impact))
                    
                    # 제한된 영향도 적용
                    limited_intimacy_impact = limit_change(raw_intimacy_impact, current_intimacy)
                    limited_trust_impact = limit_change(raw_trust_impact, current_trust)
                    limited_affection_impact = limit_change(raw_affection_impact, current_affection)
                    limited_respect_impact = limit_change(raw_respect_impact, current_respect)
                    limited_attraction_impact = limit_change(raw_attraction_impact, current_attraction)
                    
                    print(f"🔍 변화량 조정: intimacy {raw_intimacy_impact:.1f}→{limited_intimacy_impact:.1f}, trust {raw_trust_impact:.1f}→{limited_trust_impact:.1f}")
                    
                    # 새로운 값 계산
                    new_intimacy = current_intimacy + limited_intimacy_impact
                    new_trust = current_trust + limited_trust_impact
                    new_affection = current_affection + limited_affection_impact
                    new_respect = current_respect + limited_respect_impact
                    new_attraction = current_attraction + limited_attraction_impact
                    
                    # 범위 제한 (0-100)
                    new_intimacy = max(0, min(100, new_intimacy))
                    new_trust = max(0, min(100, new_trust))
                    new_affection = max(0, min(100, new_affection))
                    new_respect = max(0, min(100, new_respect))
                    new_attraction = max(0, min(100, new_attraction))
                    
                    # 관계 단계 계산
                    current_stage = determine_relationship_stage(new_intimacy, new_trust, new_affection, new_respect, new_attraction)
                    
                    print(f"🔄 관계 수치 업데이트: intimacy={new_intimacy:.1f}, trust={new_trust:.1f}, affection={new_affection:.1f}")
                    print(f"  새로운 관계 단계: {current_stage}")
                    
                    # 관계 상태 업데이트 (관계 단계 포함)
                    await session.execute(text("""
                        UPDATE conversation_sessions 
                        SET intimacy_level = :intimacy, trust_level = :trust, affection_level = :affection,
                            respect_level = :respect, attraction_level = :attraction, 
                            current_stage = :current_stage, last_interaction_at = NOW()
                        WHERE user_id = :user_id AND persona_id = :persona_id AND is_active = true
                    """), {
                        "intimacy": new_intimacy,
                        "trust": new_trust,
                        "affection": new_affection,
                        "respect": new_respect,
                        "attraction": new_attraction,
                        "current_stage": current_stage,
                        "user_id": user_id,
                        "persona_id": persona_id
                    })
            
            await session.commit()
            print(f"✅ 대화 및 관계 상태 저장 완료")
            
        except Exception as e:
            await session.rollback()
            print(f"❌ DB 저장 실패: {e}")
        finally:
            await session.close()
        
        # 3. 메모리 자동 저장 (중요한 순간이거나 메모리 저장이 필요한 경우)
        if analysis_data and (analysis_data.get("is_important_moment", False) or analysis_data.get("requires_memory_storage", False)):
            try:
                print(f"💾 메모리 자동 저장 시작: user_id={user_id}, is_important={analysis_data.get('is_important_moment')}, requires_storage={analysis_data.get('requires_memory_storage')}")
                
                from app.services.database_service import DatabaseService
                from app.schemas.llm_schemas import ConversationAnalysisResponse, UserAnalysis
                
                # ConversationAnalysisResponse 객체 재구성
                analysis_obj = UserAnalysis(
                    primary_emotion=analysis_data.get("primary_emotion", "neutral"),
                    emotion_intensity=analysis_data.get("emotion_intensity", 0.5),
                    intent=analysis_data.get("intent", "casual_talk"),
                    topic=analysis_data.get("topic", "other"),
                    intimacy_impact=analysis_data.get("intimacy_impact", 0.0),
                    trust_impact=analysis_data.get("trust_impact", 0.0),
                    affection_impact=analysis_data.get("affection_impact", 0.0),
                    respect_impact=analysis_data.get("respect_impact", 0.0),
                    attraction_impact=analysis_data.get("attraction_impact", 0.0),
                    impact_reason=analysis_data.get("impact_reason", ""),
                    keywords=analysis_data.get("keywords", []),
                    mentioned_topics=analysis_data.get("mentioned_topics", []),
                    requires_memory_storage=analysis_data.get("requires_memory_storage", False),
                    is_important_moment=analysis_data.get("is_important_moment", False),
                    triggers_event=analysis_data.get("triggers_event", None)
                )
                
                analysis_response = ConversationAnalysisResponse(
                    analysis=analysis_obj,
                    confidence_score=analysis_data.get("confidence_score", 0.85),
                    processing_notes=analysis_data.get("processing_notes", None)
                )
                
                db_service = DatabaseService()
                memory_id = await db_service.save_memory_from_conversation(
                    user_id=user_id,
                    persona_id=persona_id,
                    conversation_id=conversation_id,
                    content=user_message,
                    analysis_result=analysis_response
                )
                print(f"✅ 메모리 저장 완료: memory_id={memory_id}")
                
            except Exception as memory_error:
                print(f"❌ 메모리 저장 실패: {memory_error}")
                import traceback
                traceback.print_exc()
            
    except Exception as e:
        print(f"❌ DB 연결 실패: {e}")
