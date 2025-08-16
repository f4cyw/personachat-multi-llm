"""
개선된 1차 분석 프롬프트 평가 테스트
다양한 시나리오로 분석 품질을 검증
"""

import asyncio
import json
import requests
import time
from datetime import datetime
from typing import Dict, Any, List

# API 베이스 URL
API_BASE = "http://localhost:8001/api/v1"


class AnalysisQualityTester:
    """개선된 분석 품질 테스트"""
    
    def __init__(self):
        self.test_user_id = f"analysis_test_{int(time.time())}"
        self.test_session_id = f"session_{int(time.time())}"
        self.results = []
        
    def test_scenario(self, scenario_name: str, message: str, expected_insights: Dict) -> Dict:
        """시나리오별 분석 테스트"""
        try:
            print(f"\n🧪 Testing: {scenario_name}")
            print(f"📝 Message: {message}")
            
            payload = {
                "user_id": self.test_user_id,
                "session_id": f"{self.test_session_id}_{scenario_name.lower().replace(' ', '_')}",
                "user_message": message,
                "persona_id": "minji",
                "llm_provider": "gemini",
                "image_generation_enabled": False
            }
            
            start_time = time.time()
            response = requests.post(f"{API_BASE}/chat/send", json=payload, timeout=30)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    # 응답에서 분석 결과 추출 (로그에서 확인 필요)
                    result = {
                        "scenario": scenario_name,
                        "message": message,
                        "success": True,
                        "response_time": response_time,
                        "ai_response": data.get("data", {}).get("ai_response", ""),
                        "expected": expected_insights
                    }
                    
                    print(f"✅ Success - Response time: {response_time:.2f}s")
                    print(f"🤖 AI Response: {result['ai_response'][:100]}...")
                    
                    # 예상 결과와 비교 (수동 검증용)
                    print(f"📊 Expected insights:")
                    for key, value in expected_insights.items():
                        print(f"   - {key}: {value}")
                    
                else:
                    result = {
                        "scenario": scenario_name,
                        "success": False,
                        "error": data.get("error", "Unknown error")
                    }
                    print(f"❌ API Error: {result['error']}")
            else:
                result = {
                    "scenario": scenario_name,
                    "success": False,
                    "error": f"HTTP {response.status_code}"
                }
                print(f"❌ HTTP Error: {response.status_code}")
            
            self.results.append(result)
            return result
            
        except Exception as e:
            result = {
                "scenario": scenario_name,
                "success": False,
                "error": str(e)
            }
            print(f"❌ Exception: {e}")
            self.results.append(result)
            return result
    
    def run_comprehensive_analysis_test(self):
        """종합적인 분석 품질 테스트"""
        print("🔬 Starting Improved Analysis Quality Test")
        print("=" * 60)
        
        # 테스트 시나리오들
        scenarios = [
            {
                "name": "일상 대화",
                "message": "오늘 날씨가 정말 좋네요. 산책하기 딱 좋은 것 같아요.",
                "expected": {
                    "primary_emotion": "happy",
                    "emotion_intensity": "0.3-0.5",
                    "intent": "sharing",
                    "topic": "personal_life",
                    "intimacy_impact": "0.1-0.5",
                    "overall": "일상적 긍정적 공유"
                }
            },
            {
                "name": "개인적 고민 공유",
                "message": "요즘 일이 너무 힘들어서 스트레스가 많아요. 어떻게 해야 할지 모르겠어요.",
                "expected": {
                    "primary_emotion": "worried/sad",
                    "emotion_intensity": "0.6-0.8",
                    "intent": "emotional_support",
                    "topic": "work_career",
                    "intimacy_impact": "1.0-2.0",
                    "trust_impact": "0.5-1.5",
                    "overall": "취약함 노출, 도움 요청"
                }
            },
            {
                "name": "감사 표현",
                "message": "정말 고마워요. 덕분에 많은 도움이 되었어요. 당신이 있어서 참 다행이에요.",
                "expected": {
                    "primary_emotion": "grateful/happy",
                    "emotion_intensity": "0.7-0.9",
                    "intent": "compliment",
                    "topic": "relationships",
                    "affection_impact": "1.0-2.5",
                    "trust_impact": "0.5-1.5",
                    "overall": "강한 감사와 애정 표현"
                }
            },
            {
                "name": "경미한 불만",
                "message": "아까 말한 것과 좀 다르네요. 조금 실망스러워요.",
                "expected": {
                    "primary_emotion": "disappointed",
                    "emotion_intensity": "0.4-0.6",
                    "intent": "complaint",
                    "topic": "relationships",
                    "trust_impact": "-0.5 to -1.0",
                    "respect_impact": "-0.3 to -0.8",
                    "overall": "신뢰도 소폭 하락"
                }
            },
            {
                "name": "복합 감정 (기쁨+걱정)",
                "message": "새로운 프로젝트를 맡게 되어서 기쁘긴 한데, 책임이 무거워서 걱정도 돼요.",
                "expected": {
                    "primary_emotion": "excited",
                    "secondary_emotion": "nervous",
                    "emotion_intensity": "0.6-0.8",
                    "intent": "sharing",
                    "topic": "work_career",
                    "intimacy_impact": "0.5-1.0",
                    "overall": "복합 감정, 개인적 고민 공유"
                }
            },
            {
                "name": "질문과 관심",
                "message": "당신은 어떤 일을 할 때 가장 행복해요? 궁금해요.",
                "expected": {
                    "primary_emotion": "curious",
                    "emotion_intensity": "0.5-0.7",
                    "intent": "question",
                    "topic": "personal_life",
                    "intimacy_impact": "0.5-1.0",
                    "affection_impact": "0.3-0.8",
                    "overall": "상대방에 대한 관심과 호기심"
                }
            }
        ]
        
        # 각 시나리오 테스트
        for scenario in scenarios:
            self.test_scenario(
                scenario["name"],
                scenario["message"], 
                scenario["expected"]
            )
            time.sleep(2)  # API 부하 방지
        
        # 결과 요약
        print("\n" + "=" * 60)
        print("📊 Analysis Quality Test Results:")
        
        total_tests = len(self.results)
        successful_tests = sum(1 for r in self.results if r.get("success", False))
        
        print(f"Total Scenarios: {total_tests}")
        print(f"Successful: {successful_tests}")
        print(f"Failed: {total_tests - successful_tests}")
        print(f"Success Rate: {(successful_tests/total_tests)*100:.1f}%")
        
        # 실패한 테스트 목록
        failed_tests = [r["scenario"] for r in self.results if not r.get("success", False)]
        if failed_tests:
            print(f"\n❌ Failed Tests: {', '.join(failed_tests)}")
        
        # 수동 검증 가이드
        print(f"\n📋 Manual Verification Guide:")
        print("서버 로그에서 다음 사항들을 확인하세요:")
        print("1. 감정 분석의 정확도 (primary_emotion, emotion_intensity)")
        print("2. 관계 영향 점수의 적절성 (impact 점수들)")
        print("3. 의도 및 주제 분류의 정확성")
        print("4. 복합 감정 인식 능력")
        print("5. 점수 범위의 현실성 (일상 대화는 대부분 -1~+1)")
        
        return successful_tests == total_tests


if __name__ == "__main__":
    tester = AnalysisQualityTester()
    
    try:
        print("⏳ Waiting for server to be ready...")
        time.sleep(3)
        
        success = tester.run_comprehensive_analysis_test()
        
        if success:
            print("\n🎉 All analysis quality tests completed successfully!")
            print("💡 Check server logs for detailed analysis results.")
        else:
            print("\n⚠️ Some tests failed. Check the details above.")
            
    except KeyboardInterrupt:
        print("\n⚠️ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()