"""
PostgreSQL + pgvector 데이터베이스 서비스
대화, 비용 추적, 메모리 저장 및 벡터 검색 기능
"""

import asyncio
import json
import os
from datetime import datetime, date
from typing import Dict, List, Optional, Any, Tuple
from uuid import UUID, uuid4
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, func, desc, and_, or_, select
from sqlalchemy.exc import IntegrityError
import openai
from dotenv import load_dotenv

from ..database.models import (
    postgresql_db_manager, get_postgresql_db_manager,
    User, ConversationSession, Conversation, Memory, 
    LLMAPICall, DailyCostSummary
)
from ..schemas.llm_schemas import (
    ConversationAnalysisResponse, ResponseGenerationResponse,
    LLMResponse
)

# 환경 변수 로드
load_dotenv()


class DatabaseService:
    """PostgreSQL + pgvector 데이터베이스 서비스"""
    
    def __init__(self):
        """초기화"""
        self.openai_client = openai.AsyncOpenAI(api_key=os.getenv('OPENAI_API_KEY'))
    
    async def get_session(self) -> AsyncSession:
        """데이터베이스 세션 생성"""
        manager = await get_postgresql_db_manager()
        return await manager.get_session()
    
    # ===== 1. 사용자 및 세션 관리 =====
    
    async def get_or_create_user(self, user_id: str, metadata: Optional[Dict] = None) -> User:
        """사용자 생성 또는 조회"""
        session = await self.get_session()
        try:
            # 기존 사용자 조회
            result = await session.execute(
                select(User).where(User.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                user = User(
                    user_id=user_id,
                    user_metadata=metadata or {}
                )
                session.add(user)
                try:
                    await session.commit()
                    print(f"✅ 새 사용자 생성: {user_id}")
                except IntegrityError:
                    await session.rollback()
                    # 동시성 문제로 이미 생성된 경우 다시 조회
                    result = await session.execute(
                        select(User).where(User.user_id == user_id)
                    )
                    user = result.scalar_one()
            
            return user
        finally:
            await session.close()
    
    async def get_or_create_session(self, user_id: str, session_id: str, 
                                   persona_id: str, initial_state: Optional[Dict] = None) -> ConversationSession:
        """대화 세션 생성 또는 조회"""
        session = await self.get_session()
        try:
            # 기존 세션 조회
            result = await session.execute(
                select(ConversationSession).where(
                    and_(
                        ConversationSession.user_id == user_id,
                        ConversationSession.session_id == session_id,
                        ConversationSession.persona_id == persona_id
                    )
                )
            )
            conv_session = result.scalar_one_or_none()
            
            if not conv_session:
                # 사용자 먼저 생성/조회
                await self.get_or_create_user(user_id)
                
                conv_session = ConversationSession(
                    user_id=user_id,
                    session_id=session_id,
                    persona_id=persona_id,
                    current_stage=initial_state.get('current_stage', 'stranger') if initial_state else 'stranger',
                    intimacy_level=Decimal(str(initial_state.get('intimacy_level', 5.0))) if initial_state else Decimal('5.0'),
                    trust_level=Decimal(str(initial_state.get('trust_level', 10.0))) if initial_state else Decimal('10.0'),
                    affection_level=Decimal(str(initial_state.get('affection_level', 15.0))) if initial_state else Decimal('15.0'),
                    respect_level=Decimal(str(initial_state.get('respect_level', 20.0))) if initial_state else Decimal('20.0'),
                    attraction_level=Decimal(str(initial_state.get('attraction_level', 10.0))) if initial_state else Decimal('10.0')
                )
                session.add(conv_session)
                await session.commit()
                print(f"✅ 새 대화 세션 생성: {user_id}/{session_id}/{persona_id}")
            
            return conv_session
        finally:
            await session.close()
    
    # ===== 2. 임베딩 생성 =====
    
    async def generate_and_store_embedding(self, text: str) -> List[float]:
        """텍스트에서 임베딩 생성"""
        try:
            response = await self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            embedding = response.data[0].embedding
            print(f"✅ 임베딩 생성 완료: {len(embedding)}차원")
            return embedding
        except Exception as e:
            print(f"❌ 임베딩 생성 실패: {e}")
            return []
    
    # ===== 3. 대화 저장 =====
    
    async def save_conversation(self, 
                               user_id: str, 
                               session_id: str, 
                               persona_id: str,
                               user_message: str,
                               analysis_result: ConversationAnalysisResponse,
                               generation_result: ResponseGenerationResponse,
                               api_call_metadata: Optional[Dict] = None) -> str:
        """대화 및 분석 결과 저장"""
        db_session = await self.get_session()
        try:
            # 세션 확인/생성
            conv_session = await self.get_or_create_session(user_id, session_id, persona_id)
            
            # 사용자 메시지 임베딩 생성
            user_embedding = await self.generate_and_store_embedding(user_message)
            
            # 분석 결과에서 데이터 추출
            analysis = analysis_result.analysis
            primary_emotion_str = analysis.primary_emotion.value if hasattr(analysis.primary_emotion, 'value') else str(analysis.primary_emotion)
            secondary_emotion_str = analysis.secondary_emotion.value if hasattr(analysis.secondary_emotion, 'value') else str(analysis.secondary_emotion)
            intent_str = analysis.intent.value if hasattr(analysis.intent, 'value') else str(analysis.intent)
            topic_str = analysis.topic.value if hasattr(analysis.topic, 'value') else str(analysis.topic)
            
            # 대화 기록 생성
            conversation = Conversation(
                session_id=conv_session.id,
                user_message=user_message,
                user_message_embedding=user_embedding,
                
                # 1차 분석 결과
                analysis_primary_emotion=primary_emotion_str,
                analysis_secondary_emotion=secondary_emotion_str,
                analysis_emotion_intensity=Decimal(str(analysis.emotion_intensity)),
                analysis_intent=intent_str,
                analysis_topic=topic_str,
                analysis_keywords=json.dumps(analysis.keywords),
                analysis_mentioned_topics=json.dumps(analysis.mentioned_topics),
                
                # 관계 영향 분석
                intimacy_impact=Decimal(str(analysis.intimacy_impact)),
                trust_impact=Decimal(str(analysis.trust_impact)),
                affection_impact=Decimal(str(analysis.affection_impact)),
                respect_impact=Decimal(str(analysis.respect_impact)),
                attraction_impact=Decimal(str(analysis.attraction_impact)),
                impact_reason=analysis.impact_reason,
                
                # 분석 메타데이터
                requires_memory_storage=analysis.requires_memory_storage,
                is_important_moment=analysis.is_important_moment,
                triggered_event=getattr(analysis, 'triggered_event', None),
                analysis_confidence=Decimal(str(analysis_result.confidence_score)),
                
                # AI 응답
                ai_response=generation_result.response.main_response,
                response_tone=generation_result.response.response_tone,
                response_style=generation_result.response.response_style,
                emotional_state=generation_result.response.emotional_state,
                
                # 응답 세부사항
                emotional_expression=json.dumps(generation_result.response.emotional_expression.__dict__ if hasattr(generation_result.response.emotional_expression, '__dict__') else generation_result.response.emotional_expression),
                dialogue_actions=json.dumps([action.__dict__ if hasattr(action, '__dict__') else action for action in generation_result.response.dialogue_actions]),
                scene_context=json.dumps(generation_result.response.scene_context.__dict__ if hasattr(generation_result.response.scene_context, '__dict__') else generation_result.response.scene_context),
                outfit_choice=json.dumps(generation_result.response.outfit_choice.__dict__ if hasattr(generation_result.response.outfit_choice, '__dict__') else generation_result.response.outfit_choice),
                pose_and_gesture=json.dumps(generation_result.response.pose_and_gesture.__dict__ if hasattr(generation_result.response.pose_and_gesture, '__dict__') else generation_result.response.pose_and_gesture),
                conversation_hints=json.dumps(generation_result.response.conversation_hints),
                inner_thoughts=generation_result.response.inner_thoughts,
                
                # 이미지 정보
                image_prompt=generation_result.image_prompt,
                image_url=getattr(generation_result, 'image_url', None),
                
                # 생성 메타데이터
                generation_confidence=Decimal(str(generation_result.generation_confidence)),
                used_events=json.dumps(generation_result.used_events),
                reasoning_trace=generation_result.reasoning_trace
            )
            
            db_session.add(conversation)
            await db_session.commit()
            
            conversation_id = str(conversation.id)
            print(f"✅ 대화 저장 완료: {conversation_id}")
            
            # 메모리 저장이 필요한 경우
            if analysis.requires_memory_storage:
                await self.save_memory_from_conversation(
                    user_id=user_id,
                    persona_id=persona_id,
                    conversation_id=conversation_id,
                    content=user_message,
                    analysis_result=analysis_result
                )
            
            return conversation_id
            
        except Exception as e:
            await db_session.rollback()
            print(f"❌ 대화 저장 실패: {e}")
            raise
        finally:
            await db_session.close()
    
    # ===== 4. 메모리 저장 및 검색 =====
    
    async def save_memory_from_conversation(self, 
                                          user_id: str, 
                                          persona_id: str,
                                          conversation_id: str,
                                          content: str,
                                          analysis_result: ConversationAnalysisResponse) -> str:
        """대화에서 메모리 추출 및 저장"""
        db_session = await self.get_session()
        try:
            analysis = analysis_result.analysis
            
            # 메모리 제목 생성
            title = f"{analysis.primary_emotion.value if hasattr(analysis.primary_emotion, 'value') else str(analysis.primary_emotion)} 대화"
            if analysis.topic:
                topic_str = analysis.topic.value if hasattr(analysis.topic, 'value') else str(analysis.topic)
                title += f" - {topic_str}"
            
            # 메모리 내용 임베딩 생성
            memory_embedding = await self.generate_and_store_embedding(content)
            
            # 중요도 점수 계산 (감정 강도 + 중요한 순간 여부)
            importance_score = float(analysis.emotion_intensity)
            if analysis.is_important_moment:
                importance_score = min(1.0, importance_score + 0.3)
            
            # 감정 원자가 계산 (긍정적 감정은 +, 부정적 감정은 -)
            positive_emotions = ['happy', 'excited', 'love', 'grateful', 'confident', 'hopeful']
            negative_emotions = ['sad', 'angry', 'frustrated', 'worried', 'disappointed', 'jealous']
            
            emotion_str = analysis.primary_emotion.value if hasattr(analysis.primary_emotion, 'value') else str(analysis.primary_emotion)
            if emotion_str.lower() in positive_emotions:
                emotional_valence = float(analysis.emotion_intensity)
            elif emotion_str.lower() in negative_emotions:
                emotional_valence = -float(analysis.emotion_intensity)
            else:
                emotional_valence = 0.0
            
            memory = Memory(
                user_id=user_id,
                persona_id=persona_id,
                memory_type='conversation',
                title=title,
                content=content,
                content_embedding=memory_embedding,
                source_conversation_id=conversation_id,
                importance_score=Decimal(str(importance_score)),
                emotional_valence=Decimal(str(emotional_valence)),
                context=json.dumps({
                    'emotion': emotion_str,
                    'intensity': float(analysis.emotion_intensity),
                    'keywords': analysis.keywords,
                    'mentioned_topics': analysis.mentioned_topics
                }),
                keywords=json.dumps(analysis.keywords),
                tags=analysis.mentioned_topics or []
            )
            
            db_session.add(memory)
            await db_session.commit()
            
            memory_id = str(memory.id)
            print(f"✅ 메모리 저장 완료: {memory_id} (중요도: {importance_score})")
            return memory_id
            
        except Exception as e:
            await db_session.rollback()
            print(f"❌ 메모리 저장 실패: {e}")
            raise
        finally:
            await db_session.close()
    
    async def search_memories(self, 
                            user_id: str, 
                            persona_id: str,
                            query_keywords: List[str] = None,
                            query_text: str = None,
                            limit: int = 5,
                            min_importance: float = 0.0) -> List[Dict]:
        """키워드 및 벡터 유사도를 통한 메모리 검색"""
        db_session = await self.get_session()
        try:
            # 기본 쿼리
            query = select(Memory).where(
                and_(
                    Memory.user_id == user_id,
                    Memory.persona_id == persona_id,
                    Memory.importance_score >= min_importance
                )
            )
            
            # 키워드 검색 조건 추가
            if query_keywords:
                keyword_conditions = []
                for keyword in query_keywords:
                    # JSONB 키워드 검색 - 문자열 내 포함 검색으로 변경
                    keyword_conditions.append(
                        text(f"keywords::text ILIKE '%{keyword}%'")
                    )
                if keyword_conditions:
                    query = query.where(or_(*keyword_conditions))
            
            # 벡터 유사도 검색 (query_text가 있는 경우)
            if query_text:
                query_embedding = await self.generate_and_store_embedding(query_text)
                if query_embedding:
                    # pgvector 코사인 유사도 검색 - 벡터를 문자열로 변환
                    embedding_str = '[' + ','.join(map(str, query_embedding)) + ']'
                    # DISTINCT 사용시 ORDER BY 컬럼도 SELECT에 포함
                    query = query.add_columns(
                        text(f"content_embedding <=> '{embedding_str}' as similarity_score")
                    ).order_by(text("similarity_score"))
            else:
                # 중요도순 정렬
                query = query.order_by(desc(Memory.importance_score))
            
            # 제한 적용 (DISTINCT는 벡터 검색시에만)
            query = query.limit(limit)
            
            result = await db_session.execute(query)
            
            # 벡터 검색의 경우 튜플 결과를 처리
            if query_text and query_embedding:
                # 결과가 (Memory, similarity_score) 튜플 형태
                rows = result.all()
                memories = [row[0] for row in rows]  # Memory 객체만 추출
            else:
                memories = result.scalars().all()
            
            # 딕셔너리 형태로 변환
            memory_list = []
            for memory in memories:
                memory_dict = {
                    'id': str(memory.id),
                    'title': memory.title,
                    'content': memory.content,
                    'memory_type': memory.memory_type,
                    'importance_score': float(memory.importance_score),
                    'emotional_valence': float(memory.emotional_valence),
                    'keywords': json.loads(memory.keywords) if memory.keywords else [],
                    'tags': memory.tags or [],
                    'context': json.loads(memory.context) if memory.context else {},
                    'created_at': memory.created_at.isoformat() if memory.created_at else None,
                    'source_conversation_id': str(memory.source_conversation_id) if memory.source_conversation_id else None
                }
                memory_list.append(memory_dict)
            
            print(f"✅ 메모리 검색 완료: {len(memory_list)}개 발견")
            if query_keywords:
                print(f"   키워드: {query_keywords}")
            if query_text:
                print(f"   벡터 검색: {query_text[:50]}...")
            
            return memory_list
            
        except Exception as e:
            print(f"❌ 메모리 검색 실패: {e}")
            return []
        finally:
            await db_session.close()
    
    # ===== 5. 비용 추적 =====
    
    def save_llm_api_call(self, 
                         request_id: str,
                         call_stage: int,
                         provider: str,
                         model_name: str,
                         input_tokens: int,
                         output_tokens: int,
                         cost_per_input_token: float,
                         cost_per_output_token: float,
                         processing_time_ms: int = None,
                         user_id: str = None,
                         session_id: str = None,
                         conversation_id: str = None,
                         response_success: bool = True,
                         error_message: str = None,
                         request_data: Dict = None):
        """LLM API 호출 기록 저장 (동기 함수 - 기존 호환성)"""
        # 동기 세션 사용
        sync_session = postgresql_db_manager.get_sync_session()
        try:
            api_call = LLMAPICall(
                request_id=request_id,
                call_stage=call_stage,
                user_id=user_id,
                session_id=session_id,
                conversation_id=conversation_id,
                provider=provider,
                model_name=model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost_per_input_token=Decimal(str(cost_per_input_token)),
                cost_per_output_token=Decimal(str(cost_per_output_token)),
                processing_time_ms=processing_time_ms,
                request_data=request_data,
                response_success=response_success,
                error_message=error_message
            )
            
            sync_session.add(api_call)
            sync_session.commit()
            print(f"✅ API 호출 기록 저장: {request_id} (Stage {call_stage})")
            
        except Exception as e:
            sync_session.rollback()
            print(f"❌ API 호출 기록 저장 실패: {e}")
        finally:
            sync_session.close()
    
    async def get_cost_summary(self, 
                              user_id: str = None, 
                              start_date: date = None, 
                              end_date: date = None) -> Dict:
        """비용 요약 조회"""
        db_session = await self.get_session()
        try:
            query = select(LLMAPICall)
            
            # 사용자 필터
            if user_id:
                query = query.where(LLMAPICall.user_id == user_id)
            
            # 날짜 필터
            if start_date:
                query = query.where(LLMAPICall.call_date >= start_date)
            if end_date:
                query = query.where(LLMAPICall.call_date <= end_date)
            
            result = await db_session.execute(query)
            api_calls = result.scalars().all()
            
            # 집계 계산
            total_calls = len(api_calls)
            total_cost = sum(float(call.total_cost) for call in api_calls)
            total_tokens = sum(call.total_tokens for call in api_calls)
            
            stage_1_calls = len([call for call in api_calls if call.call_stage == 1])
            stage_2_calls = len([call for call in api_calls if call.call_stage == 2])
            
            stage_1_cost = sum(float(call.total_cost) for call in api_calls if call.call_stage == 1)
            stage_2_cost = sum(float(call.total_cost) for call in api_calls if call.call_stage == 2)
            
            return {
                'total_calls': total_calls,
                'total_cost': total_cost,
                'total_tokens': total_tokens,
                'stage_1_calls': stage_1_calls,
                'stage_2_calls': stage_2_calls,
                'stage_1_cost': stage_1_cost,
                'stage_2_cost': stage_2_cost,
                'average_cost_per_call': total_cost / max(1, total_calls),
                'period': {
                    'start_date': start_date.isoformat() if start_date else None,
                    'end_date': end_date.isoformat() if end_date else None
                }
            }
            
        except Exception as e:
            print(f"❌ 비용 요약 조회 실패: {e}")
            return {}
        finally:
            await db_session.close()


# 전역 데이터베이스 서비스 인스턴스
database_service = DatabaseService()