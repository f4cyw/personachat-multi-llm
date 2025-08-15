"""
관계 시스템 서비스
다차원적 관계 지표를 통한 관계 발전 추적 및 관리
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from pydantic import BaseModel, Field
from enum import Enum
import math

from .persona_service import PersonaService, CompletePersona


class RelationshipMetrics(BaseModel):
    """관계 지표 모델"""
    intimacy: float = Field(default=0.0, ge=0.0, le=100.0, description="친밀도")
    trust: float = Field(default=0.0, ge=0.0, le=100.0, description="신뢰도") 
    affection: float = Field(default=0.0, ge=0.0, le=100.0, description="호감도")
    respect: float = Field(default=0.0, ge=0.0, le=100.0, description="존중도")
    attraction: float = Field(default=0.0, ge=0.0, le=100.0, description="매력도 (연인관계용)")


class ConversationImpact(BaseModel):
    """대화의 관계 영향도"""
    intimacy_change: float = Field(default=0.0, ge=-10.0, le=10.0)
    trust_change: float = Field(default=0.0, ge=-10.0, le=10.0) 
    affection_change: float = Field(default=0.0, ge=-10.0, le=10.0)
    respect_change: float = Field(default=0.0, ge=-10.0, le=10.0)
    attraction_change: float = Field(default=0.0, ge=-10.0, le=10.0)
    
    # 변화 이유
    reason: str = ""
    intensity: float = Field(default=1.0, ge=0.1, le=3.0, description="변화 강도")


class RelationshipState(BaseModel):
    """현재 관계 상태 (세션별 관리)"""
    user_id: str
    persona_id: str
    session_id: str  # 대화 세션 ID 추가
    relationship_type: str  # "romantic" or "friendship"
    
    # 현재 지표
    metrics: RelationshipMetrics
    
    # 관계 단계
    current_stage: str
    days_at_stage: int = 0
    total_days: int = 0
    
    # 대화 기록
    conversation_count: int = 0
    last_conversation: Optional[datetime] = None
    
    # 특별 이벤트
    triggered_events: List[str] = Field(default_factory=list)
    pending_events: List[str] = Field(default_factory=list)
    
    # 메타데이터
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class RelationshipChange(BaseModel):
    """관계 변화 기록"""
    timestamp: datetime = Field(default_factory=datetime.now)
    user_id: str
    persona_id: str
    session_id: str  # 세션 ID 추가
    
    # 변화 전후
    before_stage: str
    after_stage: str
    before_metrics: RelationshipMetrics
    after_metrics: RelationshipMetrics
    
    # 변화 원인
    conversation_impact: ConversationImpact
    triggered_events: List[str] = Field(default_factory=list)
    
    # 단계 전환 여부
    stage_changed: bool = False


class RelationshipService:
    """관계 관리 서비스"""
    
    def __init__(self, persona_service: Optional[PersonaService] = None):
        self.persona_service = persona_service or PersonaService()
        self.active_relationships: Dict[str, RelationshipState] = {}
        
    def _get_relationship_key(self, user_id: str, persona_id: str, session_id: str) -> str:
        """관계 키 생성 (세션별)"""
        return f"{user_id}:{persona_id}:{session_id}"
    
    def get_initial_metrics(self, persona: CompletePersona) -> RelationshipMetrics:
        """초기 관계 지표 설정"""
        relationship_type = persona.profile.relationship_type
        
        if relationship_type == "romantic":
            return RelationshipMetrics(
                intimacy=5.0,
                trust=10.0, 
                affection=15.0,
                respect=20.0,
                attraction=10.0
            )
        elif relationship_type == "friendship":
            return RelationshipMetrics(
                intimacy=10.0,
                trust=15.0,
                affection=10.0, 
                respect=25.0,
                attraction=0.0  # 친구관계에서는 사용하지 않음
            )
        else:
            # 기본값
            return RelationshipMetrics()
    
    def get_initial_stage(self, persona: CompletePersona) -> str:
        """초기 관계 단계 반환"""
        relationship_type = persona.profile.relationship_type
        stages = persona.relationship.stages.get(relationship_type, [])
        
        if stages:
            return stages[0].stage
        return "unknown"
    
    def initialize_relationship(self, user_id: str, persona_id: str, session_id: str) -> RelationshipState:
        """관계 초기화"""
        persona = self.persona_service.get_persona(persona_id)
        if not persona:
            raise ValueError(f"페르소나 {persona_id}를 찾을 수 없습니다")
        
        initial_metrics = self.get_initial_metrics(persona)
        initial_stage = self.get_initial_stage(persona)
        
        relationship = RelationshipState(
            user_id=user_id,
            persona_id=persona_id,
            session_id=session_id,
            relationship_type=persona.profile.relationship_type,
            metrics=initial_metrics,
            current_stage=initial_stage,
            days_at_stage=0,
            total_days=0,
            conversation_count=0
        )
        
        key = self._get_relationship_key(user_id, persona_id, session_id)
        self.active_relationships[key] = relationship
        
        return relationship
    
    def get_relationship(self, user_id: str, persona_id: str, session_id: str) -> Optional[RelationshipState]:
        """관계 상태 조회"""
        key = self._get_relationship_key(user_id, persona_id, session_id)
        return self.active_relationships.get(key)
    
    def calculate_stage_requirements(self, persona: CompletePersona, stage: str) -> Dict[str, float]:
        """특정 단계의 요구사항 반환"""
        relationship_type = persona.profile.relationship_type
        stages = persona.relationship.stages.get(relationship_type, [])
        
        for stage_info in stages:
            if stage_info.stage == stage:
                # 요구사항을 float로 변환
                requirements = {}
                for metric, values in stage_info.requirements.items():
                    if isinstance(values, list) and len(values) >= 2:
                        requirements[f"{metric}_min"] = float(values[0])
                        requirements[f"{metric}_max"] = float(values[1]) if values[1] is not None else 100.0
                    else:
                        requirements[f"{metric}_min"] = float(values[0]) if isinstance(values, list) else float(values)
                return requirements
        
        return {}
    
    def check_stage_transition(self, relationship: RelationshipState, persona: CompletePersona) -> Optional[str]:
        """다음 단계로의 전환 가능성 확인"""
        relationship_type = persona.profile.relationship_type
        stages = persona.relationship.stages.get(relationship_type, [])
        
        current_stage_idx = None
        for i, stage in enumerate(stages):
            if stage.stage == relationship.current_stage:
                current_stage_idx = i
                break
        
        if current_stage_idx is None or current_stage_idx >= len(stages) - 1:
            return None  # 현재 단계를 찾을 수 없거나 최종 단계
        
        # 다음 단계 확인
        next_stage = stages[current_stage_idx + 1]
        requirements = self.calculate_stage_requirements(persona, next_stage.stage)
        
        # 현재 지표가 요구사항을 만족하는지 확인
        metrics = relationship.metrics
        metrics_dict = {
            "intimacy": metrics.intimacy,
            "trust": metrics.trust,
            "affection": metrics.affection, 
            "respect": metrics.respect,
            "attraction": metrics.attraction
        }
        
        for req_key, req_value in requirements.items():
            if req_key.endswith("_min"):
                metric_name = req_key.replace("_min", "")
                if metric_name in metrics_dict:
                    if metrics_dict[metric_name] < req_value:
                        return None  # 요구사항 미충족
            elif req_key.endswith("_max"):
                metric_name = req_key.replace("_max", "")
                if metric_name in metrics_dict:
                    if metrics_dict[metric_name] > req_value:
                        return None  # 최대값 초과
        
        # 시간 조건 확인 (일부 단계는 최소 일수 필요)
        if relationship.days_at_stage < 7:  # 기본적으로 1주일은 있어야 함
            return None
        
        return next_stage.stage
    
    def apply_conversation_impact(self, 
                                user_id: str, 
                                persona_id: str,
                                session_id: str,
                                impact: ConversationImpact) -> RelationshipChange:
        """대화의 영향을 관계에 적용"""
        
        # 관계 조회 또는 초기화
        relationship = self.get_relationship(user_id, persona_id, session_id)
        if not relationship:
            relationship = self.initialize_relationship(user_id, persona_id, session_id)
        
        # 변화 전 상태 저장
        before_metrics = relationship.metrics.model_copy()
        before_stage = relationship.current_stage
        
        # 페르소나 정보
        persona = self.persona_service.get_persona(persona_id)
        if not persona:
            raise ValueError(f"페르소나 {persona_id}를 찾을 수 없습니다")
        
        # 민감도 적용
        sensitivity = persona.relationship.sensitivity
        
        # 지표 변화 적용
        new_metrics = RelationshipMetrics(
            intimacy=max(0.0, min(100.0, 
                relationship.metrics.intimacy + impact.intimacy_change * sensitivity.get("intimacy", 1.0) * impact.intensity)),
            trust=max(0.0, min(100.0, 
                relationship.metrics.trust + impact.trust_change * sensitivity.get("trust", 1.0) * impact.intensity)),
            affection=max(0.0, min(100.0, 
                relationship.metrics.affection + impact.affection_change * sensitivity.get("affection", 1.0) * impact.intensity)),
            respect=max(0.0, min(100.0, 
                relationship.metrics.respect + impact.respect_change * sensitivity.get("respect", 1.0) * impact.intensity)),
            attraction=max(0.0, min(100.0, 
                relationship.metrics.attraction + impact.attraction_change * sensitivity.get("attraction", 1.0) * impact.intensity))
        )
        
        # 관계 상태 업데이트
        relationship.metrics = new_metrics
        relationship.conversation_count += 1
        relationship.last_conversation = datetime.now()
        relationship.updated_at = datetime.now()
        
        # 단계 전환 확인
        next_stage = self.check_stage_transition(relationship, persona)
        stage_changed = False
        
        if next_stage and next_stage != relationship.current_stage:
            relationship.current_stage = next_stage
            relationship.days_at_stage = 0
            stage_changed = True
        else:
            relationship.days_at_stage += 1  # 대화가 있었으므로 하루 증가로 간주
        
        relationship.total_days += 1
        
        # 변화 기록 생성
        change = RelationshipChange(
            user_id=user_id,
            persona_id=persona_id,
            session_id=session_id,
            before_stage=before_stage,
            after_stage=relationship.current_stage,
            before_metrics=before_metrics,
            after_metrics=new_metrics,
            conversation_impact=impact,
            stage_changed=stage_changed
        )
        
        return change
    
    def get_relationship_summary(self, user_id: str, persona_id: str, session_id: str) -> Dict[str, Any]:
        """관계 요약 정보"""
        relationship = self.get_relationship(user_id, persona_id, session_id)
        if not relationship:
            return {"error": "관계를 찾을 수 없습니다"}
        
        persona = self.persona_service.get_persona(persona_id)
        if not persona:
            return {"error": "페르소나를 찾을 수 없습니다"}
        
        # 다음 단계 정보
        next_stage = self.check_stage_transition(relationship, persona)
        next_requirements = {}
        if next_stage:
            next_requirements = self.calculate_stage_requirements(persona, next_stage)
        
        return {
            "user_id": user_id,
            "persona_name": persona.profile.name,
            "relationship_type": relationship.relationship_type,
            "current_stage": relationship.current_stage,
            "days_at_stage": relationship.days_at_stage,
            "total_days": relationship.total_days,
            "conversation_count": relationship.conversation_count,
            "metrics": {
                "intimacy": round(relationship.metrics.intimacy, 1),
                "trust": round(relationship.metrics.trust, 1), 
                "affection": round(relationship.metrics.affection, 1),
                "respect": round(relationship.metrics.respect, 1),
                "attraction": round(relationship.metrics.attraction, 1)
            },
            "next_stage": next_stage,
            "next_requirements": next_requirements,
            "can_advance": next_stage is not None,
            "last_conversation": relationship.last_conversation.isoformat() if relationship.last_conversation else None
        }
    
    def check_event_triggers(self, user_id: str, persona_id: str, session_id: str) -> List[Dict[str, Any]]:
        """이벤트 트리거 확인"""
        relationship = self.get_relationship(user_id, persona_id, session_id)
        persona = self.persona_service.get_persona(persona_id)
        
        if not relationship or not persona:
            return []
        
        triggered_events = []
        
        # 관계 이벤트 확인
        for event in persona.events.relationship_events or []:
            if event.trigger_stage == relationship.current_stage:
                if event.event_id not in relationship.triggered_events:
                    # 조건 확인
                    conditions_met = True
                    if event.conditions:
                        for condition, value in event.conditions.items():
                            if condition == "trust_min" and relationship.metrics.trust < value:
                                conditions_met = False
                            elif condition == "intimacy_min" and relationship.metrics.intimacy < value:
                                conditions_met = False
                            elif condition == "respect_min" and relationship.metrics.respect < value:
                                conditions_met = False
                            elif condition == "days_since_stage" and relationship.days_at_stage < value:
                                conditions_met = False
                    
                    if conditions_met:
                        triggered_events.append({
                            "event_id": event.event_id,
                            "description": event.description,
                            "dialogue_hints": event.dialogue_hints or [],
                            "type": "relationship"
                        })
                        relationship.triggered_events.append(event.event_id)
        
        return triggered_events
    
    def get_all_relationships(self, user_id: str) -> List[Dict[str, Any]]:
        """사용자의 모든 관계 조회 (모든 세션 포함)"""
        relationships = []
        for key, relationship in self.active_relationships.items():
            if relationship.user_id == user_id:
                summary = self.get_relationship_summary(user_id, relationship.persona_id, relationship.session_id)
                summary["session_id"] = relationship.session_id  # 세션 ID도 포함
                relationships.append(summary)
        return relationships
    
    def get_user_sessions(self, user_id: str, persona_id: str) -> List[Dict[str, Any]]:
        """특정 페르소나와의 모든 세션 조회"""
        sessions = []
        for key, relationship in self.active_relationships.items():
            if relationship.user_id == user_id and relationship.persona_id == persona_id:
                summary = self.get_relationship_summary(user_id, persona_id, relationship.session_id)
                summary["session_id"] = relationship.session_id
                sessions.append(summary)
        return sessions


# 전역 관계 서비스 인스턴스
relationship_service = RelationshipService()