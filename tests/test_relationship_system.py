"""
관계 시스템 테스트
"""

import pytest
from datetime import datetime, timedelta

from app.services.relationship_service import (
    RelationshipService, 
    RelationshipMetrics, 
    ConversationImpact,
    RelationshipState
)
from app.services.persona_service import PersonaService


class TestRelationshipSystem:
    """관계 시스템 테스트 클래스"""
    
    def setup_method(self):
        """테스트 전 설정"""
        self.persona_service = PersonaService()
        self.relationship_service = RelationshipService(self.persona_service)
        self.test_user_id = "test_user_001"
    
    def test_initialize_romantic_relationship(self):
        """연인관계 초기화 테스트"""
        persona_id = "yuna"
        
        # 관계 초기화
        relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id
        )
        
        # 기본 검증
        assert relationship.user_id == self.test_user_id
        assert relationship.persona_id == persona_id
        assert relationship.relationship_type == "romantic"
        assert relationship.current_stage == "stranger"
        assert relationship.conversation_count == 0
        
        # 초기 지표 검증
        metrics = relationship.metrics
        assert metrics.intimacy == 5.0
        assert metrics.trust == 10.0
        assert metrics.affection == 15.0
        assert metrics.respect == 20.0
        assert metrics.attraction == 10.0
        
        print(f"✅ 연인관계 초기화 성공: {relationship.current_stage}")
        print(f"   초기 지표 - 친밀도: {metrics.intimacy}, 신뢰도: {metrics.trust}")
    
    def test_initialize_friendship_relationship(self):
        """친구관계 초기화 테스트"""
        persona_id = "minji"
        
        # 관계 초기화
        relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id
        )
        
        # 기본 검증
        assert relationship.relationship_type == "friendship"
        assert relationship.current_stage == "stranger"
        
        # 초기 지표 검증
        metrics = relationship.metrics
        assert metrics.intimacy == 10.0
        assert metrics.trust == 15.0
        assert metrics.affection == 10.0
        assert metrics.respect == 25.0
        assert metrics.attraction == 0.0  # 친구관계는 매력도 사용 안함
        
        print(f"✅ 친구관계 초기화 성공: {relationship.current_stage}")
        print(f"   초기 지표 - 친밀도: {metrics.intimacy}, 존중도: {metrics.respect}")
    
    def test_conversation_impact_positive(self):
        """긍정적 대화 영향 테스트"""
        persona_id = "yuna"
        
        # 관계 초기화
        relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id
        )
        
        # 긍정적 대화 영향
        positive_impact = ConversationImpact(
            intimacy_change=3.0,
            trust_change=2.5,
            affection_change=4.0,
            respect_change=2.0,
            attraction_change=3.5,
            reason="친근하고 따뜻한 대화",
            intensity=1.2
        )
        
        # 영향 적용
        change = self.relationship_service.apply_conversation_impact(
            self.test_user_id, persona_id, positive_impact
        )
        
        # 변화 검증
        assert change.stage_changed == False  # 아직 단계 변경되지 않음
        assert change.after_metrics.intimacy > change.before_metrics.intimacy
        assert change.after_metrics.trust > change.before_metrics.trust
        
        # 관계 상태 확인
        updated_relationship = self.relationship_service.get_relationship(
            self.test_user_id, persona_id
        )
        assert updated_relationship.conversation_count == 1
        
        print(f"✅ 긍정적 대화 영향 적용 성공")
        print(f"   친밀도: {change.before_metrics.intimacy:.1f} → {change.after_metrics.intimacy:.1f}")
        print(f"   신뢰도: {change.before_metrics.trust:.1f} → {change.after_metrics.trust:.1f}")
    
    def test_conversation_impact_negative(self):
        """부정적 대화 영향 테스트"""
        persona_id = "minji"
        
        # 관계 초기화
        self.relationship_service.initialize_relationship(self.test_user_id, persona_id)
        
        # 부정적 대화 영향
        negative_impact = ConversationImpact(
            intimacy_change=-2.0,
            trust_change=-3.0,
            affection_change=-1.5,
            respect_change=-2.5,
            attraction_change=0.0,
            reason="오해가 생긴 대화",
            intensity=1.0
        )
        
        # 영향 적용
        change = self.relationship_service.apply_conversation_impact(
            self.test_user_id, persona_id, negative_impact
        )
        
        # 변화 검증
        assert change.after_metrics.intimacy < change.before_metrics.intimacy
        assert change.after_metrics.trust < change.before_metrics.trust
        
        print(f"✅ 부정적 대화 영향 적용 성공")
        print(f"   친밀도: {change.before_metrics.intimacy:.1f} → {change.after_metrics.intimacy:.1f}")
        print(f"   신뢰도: {change.before_metrics.trust:.1f} → {change.after_metrics.trust:.1f}")
    
    def test_stage_transition_romantic(self):
        """연인관계 단계 전환 테스트"""
        persona_id = "yuna"
        
        # 관계 초기화
        relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id
        )
        
        print(f"초기 단계: {relationship.current_stage}")
        
        # stranger → acquaintance로 전환하기 위한 대화들
        impacts = [
            ConversationImpact(intimacy_change=5.0, trust_change=4.0, affection_change=3.0, 
                             respect_change=3.0, attraction_change=2.0, reason="첫 만남", intensity=1.0),
            ConversationImpact(intimacy_change=4.0, trust_change=3.0, affection_change=4.0,
                             respect_change=2.0, attraction_change=3.0, reason="카페에서 대화", intensity=1.0),
            ConversationImpact(intimacy_change=3.0, trust_change=3.0, affection_change=3.0,
                             respect_change=2.0, attraction_change=2.0, reason="관심사 공유", intensity=1.0),
        ]
        
        stage_changed = False
        for i, impact in enumerate(impacts):
            change = self.relationship_service.apply_conversation_impact(
                self.test_user_id, persona_id, impact
            )
            
            print(f"대화 {i+1} 후:")
            print(f"  단계: {change.before_stage} → {change.after_stage}")
            print(f"  지표: 친밀도 {change.after_metrics.intimacy:.1f}, 신뢰도 {change.after_metrics.trust:.1f}")
            
            if change.stage_changed:
                stage_changed = True
                break
        
        # 단계 전환되었는지 확인
        if stage_changed:
            print(f"✅ 단계 전환 성공: stranger → acquaintance")
        else:
            print(f"⚠️ 아직 단계 전환되지 않음 (더 많은 대화 필요)")
    
    def test_stage_requirements_check(self):
        """단계 요구사항 확인 테스트"""
        persona_id = "yuna"
        persona = self.persona_service.get_persona(persona_id)
        
        # acquaintance 단계 요구사항 확인
        requirements = self.relationship_service.calculate_stage_requirements(
            persona, "acquaintance"
        )
        
        print(f"acquaintance 단계 요구사항:")
        for req, value in requirements.items():
            print(f"  {req}: {value}")
        
        assert "intimacy_min" in requirements
        assert "trust_min" in requirements
        
        print("✅ 단계 요구사항 계산 성공")
    
    def test_event_triggers(self):
        """이벤트 트리거 테스트"""
        persona_id = "minji"
        
        # 관계를 friend 단계까지 발전시키기
        relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id
        )
        
        # 강제로 friend 단계로 설정하고 조건 맞춤
        relationship.current_stage = "casual_friend"
        relationship.metrics.trust = 40.0
        relationship.metrics.respect = 50.0
        
        # 이벤트 트리거 확인
        triggered_events = self.relationship_service.check_event_triggers(
            self.test_user_id, persona_id
        )
        
        print(f"트리거된 이벤트: {len(triggered_events)}개")
        for event in triggered_events:
            print(f"  - {event['event_id']}: {event['description']}")
            if event.get('dialogue_hints'):
                print(f"    대화 힌트: {event['dialogue_hints'][0]}")
        
        if triggered_events:
            print("✅ 이벤트 트리거 성공")
        else:
            print("⚠️ 트리거된 이벤트 없음")
    
    def test_relationship_summary(self):
        """관계 요약 정보 테스트"""
        persona_id = "yuna"
        
        # 관계 초기화 및 약간의 발전
        self.relationship_service.initialize_relationship(self.test_user_id, persona_id)
        
        impact = ConversationImpact(
            intimacy_change=5.0, trust_change=4.0, affection_change=3.0,
            respect_change=3.0, attraction_change=2.0, reason="테스트", intensity=1.0
        )
        self.relationship_service.apply_conversation_impact(
            self.test_user_id, persona_id, impact
        )
        
        # 요약 정보 조회
        summary = self.relationship_service.get_relationship_summary(
            self.test_user_id, persona_id
        )
        
        print(f"✅ 관계 요약:")
        print(f"  페르소나: {summary['persona_name']}")
        print(f"  관계 타입: {summary['relationship_type']}")
        print(f"  현재 단계: {summary['current_stage']}")
        print(f"  대화 횟수: {summary['conversation_count']}")
        print(f"  지표: {summary['metrics']}")
        print(f"  다음 단계: {summary.get('next_stage', '없음')}")
        
        assert summary["conversation_count"] > 0
        assert "metrics" in summary
    
    def test_multiple_relationships(self):
        """여러 관계 동시 관리 테스트"""
        # 유나(연인), 민지(친구)와 동시에 관계 시작
        yuna_relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, "yuna"
        )
        minji_relationship = self.relationship_service.initialize_relationship(
            self.test_user_id, "minji"
        )
        
        # 각각 다른 대화 적용
        yuna_impact = ConversationImpact(
            intimacy_change=3.0, attraction_change=4.0, reason="로맨틱한 대화"
        )
        minji_impact = ConversationImpact(
            trust_change=4.0, respect_change=3.0, reason="진솔한 대화"
        )
        
        self.relationship_service.apply_conversation_impact(
            self.test_user_id, "yuna", yuna_impact
        )
        self.relationship_service.apply_conversation_impact(
            self.test_user_id, "minji", minji_impact
        )
        
        # 모든 관계 조회
        all_relationships = self.relationship_service.get_all_relationships(
            self.test_user_id
        )
        
        print(f"✅ 다중 관계 관리 성공: {len(all_relationships)}개 관계")
        for rel in all_relationships:
            print(f"  - {rel['persona_name']} ({rel['relationship_type']}): {rel['current_stage']}")
        
        assert len(all_relationships) == 2


if __name__ == "__main__":
    # 개별 테스트 실행
    test = TestRelationshipSystem()
    test.setup_method()
    
    print("🚀 관계 시스템 테스트 시작\n")
    
    # 각 테스트 실행
    test.test_initialize_romantic_relationship()
    print()
    
    test.test_initialize_friendship_relationship() 
    print()
    
    test.test_conversation_impact_positive()
    print()
    
    test.test_conversation_impact_negative()
    print()
    
    test.test_stage_transition_romantic()
    print()
    
    test.test_stage_requirements_check()
    print()
    
    test.test_event_triggers()
    print()
    
    test.test_relationship_summary()
    print()
    
    test.test_multiple_relationships()
    print()
    
    print("🎉 모든 테스트 완료!")