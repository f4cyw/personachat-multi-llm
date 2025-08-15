"""
프롬프트 템플릿 렌더링 서비스
Jinja2를 사용한 동적 프롬프트 생성
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
from jinja2 import Environment, FileSystemLoader, Template
import json


class PromptBuilder:
    """프롬프트 템플릿 빌더"""
    
    def __init__(self, templates_dir: Optional[Path] = None):
        """
        템플릿 디렉토리 초기화
        
        Args:
            templates_dir: 템플릿 파일들이 있는 디렉토리 경로
        """
        if templates_dir is None:
            # 프로젝트 루트에서 prompts/templates 찾기
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent.parent  # app/llm/prompt_builder.py -> project_root
            templates_dir = project_root / "prompts" / "templates"
        
        self.templates_dir = Path(templates_dir)
        
        if not self.templates_dir.exists():
            raise FileNotFoundError(f"Templates directory not found: {self.templates_dir}")
        
        # Jinja2 환경 설정
        self.env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
            autoescape=False
        )
        
        # 커스텀 필터 추가
        self.env.filters['tojson'] = self._to_json_filter
    
    def _to_json_filter(self, value: Any, indent: Optional[int] = None) -> str:
        """JSON 직렬화 필터"""
        return json.dumps(value, ensure_ascii=False, indent=indent)
    
    def build_analysis_prompt(self, context: Dict[str, Any]) -> Dict[str, str]:
        """
        1차 LLM 분석용 프롬프트 생성
        
        Args:
            context: 템플릿에 전달할 컨텍스트 데이터
            
        Returns:
            system과 user 메시지가 포함된 딕셔너리
        """
        try:
            # 시스템 메시지 템플릿 로드
            system_template = self.env.get_template('analysis/system.jinja2')
            system_message = system_template.render(**context)
            
            # 유저 메시지 템플릿 로드
            user_template = self.env.get_template('analysis/user.jinja2')
            user_message = user_template.render(**context)
            
            return {
                'system': system_message.strip(),
                'user': user_message.strip()
            }
            
        except Exception as e:
            raise ValueError(f"분석 프롬프트 생성 실패: {e}")
    
    def build_generation_prompt(self, 
                               context: Dict[str, Any],
                               system_template_type: str = 'base') -> Dict[str, str]:
        """
        2차 LLM 생성용 프롬프트 생성
        
        Args:
            context: 템플릿에 전달할 컨텍스트 데이터
            system_template_type: 시스템 템플릿 타입 ('base', 'romantic', 'friendship')
            
        Returns:
            system과 user 메시지가 포함된 딕셔너리
        """
        try:
            # 시스템 메시지 템플릿 로드
            system_template_path = f'generation/system/{system_template_type}.jinja2'
            system_template = self.env.get_template(system_template_path)
            system_message = system_template.render(**context)
            
            # 유저 메시지 템플릿 로드
            user_template = self.env.get_template('generation/user.jinja2')
            user_message = user_template.render(**context)
            
            return {
                'system': system_message.strip(),
                'user': user_message.strip()
            }
            
        except Exception as e:
            raise ValueError(f"생성 프롬프트 생성 실패: {e}")
    
    def render_template(self, template_path: str, context: Dict[str, Any]) -> str:
        """
        개별 템플릿 렌더링
        
        Args:
            template_path: 템플릿 파일 경로 (templates 디렉토리 기준)
            context: 템플릿 컨텍스트
            
        Returns:
            렌더링된 텍스트
        """
        try:
            template = self.env.get_template(template_path)
            return template.render(**context).strip()
        except Exception as e:
            raise ValueError(f"템플릿 렌더링 실패 ({template_path}): {e}")
    
    def get_available_templates(self) -> Dict[str, list]:
        """
        사용 가능한 템플릿 목록 반환
        
        Returns:
            템플릿 카테고리별 파일 목록
        """
        templates = {
            'analysis': [],
            'generation_system': [],
            'generation_user': [],
            'components': []
        }
        
        # analysis 템플릿들
        analysis_dir = self.templates_dir / 'analysis'
        if analysis_dir.exists():
            templates['analysis'] = [f.name for f in analysis_dir.glob('*.jinja2')]
        
        # generation system 템플릿들
        gen_system_dir = self.templates_dir / 'generation' / 'system'
        if gen_system_dir.exists():
            templates['generation_system'] = [f.name for f in gen_system_dir.glob('*.jinja2')]
        
        # generation user 템플릿
        gen_user_file = self.templates_dir / 'generation' / 'user.jinja2'
        if gen_user_file.exists():
            templates['generation_user'] = ['user.jinja2']
        
        # components 템플릿들
        components_dir = self.templates_dir / 'components'
        if components_dir.exists():
            templates['components'] = [f.name for f in components_dir.glob('*.jinja2')]
        
        return templates
    
    def validate_context(self, context: Dict[str, Any], required_keys: list) -> bool:
        """
        컨텍스트 유효성 검증
        
        Args:
            context: 검증할 컨텍스트
            required_keys: 필수 키 목록
            
        Returns:
            유효성 여부
        """
        missing_keys = [key for key in required_keys if key not in context]
        if missing_keys:
            raise ValueError(f"필수 컨텍스트 키 누락: {missing_keys}")
        return True


def create_analysis_context(
    user_message: str,
    persona_name: str,
    relationship_type: str, 
    current_stage: str,
    personality_summary: str,
    intimacy: float,
    trust: float,
    affection: float,
    respect: float,
    attraction: Optional[float] = None,
    conversation_count: int = 0,
    days_at_stage: int = 0,
    recent_conversations: Optional[list] = None,
    session_info: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    1차 분석용 컨텍스트 생성 헬퍼
    
    Args:
        user_message: 사용자 메시지
        persona_name: 페르소나 이름
        relationship_type: 관계 타입
        current_stage: 현재 관계 단계
        personality_summary: 성격 요약
        intimacy: 친밀도
        trust: 신뢰도
        affection: 호감도
        respect: 존중도
        attraction: 매력도 (선택적)
        conversation_count: 대화 횟수
        days_at_stage: 현 단계 일수
        recent_conversations: 최근 대화 목록
        session_info: 세션 정보
        
    Returns:
        컨텍스트 딕셔너리
    """
    context = {
        'user_message': user_message,
        'persona_name': persona_name,
        'relationship_type': relationship_type,
        'current_stage': current_stage,
        'personality_summary': personality_summary,
        'intimacy': intimacy,
        'trust': trust,
        'affection': affection,
        'respect': respect,
        'conversation_count': conversation_count,
        'days_at_stage': days_at_stage,
        'recent_conversations': recent_conversations or [],
        'session_info': session_info or {}
    }
    
    # 연인관계일 경우만 매력도 추가
    if relationship_type == "romantic" and attraction is not None:
        context['attraction'] = attraction
    
    return context


def create_generation_context(
    original_message: str,
    analysis_result: Dict[str, Any],
    persona: Dict[str, Any],
    current_stage: str,
    relationship_journey: Dict[str, Any],
    retrieved_memories: Optional[list] = None,
    similar_conversations: Optional[list] = None,
    current_situation: Optional[Dict[str, Any]] = None,
    conversation_flow: Optional[list] = None,
    triggered_events: Optional[list] = None,
    available_dialogue_hints: Optional[list] = None
) -> Dict[str, Any]:
    """
    2차 생성용 컨텍스트 생성 헬퍼
    
    Args:
        original_message: 원본 사용자 메시지
        analysis_result: 1차 분석 결과
        persona: 페르소나 전체 데이터
        current_stage: 현재 관계 단계
        relationship_journey: 관계 여정 정보
        retrieved_memories: 검색된 기억들
        similar_conversations: 유사한 과거 대화들
        current_situation: 현재 상황
        conversation_flow: 대화 흐름
        triggered_events: 트리거된 이벤트들
        available_dialogue_hints: 사용 가능한 대화 힌트들
        
    Returns:
        컨텍스트 딕셔너리
    """
    return {
        'original_message': original_message,
        'analysis_result': analysis_result,
        'persona': persona,
        'current_stage': current_stage,
        'relationship_journey': relationship_journey,
        'retrieved_memories': retrieved_memories or [],
        'similar_conversations': similar_conversations or [],
        'current_situation': current_situation or {},
        'conversation_flow': conversation_flow or [],
        'triggered_events': triggered_events or [],
        'available_dialogue_hints': available_dialogue_hints or []
    }


# 전역 인스턴스
prompt_builder = PromptBuilder()