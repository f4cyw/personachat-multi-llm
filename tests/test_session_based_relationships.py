"""
세션별 관계 관리 테스트
"""

import pytest
import uuid
from datetime import datetime

from app.services.relationship_service import (
    RelationshipService, 
    RelationshipMetrics, 
    ConversationImpact
)
from app.services.persona_service import PersonaService


class TestSessionBasedRelationships:
    """세션별 관계 관리 테스트 클래스"""
    
    def setup_method(self):
        """테스트 전 설정"""
        self.persona_service = PersonaService()
        self.relationship_service = RelationshipService(self.persona_service)
        # 테스트마다 고유한 사용자 ID 사용
        import time
        self.test_user_id = f"test_user_{int(time.time() * 1000)}"
        self.session_1 = "session_001"
        self.session_2 = "session_002"
    
    def test_multiple_sessions_same_persona(self):
        """같은 페르소나와 여러 세션 동시 관리"""
        persona_id = "yuna"
        
        # 첫 번째 세션에서 관계 시작
        relationship_1 = self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_1
        )
        
        # 두 번째 세션에서 관계 시작  
        relationship_2 = self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_2
        )
        
        # 둘 다 독립적으로 초기화되어야 함
        assert relationship_1.session_id == self.session_1
        assert relationship_2.session_id == self.session_2
        assert relationship_1.current_stage == "stranger"
        assert relationship_2.current_stage == "stranger"
        
        print(f"✅ 동일 페르소나 다중 세션 초기화 성공")
        print(f"   세션1: {relationship_1.session_id} - {relationship_1.current_stage}")
        print(f"   세션2: {relationship_2.session_id} - {relationship_2.current_stage}")
    
    def test_independent_relationship_development(self):
        """세션별로 독립적인 관계 발전"""
        persona_id = "yuna"
        
        # 두 세션 초기화
        self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_1
        )
        self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_2
        )
        
        # 첫 번째 세션에서는 긍정적 대화
        positive_impact = ConversationImpact(
            intimacy_change=8.0,
            trust_change=7.0,
            affection_change=6.0,
            respect_change=5.0,
            attraction_change=7.0,
            reason="매우 좋은 첫 만남",
            intensity=1.5
        )
        
        change_1 = self.relationship_service.apply_conversation_impact(
            self.test_user_id, persona_id, self.session_1, positive_impact
        )
        
        # 두 번째 세션에서는 부정적 대화
        negative_impact = ConversationImpact(
            intimacy_change=-2.0,
            trust_change=-3.0,
            affection_change=-1.0,
            respect_change=-2.0,
            attraction_change=-1.5,
            reason="어색한 첫 만남",
            intensity=1.0
        )
        
        change_2 = self.relationship_service.apply_conversation_impact(
            self.test_user_id, persona_id, self.session_2, negative_impact
        )
        
        # 각 세션의 결과가 다른지 확인
        print(f"✅ 독립적 관계 발전 확인:")
        print(f"   세션1 친밀도: {change_1.before_metrics.intimacy:.1f} → {change_1.after_metrics.intimacy:.1f}")
        print(f"   세션2 친밀도: {change_2.before_metrics.intimacy:.1f} → {change_2.after_metrics.intimacy:.1f}")
        
        assert change_1.after_metrics.intimacy > change_1.before_metrics.intimacy
        assert change_2.after_metrics.intimacy < change_2.before_metrics.intimacy
        
        # 서로 영향을 주지 않았는지 확인
        rel_1 = self.relationship_service.get_relationship(
            self.test_user_id, persona_id, self.session_1
        )
        rel_2 = self.relationship_service.get_relationship(
            self.test_user_id, persona_id, self.session_2
        )
        
        assert rel_1.metrics.intimacy != rel_2.metrics.intimacy
        assert rel_1.conversation_count == 1
        assert rel_2.conversation_count == 1
    
    def test_different_relationship_paths(self):
        """다른 관계 발전 경로 테스트"""
        persona_id = "minji"  # 친구관계
        
        # 세션1: 적극적 친구 되기 경로
        self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_1
        )
        
        # 세션2: 신중한 친구 되기 경로
        self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_2
        )
        
        # 세션1: 빠른 친밀감 형성
        for i in range(3):
            impact = ConversationImpact(
                intimacy_change=5.0,
                trust_change=4.0,
                respect_change=3.0,
                affection_change=4.0,
                reason=f"활발한 대화 {i+1}",
                intensity=1.2
            )
            self.relationship_service.apply_conversation_impact(
                self.test_user_id, persona_id, self.session_1, impact
            )
        
        # 세션2: 신중한 관계 형성
        for i in range(3):
            impact = ConversationImpact(
                intimacy_change=2.0,
                trust_change=3.0,
                respect_change=4.0,
                affection_change=2.0,
                reason=f"신중한 대화 {i+1}",
                intensity=0.8
            )
            self.relationship_service.apply_conversation_impact(
                self.test_user_id, persona_id, self.session_2, impact
            )
        
        # 결과 비교
        summary_1 = self.relationship_service.get_relationship_summary(
            self.test_user_id, persona_id, self.session_1
        )
        summary_2 = self.relationship_service.get_relationship_summary(
            self.test_user_id, persona_id, self.session_2
        )
        
        print(f"✅ 다른 관계 발전 경로:")
        print(f"   적극적 경로 (세션1): 친밀도 {summary_1['metrics']['intimacy']:.1f}, 대화 {summary_1['conversation_count']}회")
        print(f"   신중한 경로 (세션2): 친밀도 {summary_2['metrics']['intimacy']:.1f}, 대화 {summary_2['conversation_count']}회")
        
        # 적극적 경로가 더 높은 친밀도를 가져야 함
        assert summary_1['metrics']['intimacy'] > summary_2['metrics']['intimacy']
        # 두 경로 모두 초기값보다는 증가했는지 확인
        assert summary_1['metrics']['intimacy'] > 10.0  # 친구관계 초기 친밀도
        assert summary_2['metrics']['intimacy'] > 10.0
    
    def test_session_management_methods(self):
        """세션 관리 메소드 테스트"""
        persona_id = "yuna"
        
        # 여러 세션 생성
        sessions = ["session_A", "session_B", "session_C"]
        for session in sessions:
            self.relationship_service.initialize_relationship(
                self.test_user_id, persona_id, session
            )
            
            # 각 세션에서 약간의 대화
            impact = ConversationImpact(
                intimacy_change=3.0, trust_change=2.0, reason=f"{session} 대화"
            )
            self.relationship_service.apply_conversation_impact(
                self.test_user_id, persona_id, session, impact
            )
        
        # 특정 페르소나와의 모든 세션 조회
        user_sessions = self.relationship_service.get_user_sessions(
            self.test_user_id, persona_id
        )
        
        print(f"✅ 세션 관리 메소드 테스트:")
        print(f"   {persona_id}와의 총 세션 수: {len(user_sessions)}")
        
        for session_info in user_sessions:
            print(f"   - 세션 {session_info['session_id']}: {session_info['current_stage']}")
            print(f"     대화 {session_info['conversation_count']}회, 친밀도 {session_info['metrics']['intimacy']:.1f}")
        
        assert len(user_sessions) == 3
        
        # 모든 관계 조회 (세션 ID 포함)
        all_relationships = self.relationship_service.get_all_relationships(self.test_user_id)
        print(f"   사용자의 전체 관계 수: {len(all_relationships)}")
        
        # 세션 ID가 포함되어 있는지 확인
        for rel in all_relationships:
            assert "session_id" in rel
            print(f"   - {rel['persona_name']} (세션: {rel['session_id']})")
    
    def test_session_isolation(self):
        """세션 격리 테스트 - 한 세션의 변화가 다른 세션에 영향 없음"""
        persona_id = "yuna"
        
        # 두 세션 초기화
        self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_1
        )
        self.relationship_service.initialize_relationship(
            self.test_user_id, persona_id, self.session_2
        )
        
        # 세션1에서만 대화 진행
        for i in range(5):
            impact = ConversationImpact(
                intimacy_change=4.0,
                trust_change=3.0,
                affection_change=3.5,
                reason=f"세션1 대화 {i+1}"
            )
            self.relationship_service.apply_conversation_impact(
                self.test_user_id, persona_id, self.session_1, impact
            )
        
        # 결과 확인
        rel_1 = self.relationship_service.get_relationship(
            self.test_user_id, persona_id, self.session_1
        )
        rel_2 = self.relationship_service.get_relationship(
            self.test_user_id, persona_id, self.session_2
        )
        
        print(f"✅ 세션 격리 테스트:")
        print(f"   세션1: 대화 {rel_1.conversation_count}회, 친밀도 {rel_1.metrics.intimacy:.1f}")
        print(f"   세션2: 대화 {rel_2.conversation_count}회, 친밀도 {rel_2.metrics.intimacy:.1f}")
        
        # 세션1은 발전했지만 세션2는 초기값 유지
        assert rel_1.conversation_count == 5
        assert rel_2.conversation_count == 0
        assert rel_1.metrics.intimacy > 5.0  # 초기값보다 증가
        assert rel_2.metrics.intimacy == 5.0  # 초기값 유지
    
    def test_unique_session_ids(self):
        """고유한 세션 ID 생성 테스트"""
        persona_id = "minji"
        
        # UUID를 사용한 고유 세션 ID들
        unique_sessions = [str(uuid.uuid4()) for _ in range(5)]
        
        relationships = []
        for session_id in unique_sessions:
            rel = self.relationship_service.initialize_relationship(
                self.test_user_id, persona_id, session_id
            )
            relationships.append(rel)
        
        # 모든 세션 ID가 고유한지 확인
        session_ids = [rel.session_id for rel in relationships]
        assert len(set(session_ids)) == len(session_ids), "중복된 세션 ID 발견"
        
        print(f"✅ 고유 세션 ID 생성 테스트:")
        print(f"   생성된 고유 세션: {len(unique_sessions)}개")
        for i, session_id in enumerate(unique_sessions):
            print(f"   세션 {i+1}: {session_id[:8]}...")


if __name__ == "__main__":
    # 개별 테스트 실행
    test = TestSessionBasedRelationships()
    test.setup_method()
    
    print("🚀 세션별 관계 관리 테스트 시작\n")
    
    # 각 테스트 실행
    test.test_multiple_sessions_same_persona()
    print()
    
    test.test_independent_relationship_development()
    print()
    
    test.test_different_relationship_paths()
    print()
    
    test.test_session_management_methods()
    print()
    
    test.test_session_isolation()
    print()
    
    test.test_unique_session_ids()
    print()
    
    print("🎉 세션별 관계 테스트 완료!")