"""
페르소나 로더 및 관리 서비스
"""

import os
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, ValidationError
from datetime import datetime


class PersonaProfile(BaseModel):
    """페르소나 프로필 모델"""
    id: str
    name: str
    age: int
    gender: str
    birthday: str
    occupation: str
    location: str
    nationality: str
    language: List[str]
    
    background: Dict[str, Any]
    initial_relationship: str
    relationship_type: str


class PersonalityTrait(BaseModel):
    """성격 특성 모델"""
    trait: str
    strength: float


class NeutralTrait(BaseModel):
    """중성 특성 모델"""
    name: str
    value: float

class PersonalityTraits(BaseModel):
    """성격 특성들"""
    positive: List[PersonalityTrait]
    negative: List[PersonalityTrait]
    neutral: List[NeutralTrait]


class SpeechStyle(BaseModel):
    """말하기 스타일"""
    formality: float
    vocabulary: str
    catchphrases: List[str]
    speech_patterns: Dict[str, str]


class PersonaPersonality(BaseModel):
    """페르소나 성격 모델"""
    mbti: str
    traits: PersonalityTraits
    speaking_style: SpeechStyle
    interests: Dict[str, List[str]]
    values: List[str]


class PhysicalAppearance(BaseModel):
    """단순화된 신체 외형"""
    ethnicity: Optional[str] = None
    age_appearance: Optional[str] = None
    height: Optional[str] = None
    body_type: Optional[str] = None
    face_shape: Optional[str] = None
    skin_tone: Optional[str] = None
    eyes: Optional[str] = None
    eyebrows: Optional[str] = None
    hair: Optional[str] = None
    smile: Optional[str] = None
    overall_vibe: Optional[str] = None


class PersonaAppearance(BaseModel):
    """단순화된 페르소나 외형 모델"""
    core_description: Optional[str] = None
    physical: Optional[PhysicalAppearance] = None
    image_style: Optional[Dict[str, Any]] = None


class RelationshipStage(BaseModel):
    """관계 단계"""
    stage: str
    name: str
    requirements: Dict[str, List[int]]


class PersonaRelationship(BaseModel):
    """페르소나 관계 설정"""
    stages: Dict[str, List[RelationshipStage]]
    sensitivity: Dict[str, float]
    special_behaviors: Dict[str, List[str]]


class PersonaEvent(BaseModel):
    """페르소나 이벤트"""
    trigger_stage: Optional[str] = None
    event_id: str
    description: Optional[str] = None
    conditions: Optional[Dict[str, Any]] = None
    dialogue_hints: Optional[List[str]] = None
    trigger_keywords: Optional[List[str]] = None
    reaction: Optional[str] = None
    date: Optional[str] = None
    trigger: Optional[str] = None
    special_reactions: Optional[List[str]] = None


class PersonaEvents(BaseModel):
    """페르소나 이벤트 모음"""
    relationship_events: Optional[List[PersonaEvent]] = []
    time_events: Optional[List[PersonaEvent]] = []
    situational_events: Optional[List[PersonaEvent]] = []
    seasonal_events: Optional[List[PersonaEvent]] = []
    conflict_events: Optional[List[PersonaEvent]] = []


class CoreMemory(BaseModel):
    """핵심 기억"""
    memory: str
    emotional_weight: float
    topics: List[str]
    impact: Optional[str] = None


class PersonaCoreMemories(BaseModel):
    """페르소나 핵심 기억들"""
    past_events: List[CoreMemory]
    dreams: List[str]
    principles: List[str]
    precious_memories: Optional[List[CoreMemory]] = []
    emotional_triggers: Optional[Dict[str, Dict[str, str]]] = {}


class CompletePersona(BaseModel):
    """완성된 페르소나 모델"""
    profile: PersonaProfile
    personality: PersonaPersonality
    appearance: PersonaAppearance
    relationship: PersonaRelationship
    events: PersonaEvents
    core_memories: PersonaCoreMemories
    
    # 메타데이터
    loaded_at: datetime = Field(default_factory=datetime.now)
    file_path: str
    version: str = "1.0"


class PersonaService:
    """페르소나 관리 서비스"""
    
    def __init__(self, personas_dir: str = "personas"):
        self.personas_dir = Path(personas_dir)
        self.loaded_personas: Dict[str, CompletePersona] = {}
        self.persona_cache: Dict[str, datetime] = {}
        
    def get_available_personas(self) -> List[str]:
        """사용 가능한 페르소나 목록 반환"""
        personas = []
        if not self.personas_dir.exists():
            return personas
            
        for item in self.personas_dir.iterdir():
            if item.is_dir() and item.name != "_base":
                # profile.yaml이 있는지 확인
                profile_file = item / "profile.yaml"
                if profile_file.exists():
                    personas.append(item.name)
        
        return personas
    
    def _find_persona_directory_by_id(self, persona_id: str) -> Optional[Path]:
        """페르소나 ID로 디렉토리 찾기 (profile.yaml의 ID 기준)"""
        if not self.personas_dir.exists():
            return None
            
        for item in self.personas_dir.iterdir():
            if item.is_dir() and item.name != "_base":
                profile_file = item / "profile.yaml"
                if profile_file.exists():
                    try:
                        profile_data = self.load_yaml_file(profile_file)
                        if profile_data and profile_data.get('persona', {}).get('id') == persona_id:
                            return item
                    except Exception as e:
                        print(f"⚠️ profile.yaml 읽기 실패 {item.name}: {e}")
                        continue
        return None
    
    def load_yaml_file(self, file_path: Path) -> Optional[Dict]:
        """YAML 파일 로드"""
        try:
            if not file_path.exists():
                return None
                
            with open(file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"❌ YAML 파일 로드 실패 {file_path}: {e}")
            return None
    
    def load_persona(self, persona_id: str, force_reload: bool = False) -> Optional[CompletePersona]:
        """페르소나 로드"""
        
        # 캐시 확인
        if not force_reload and persona_id in self.loaded_personas:
            print(f"✅ 캐시에서 페르소나 로드: {persona_id}")
            return self.loaded_personas[persona_id]
        
        # 먼저 persona_id와 정확히 매칭되는 디렉토리를 찾아보기
        persona_dir = self.personas_dir / persona_id
        if not persona_dir.exists():
            # 디렉토리명으로 직접 찾을 수 없으면, 모든 디렉토리를 탐색해서 profile.yaml의 ID와 매칭
            persona_dir = self._find_persona_directory_by_id(persona_id)
            if not persona_dir:
                print(f"❌ 페르소나 디렉토리 없음: {persona_id}")
                return None
        
        print(f"🔄 페르소나 로드 중: {persona_id}")
        
        try:
            # 필수 파일들 로드
            profile_data = self.load_yaml_file(persona_dir / "profile.yaml")
            personality_data = self.load_yaml_file(persona_dir / "personality.yaml")
            appearance_data = self.load_yaml_file(persona_dir / "appearance.yaml")
            relationship_data = self.load_yaml_file(persona_dir / "relationship.yaml")
            
            # 선택 파일들 로드
            events_data = self.load_yaml_file(persona_dir / "events.yaml") or {"relationship_events": []}
            core_memories_data = self.load_yaml_file(persona_dir / "memories" / "core_memories.yaml") or {
                "past_events": [], "dreams": [], "principles": []
            }
            
            # 필수 파일 확인
            if not all([profile_data, personality_data, appearance_data, relationship_data]):
                print(f"❌ 필수 파일 누락: {persona_id}")
                return None
            
            # Pydantic 모델로 변환
            persona = CompletePersona(
                profile=PersonaProfile(**profile_data['persona']),
                personality=PersonaPersonality(**personality_data['personality']),
                appearance=PersonaAppearance(**appearance_data['appearance']),
                relationship=PersonaRelationship(**relationship_data['relationship']),
                events=PersonaEvents(**events_data.get('events', {})),
                core_memories=PersonaCoreMemories(**core_memories_data['core_memories']),
                file_path=str(persona_dir)
            )
            
            # 캐시에 저장
            self.loaded_personas[persona_id] = persona
            self.persona_cache[persona_id] = datetime.now()
            
            print(f"✅ 페르소나 로드 완료: {persona_id}")
            return persona
            
        except ValidationError as e:
            print(f"❌ 페르소나 검증 실패 {persona_id}: {e}")
            return None
        except Exception as e:
            print(f"❌ 페르소나 로드 오류 {persona_id}: {e}")
            return None
    
    def get_persona(self, persona_id: str) -> Optional[CompletePersona]:
        """페르소나 조회 (캐시 우선)"""
        return self.load_persona(persona_id)
    
    def validate_persona(self, persona_id: str) -> Dict[str, Any]:
        """페르소나 검증"""
        persona = self.load_persona(persona_id)
        if not persona:
            return {"valid": False, "errors": ["페르소나 로드 실패"]}
        
        validation_results = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "info": {}
        }
        
        try:
            # 기본 정보 검증
            profile = persona.profile
            validation_results["info"]["name"] = profile.name
            validation_results["info"]["type"] = profile.relationship_type
            validation_results["info"]["age"] = profile.age
            
            # 관계 단계 검증
            relationship_type = profile.relationship_type
            if relationship_type not in persona.relationship.stages:
                validation_results["errors"].append(f"관계 타입 '{relationship_type}'에 대한 단계 정의 없음")
            
            # 외형 정보 검증 (이미지 생성용)
            appearance = persona.appearance
            if not appearance.physical.face:
                validation_results["warnings"].append("얼굴 형태 정보 부족 - 이미지 생성 품질에 영향")
            
            # 이벤트 검증
            events_count = len(persona.events.relationship_events or [])
            validation_results["info"]["events_count"] = events_count
            if events_count == 0:
                validation_results["warnings"].append("관계 이벤트가 없음 - 상호작용이 단조로울 수 있음")
            
            # 핵심 기억 검증
            memories_count = len(persona.core_memories.past_events)
            validation_results["info"]["core_memories_count"] = memories_count
            if memories_count == 0:
                validation_results["warnings"].append("핵심 기억이 없음 - 깊이 있는 대화 제한")
            
            validation_results["valid"] = len(validation_results["errors"]) == 0
            
        except Exception as e:
            validation_results["valid"] = False
            validation_results["errors"].append(f"검증 중 오류: {str(e)}")
        
        return validation_results
    
    def get_persona_summary(self, persona_id: str) -> Optional[Dict[str, Any]]:
        """페르소나 요약 정보"""
        persona = self.get_persona(persona_id)
        if not persona:
            return None
        
        return {
            "id": persona_id,
            "name": persona.profile.name,
            "age": persona.profile.age,
            "occupation": persona.profile.occupation,
            "personality_type": persona.personality.mbti,
            "relationship_type": persona.profile.relationship_type,
            "relationship_stages": len(persona.relationship.stages.get(persona.profile.relationship_type, [])),
            "events_count": len(persona.events.relationship_events or []),
            "memories_count": len(persona.core_memories.past_events),
            "loaded_at": persona.loaded_at,
            "appearance_style": persona.appearance.style.get("fashion", "unknown")
        }
    
    def reload_all_personas(self) -> Dict[str, bool]:
        """모든 페르소나 다시 로드"""
        results = {}
        available_personas = self.get_available_personas()
        
        for persona_id in available_personas:
            persona = self.load_persona(persona_id, force_reload=True)
            results[persona_id] = persona is not None
        
        return results
    
    def get_relationship_stages(self, persona_id: str, relationship_type: str) -> Optional[List[Dict]]:
        """특정 관계 타입의 단계들 반환"""
        persona = self.get_persona(persona_id)
        if not persona:
            return None
        
        stages = persona.relationship.stages.get(relationship_type, [])
        return [
            {
                "stage": stage.stage,
                "name": stage.name,
                "requirements": stage.requirements
            }
            for stage in stages
        ]
    
    def get_persona_events_by_type(self, persona_id: str, event_type: str) -> List[Dict]:
        """페르소나의 특정 타입 이벤트들 반환"""
        persona = self.get_persona(persona_id)
        if not persona:
            return []
        
        events_map = {
            "relationship": persona.events.relationship_events or [],
            "situational": persona.events.situational_events or [],
            "time": persona.events.time_events or [],
            "seasonal": persona.events.seasonal_events or [],
            "conflict": persona.events.conflict_events or []
        }
        
        events = events_map.get(event_type, [])
        return [
            {
                "event_id": event.event_id,
                "description": event.description,
                "conditions": event.conditions,
                "dialogue_hints": event.dialogue_hints
            }
            for event in events
        ]


# 전역 페르소나 서비스 인스턴스
persona_service = PersonaService()