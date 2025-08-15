#!/usr/bin/env python3
"""
페르소나 로더 테스트 스크립트
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.persona_service import persona_service


def test_persona_loader():
    """페르소나 로더 테스트"""
    
    print("=" * 60)
    print("📋 페르소나 로더 테스트")
    print("=" * 60)
    
    # 1. 사용 가능한 페르소나 확인
    print("\n1️⃣ 사용 가능한 페르소나:")
    available_personas = persona_service.get_available_personas()
    for persona_id in available_personas:
        print(f"   - {persona_id}")
    
    if not available_personas:
        print("   ❌ 사용 가능한 페르소나가 없습니다.")
        return
    
    # 2. 각 페르소나 로드 테스트
    for persona_id in available_personas:
        print(f"\n2️⃣ 페르소나 로드 테스트: {persona_id}")
        print("-" * 40)
        
        # 로드 시도
        persona = persona_service.load_persona(persona_id)
        if persona:
            print(f"   ✅ 로드 성공: {persona.profile.name}")
            print(f"   📄 기본 정보:")
            print(f"      - 나이: {persona.profile.age}")
            print(f"      - 직업: {persona.profile.occupation}")
            print(f"      - MBTI: {persona.personality.mbti}")
            print(f"      - 관계 타입: {persona.profile.relationship_type}")
            
            # 관계 단계 확인
            relationship_type = persona.profile.relationship_type
            if relationship_type in persona.relationship.stages:
                stages = persona.relationship.stages[relationship_type]
                print(f"      - 관계 단계 수: {len(stages)}")
                print(f"      - 첫 번째 단계: {stages[0].stage}")
                print(f"      - 마지막 단계: {stages[-1].stage}")
            
            # 이벤트 확인
            events_count = len(persona.events.relationship_events or [])
            print(f"      - 관계 이벤트 수: {events_count}")
            
            # 핵심 기억 확인
            memories_count = len(persona.core_memories.past_events)
            print(f"      - 핵심 기억 수: {memories_count}")
            
            # 외형 정보 확인
            print(f"      - 외형 스타일: {persona.appearance.style.get('fashion', 'N/A')}")
            print(f"      - 복장 세트 수: {len(persona.appearance.outfits)}")
            
        else:
            print(f"   ❌ 로드 실패: {persona_id}")
    
    # 3. 페르소나 검증 테스트
    print(f"\n3️⃣ 페르소나 검증 테스트:")
    print("-" * 40)
    
    for persona_id in available_personas:
        validation = persona_service.validate_persona(persona_id)
        status = "✅ 유효" if validation["valid"] else "❌ 무효"
        print(f"   {persona_id}: {status}")
        
        if validation["errors"]:
            for error in validation["errors"]:
                print(f"      🚨 오류: {error}")
        
        if validation["warnings"]:
            for warning in validation["warnings"]:
                print(f"      ⚠️  경고: {warning}")
        
        # 정보 출력
        info = validation["info"]
        if info:
            print(f"      📊 정보: {info}")
    
    # 4. 요약 정보 테스트
    print(f"\n4️⃣ 페르소나 요약 정보:")
    print("-" * 40)
    
    for persona_id in available_personas:
        summary = persona_service.get_persona_summary(persona_id)
        if summary:
            print(f"   📋 {summary['name']} ({persona_id}):")
            print(f"      - 나이: {summary['age']}")
            print(f"      - 직업: {summary['occupation']}")
            print(f"      - 성격: {summary['personality_type']}")
            print(f"      - 관계 단계 수: {summary['relationship_stages']}")
            print(f"      - 이벤트 수: {summary['events_count']}")
            print(f"      - 기억 수: {summary['memories_count']}")
    
    # 5. 관계 단계 정보 테스트
    print(f"\n5️⃣ 관계 단계 정보:")
    print("-" * 40)
    
    for persona_id in available_personas:
        persona = persona_service.get_persona(persona_id)
        if persona:
            relationship_type = persona.profile.relationship_type
            stages = persona_service.get_relationship_stages(persona_id, relationship_type)
            
            print(f"   📈 {persona.profile.name} ({relationship_type}):")
            for i, stage in enumerate(stages[:3], 1):  # 처음 3개만 표시
                print(f"      {i}. {stage['stage']} - {stage['name']}")
            
            if len(stages) > 3:
                print(f"      ... 총 {len(stages)}개 단계")
    
    print(f"\n🎉 테스트 완료!")
    print("=" * 60)


if __name__ == "__main__":
    test_persona_loader()