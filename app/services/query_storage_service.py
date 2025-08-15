"""
쿼리 저장 서비스
1차, 2차 LLM 쿼리를 파일로 저장하는 기능
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path

from app.config import config


class QueryStorageService:
    """LLM 쿼리 저장 서비스"""
    
    def __init__(self):
        self.enabled = config.save_queries
        self.storage_path = Path(config.query_storage_path)
        
        # 쿼리 저장 디렉토리 생성
        if self.enabled:
            self.storage_path.mkdir(exist_ok=True)
            
            # 하위 디렉토리 생성
            (self.storage_path / "analysis").mkdir(exist_ok=True)
            (self.storage_path / "generation").mkdir(exist_ok=True)
            (self.storage_path / "daily").mkdir(exist_ok=True)
    
    def save_analysis_query(self, 
                          user_id: str,
                          session_id: str,
                          conversation_id: str,
                          persona_id: str,
                          messages: List[Dict[str, str]],
                          response: Dict[str, Any],
                          provider: str,
                          tokens_used: int,
                          cost: float) -> Optional[str]:
        """1차 분석 쿼리 저장"""
        
        if not self.enabled:
            return None
            
        try:
            timestamp = datetime.now()
            
            query_data = {
                "type": "analysis",
                "timestamp": timestamp.isoformat(),
                "metadata": {
                    "user_id": user_id,
                    "session_id": session_id,
                    "conversation_id": conversation_id,
                    "persona_id": persona_id,
                    "provider": provider
                },
                "request": {
                    "messages": messages,
                },
                "response": response,
                "metrics": {
                    "tokens_used": tokens_used,
                    "cost_usd": cost,
                    "processing_time": timestamp.isoformat()
                }
            }
            
            # 파일명 생성: analysis_YYYYMMDD_HHMMSS_conversationId.json
            filename = f"analysis_{timestamp.strftime('%Y%m%d_%H%M%S')}_{conversation_id[:8]}.json"
            file_path = self.storage_path / "analysis" / filename
            
            # JSON 파일로 저장
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(query_data, f, ensure_ascii=False, indent=2)
            
            # 일일 요약에도 추가
            self._add_to_daily_summary(timestamp, "analysis", query_data)
            
            print(f"✅ 1차 분석 쿼리 저장: {file_path}")
            return str(file_path)
            
        except Exception as e:
            print(f"❌ 1차 분석 쿼리 저장 실패: {e}")
            return None
    
    def save_generation_query(self,
                            user_id: str,
                            session_id: str, 
                            conversation_id: str,
                            persona_id: str,
                            messages: List[Dict[str, str]],
                            response: Dict[str, Any],
                            provider: str,
                            tokens_used: int,
                            cost: float) -> Optional[str]:
        """2차 생성 쿼리 저장"""
        
        if not self.enabled:
            return None
            
        try:
            timestamp = datetime.now()
            
            query_data = {
                "type": "generation",
                "timestamp": timestamp.isoformat(),
                "metadata": {
                    "user_id": user_id,
                    "session_id": session_id,
                    "conversation_id": conversation_id,
                    "persona_id": persona_id,
                    "provider": provider
                },
                "request": {
                    "messages": messages,
                },
                "response": response,
                "metrics": {
                    "tokens_used": tokens_used,
                    "cost_usd": cost,
                    "processing_time": timestamp.isoformat()
                }
            }
            
            # 파일명 생성: generation_YYYYMMDD_HHMMSS_conversationId.json
            filename = f"generation_{timestamp.strftime('%Y%m%d_%H%M%S')}_{conversation_id[:8]}.json"
            file_path = self.storage_path / "generation" / filename
            
            # JSON 파일로 저장
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(query_data, f, ensure_ascii=False, indent=2)
            
            # 일일 요약에도 추가
            self._add_to_daily_summary(timestamp, "generation", query_data)
            
            print(f"✅ 2차 생성 쿼리 저장: {file_path}")
            return str(file_path)
            
        except Exception as e:
            print(f"❌ 2차 생성 쿼리 저장 실패: {e}")
            return None
    
    def _add_to_daily_summary(self, timestamp: datetime, query_type: str, query_data: Dict[str, Any]):
        """일일 요약에 쿼리 추가"""
        
        try:
            date_str = timestamp.strftime('%Y%m%d')
            daily_file = self.storage_path / "daily" / f"summary_{date_str}.json"
            
            # 기존 데이터 로드
            if daily_file.exists():
                with open(daily_file, 'r', encoding='utf-8') as f:
                    daily_data = json.load(f)
            else:
                daily_data = {
                    "date": date_str,
                    "queries": [],
                    "statistics": {
                        "total_queries": 0,
                        "analysis_queries": 0,
                        "generation_queries": 0,
                        "total_cost": 0.0,
                        "total_tokens": 0,
                        "providers_used": []
                    }
                }
            
            # 쿼리 요약 정보 추가
            query_summary = {
                "type": query_type,
                "timestamp": timestamp.isoformat(),
                "conversation_id": query_data["metadata"]["conversation_id"],
                "persona_id": query_data["metadata"]["persona_id"],
                "provider": query_data["metadata"]["provider"],
                "tokens_used": query_data["metrics"]["tokens_used"],
                "cost_usd": query_data["metrics"]["cost_usd"]
            }
            
            daily_data["queries"].append(query_summary)
            
            # 통계 업데이트
            stats = daily_data["statistics"]
            stats["total_queries"] += 1
            if query_type == "analysis":
                stats["analysis_queries"] += 1
            else:
                stats["generation_queries"] += 1
            
            stats["total_cost"] += query_data["metrics"]["cost_usd"]
            stats["total_tokens"] += query_data["metrics"]["tokens_used"]
            
            provider = query_data["metadata"]["provider"]
            if provider not in stats["providers_used"]:
                stats["providers_used"].append(provider)
            
            # 파일 저장
            with open(daily_file, 'w', encoding='utf-8') as f:
                json.dump(daily_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            print(f"❌ 일일 요약 업데이트 실패: {e}")
    
    def get_daily_statistics(self, date: Optional[str] = None) -> Dict[str, Any]:
        """일일 통계 조회"""
        
        if not self.enabled:
            return {"error": "쿼리 저장이 비활성화되어 있습니다"}
            
        if not date:
            date = datetime.now().strftime('%Y%m%d')
        
        daily_file = self.storage_path / "daily" / f"summary_{date}.json"
        
        if not daily_file.exists():
            return {
                "date": date,
                "message": "해당 날짜의 데이터가 없습니다",
                "statistics": {
                    "total_queries": 0,
                    "analysis_queries": 0,
                    "generation_queries": 0,
                    "total_cost": 0.0,
                    "total_tokens": 0,
                    "providers_used": []
                }
            }
        
        try:
            with open(daily_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            return {"error": f"파일 읽기 실패: {e}"}
    
    def get_conversation_queries(self, conversation_id: str) -> List[Dict[str, Any]]:
        """특정 대화의 모든 쿼리 조회"""
        
        if not self.enabled:
            return []
        
        queries = []
        
        # analysis 폴더에서 검색
        analysis_dir = self.storage_path / "analysis"
        if analysis_dir.exists():
            for file_path in analysis_dir.glob(f"*{conversation_id[:8]}*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        query_data = json.load(f)
                        queries.append(query_data)
                except Exception as e:
                    print(f"❌ 쿼리 파일 읽기 실패: {file_path}, {e}")
        
        # generation 폴더에서 검색
        generation_dir = self.storage_path / "generation"
        if generation_dir.exists():
            for file_path in generation_dir.glob(f"*{conversation_id[:8]}*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        query_data = json.load(f)
                        queries.append(query_data)
                except Exception as e:
                    print(f"❌ 쿼리 파일 읽기 실패: {file_path}, {e}")
        
        # 시간순 정렬
        queries.sort(key=lambda x: x["timestamp"])
        
        return queries
    
    def cleanup_old_queries(self, days_to_keep: int = 30):
        """오래된 쿼리 파일 정리"""
        
        if not self.enabled:
            return
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            cutoff_str = cutoff_date.strftime('%Y%m%d')
            
            deleted_count = 0
            
            # analysis 폴더 정리
            analysis_dir = self.storage_path / "analysis"
            if analysis_dir.exists():
                for file_path in analysis_dir.glob("analysis_*.json"):
                    # 파일명에서 날짜 추출
                    name_parts = file_path.stem.split('_')
                    if len(name_parts) >= 2:
                        file_date = name_parts[1]
                        if file_date < cutoff_str:
                            file_path.unlink()
                            deleted_count += 1
            
            # generation 폴더 정리
            generation_dir = self.storage_path / "generation"
            if generation_dir.exists():
                for file_path in generation_dir.glob("generation_*.json"):
                    # 파일명에서 날짜 추출
                    name_parts = file_path.stem.split('_')
                    if len(name_parts) >= 2:
                        file_date = name_parts[1]
                        if file_date < cutoff_str:
                            file_path.unlink()
                            deleted_count += 1
            
            # daily 폴더 정리
            daily_dir = self.storage_path / "daily"
            if daily_dir.exists():
                for file_path in daily_dir.glob("summary_*.json"):
                    # 파일명에서 날짜 추출
                    name_parts = file_path.stem.split('_')
                    if len(name_parts) >= 2:
                        file_date = name_parts[1]
                        if file_date < cutoff_str:
                            file_path.unlink()
                            deleted_count += 1
            
            if deleted_count > 0:
                print(f"🗑️ {deleted_count}개의 오래된 쿼리 파일 정리 완료")
                
        except Exception as e:
            print(f"❌ 쿼리 파일 정리 실패: {e}")


# 전역 쿼리 저장 서비스 인스턴스
query_storage_service = QueryStorageService()