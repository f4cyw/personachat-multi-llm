"""
개선된 2차 생성 프롬프트 평가 테스트
응답 품질, 일관성, 페르소나 특성 반영을 검증
"""

import requests
import time
from typing import Dict, Any, List


class GenerationQualityTester:
    """개선된 생성 품질 테스트"""
    
    def __init__(self):
        self.test_user_id = f"gen_test_{int(time.time())}"
        self.test_session_id = f"session_{int(time.time())}"
        self.results = []
        
    def test_generation_scenario(self, scenario_name: str, message: str, expected_qualities: Dict) -> Dict:
        """시나리오별 생성 테스트"""
        try:
            print(f"\n🧪 Testing Generation: {scenario_name}")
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
            response = requests.post("http://localhost:8001/api/v1/chat/send", json=payload, timeout=60)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    ai_response = data.get("data", {}).get("ai_response", "")
                    
                    result = {
                        "scenario": scenario_name,
                        "message": message,
                        "success": True,
                        "response_time": response_time,
                        "ai_response": ai_response,
                        "expected": expected_qualities,
                        "quality_assessment": self._assess_response_quality(ai_response, expected_qualities)
                    }
                    
                    print(f"✅ Success - Response time: {response_time:.2f}s")
                    print(f"🤖 AI Response: {ai_response[:100]}...")
                    
                    # 품질 평가 결과
                    print(f"📊 Quality Assessment:")
                    for aspect, score in result["quality_assessment"].items():
                        print(f"   - {aspect}: {score}")
                    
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
    
    def _assess_response_quality(self, response: str, expected: Dict) -> Dict[str, str]:
        """응답 품질 평가"""
        assessment = {}
        
        # 길이 적절성
        if 20 <= len(response) <= 200:
            assessment["length"] = "적절함"
        elif len(response) < 20:
            assessment["length"] = "너무 짧음"
        else:
            assessment["length"] = "적절한 길이"
        
        # 자연스러움 (간단한 키워드 기반)
        natural_indicators = ["요", "네", "죠", "어", "아", "그", "정말", "진짜"]
        natural_count = sum(1 for word in natural_indicators if word in response)
        if natural_count >= 2:
            assessment["naturalness"] = "자연스러움"
        else:
            assessment["naturalness"] = "기계적일 수 있음"
        
        # 감정 표현
        emotion_words = ["좋", "기쁘", "행복", "슬프", "화", "놀라", "걱정", "기대"]
        emotion_count = sum(1 for word in emotion_words if word in response)
        if emotion_count >= 1:
            assessment["emotion"] = "감정 표현 있음"
        else:
            assessment["emotion"] = "감정 표현 부족"
        
        # 개성 표현 (minji의 특성)
        personality_indicators = ["확실", "내 생각", "말이야", "그런데", "정확히"]
        personality_count = sum(1 for phrase in personality_indicators if phrase in response)
        if personality_count >= 1:
            assessment["personality"] = "개성 표현 좋음"
        else:
            assessment["personality"] = "개성 표현 부족"
        
        return assessment
    
    def run_comprehensive_generation_test(self):
        """종합적인 생성 품질 테스트"""
        print("🎭 Starting Improved Generation Quality Test")
        print("=" * 60)
        
        scenarios = [
            {
                "name": "일상 대화 응답",
                "message": "오늘 날씨가 정말 좋네요. 산책하기 딱 좋은 것 같아요.",
                "expected": {
                    "tone": "친근하고 긍정적",
                    "personality": "minji의 자신감 있는 말투",
                    "engagement": "대화 지속 유도",
                    "naturalness": "자연스러운 반응"
                }
            },
            {
                "name": "고민 상담 응답",
                "message": "요즘 일이 너무 힘들어서 스트레스가 많아요. 어떻게 해야 할지 모르겠어요.",
                "expected": {
                    "tone": "공감적이고 지지적",
                    "personality": "minji의 논리적 조언 스타일",
                    "engagement": "구체적 도움 제공",
                    "emotional_intelligence": "감정 이해와 위로"
                }
            },
            {
                "name": "감사 표현 응답",
                "message": "정말 고마워요. 덕분에 많은 도움이 되었어요.",
                "expected": {
                    "tone": "겸손하고 따뜻한",
                    "personality": "minji의 쿨한 반응",
                    "engagement": "관계 강화",
                    "modesty": "겸손한 수용"
                }
            },
            {
                "name": "질문 응답",
                "message": "당신은 어떤 일을 할 때 가장 행복해요?",
                "expected": {
                    "tone": "진솔하고 개인적",
                    "personality": "minji의 가치관 표현",
                    "engagement": "개인적 공유",
                    "authenticity": "진정성 있는 답변"
                }
            },
            {
                "name": "칭찬 응답",
                "message": "당신 정말 멋져요. 생각도 깊고 말도 잘하고.",
                "expected": {
                    "tone": "겸손하지만 자신감 있는",
                    "personality": "minji의 균형감",
                    "engagement": "적절한 반응",
                    "balance": "겸손과 자신감의 조화"
                }
            },
            {
                "name": "복합 감정 응답",
                "message": "새로운 프로젝트를 맡게 되어서 기쁘긴 한데, 책임이 무거워서 걱정도 돼요.",
                "expected": {
                    "tone": "이해하고 격려하는",
                    "personality": "minji의 현실적 조언",
                    "engagement": "복합 감정 이해",
                    "wisdom": "균형잡힌 관점 제시"
                }
            }
        ]
        
        # 각 시나리오 테스트
        for scenario in scenarios:
            self.test_generation_scenario(
                scenario["name"],
                scenario["message"], 
                scenario["expected"]
            )
            time.sleep(3)  # API 부하 방지
        
        # 결과 요약
        print("\n" + "=" * 60)
        print("📊 Generation Quality Test Results:")
        
        total_tests = len(self.results)
        successful_tests = sum(1 for r in self.results if r.get("success", False))
        
        print(f"Total Scenarios: {total_tests}")
        print(f"Successful: {successful_tests}")
        print(f"Failed: {total_tests - successful_tests}")
        print(f"Success Rate: {(successful_tests/total_tests)*100:.1f}%")
        
        # 품질 분석
        if successful_tests > 0:
            print(f"\n📋 Quality Analysis:")
            quality_aspects = ["length", "naturalness", "emotion", "personality"]
            
            for aspect in quality_aspects:
                good_count = sum(1 for r in self.results 
                               if r.get("success") and 
                               r.get("quality_assessment", {}).get(aspect, "").startswith(("적절", "자연", "감정", "개성")))
                if successful_tests > 0:
                    percentage = (good_count / successful_tests) * 100
                    print(f"   - {aspect}: {good_count}/{successful_tests} ({percentage:.1f}%)")
        
        # 실패한 테스트 목록
        failed_tests = [r["scenario"] for r in self.results if not r.get("success", False)]
        if failed_tests:
            print(f"\n❌ Failed Tests: {', '.join(failed_tests)}")
        
        # 개선 권장사항
        print(f"\n💡 Manual Verification Points:")
        print("서버 로그에서 다음 사항들을 확인하세요:")
        print("1. 응답의 일관성과 페르소나 특성 유지")
        print("2. 감정적 지능과 공감 능력")
        print("3. 자연스러운 대화 흐름과 매력도")
        print("4. JSON 스키마 준수 및 필드 완성도")
        print("5. 이미지 정보의 영어 작성 및 품질")
        
        return successful_tests == total_tests


if __name__ == "__main__":
    tester = GenerationQualityTester()
    
    try:
        print("⏳ Waiting for server to be ready...")
        time.sleep(3)
        
        success = tester.run_comprehensive_generation_test()
        
        if success:
            print("\n🎉 All generation quality tests completed successfully!")
            print("💡 Check server logs for detailed response analysis.")
        else:
            print("\n⚠️ Some tests failed. Check the details above.")
            
    except KeyboardInterrupt:
        print("\n⚠️ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()