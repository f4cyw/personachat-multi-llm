"""
사용자별 데이터 관리 유틸리티
파일, 데이터베이스, 세션 정보를 사용자별로 분리 관리
"""

import os
import json
from pathlib import Path
from typing import Dict, Optional, Any
from datetime import datetime

class UserDataManager:
    """사용자별 데이터 관리 클래스"""
    
    def __init__(self, base_data_path: str = "data/users"):
        """
        초기화
        
        Args:
            base_data_path: 사용자 데이터의 기본 경로
        """
        self.base_data_path = Path(base_data_path)
        self.base_data_path.mkdir(parents=True, exist_ok=True)
    
    def get_user_directory(self, user_id: str) -> Path:
        """사용자별 디렉터리 경로 반환"""
        user_dir = self.base_data_path / user_id
        user_dir.mkdir(parents=True, exist_ok=True)
        return user_dir
    
    def get_user_database_name(self, user_id: str) -> str:
        """사용자별 PostgreSQL 데이터베이스 이름 반환"""
        return f"personachat_{user_id}"
    
    # ===== 사용자 메타데이터 관리 =====
    
    def save_user_metadata(self, user_id: str, metadata: Dict[str, Any]):
        """사용자 메타데이터 저장"""
        user_dir = self.get_user_directory(user_id)
        metadata_file = user_dir / "user_metadata.json"
        
        # 기존 메타데이터 로드
        existing_metadata = self.load_user_metadata(user_id)
        
        # 업데이트 시간 추가
        metadata["last_updated"] = datetime.now().isoformat()
        metadata["user_id"] = user_id
        
        # 병합
        existing_metadata.update(metadata)
        
        # 저장
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(existing_metadata, f, indent=2, ensure_ascii=False)
        
        print(f"✅ 사용자 메타데이터 저장: {user_id}")
    
    def load_user_metadata(self, user_id: str) -> Dict[str, Any]:
        """사용자 메타데이터 로드"""
        user_dir = self.get_user_directory(user_id)
        metadata_file = user_dir / "user_metadata.json"
        
        if metadata_file.exists():
            with open(metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            # 기본 메타데이터
            return {
                "user_id": user_id,
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat(),
                "preferences": {},
                "settings": {}
            }
    
    # ===== 세션 정보 관리 =====
    
    def save_session_info(self, user_id: str, session_id: str, session_data: Dict[str, Any]):
        """세션 정보 저장"""
        user_dir = self.get_user_directory(user_id)
        sessions_dir = user_dir / "sessions"
        sessions_dir.mkdir(exist_ok=True)
        
        session_file = sessions_dir / f"{session_id}.json"
        
        # 세션 메타데이터 추가
        session_data["session_id"] = session_id
        session_data["user_id"] = user_id
        session_data["last_updated"] = datetime.now().isoformat()
        
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ 세션 정보 저장: {user_id}/{session_id}")
    
    def load_session_info(self, user_id: str, session_id: str) -> Optional[Dict[str, Any]]:
        """세션 정보 로드"""
        user_dir = self.get_user_directory(user_id)
        session_file = user_dir / "sessions" / f"{session_id}.json"
        
        if session_file.exists():
            with open(session_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    
    def list_user_sessions(self, user_id: str) -> list:
        """사용자의 모든 세션 목록 반환"""
        user_dir = self.get_user_directory(user_id)
        sessions_dir = user_dir / "sessions"
        
        if not sessions_dir.exists():
            return []
        
        sessions = []
        for session_file in sessions_dir.glob("*.json"):
            session_id = session_file.stem
            session_data = self.load_session_info(user_id, session_id)
            if session_data:
                sessions.append(session_data)
        
        # 최근 업데이트 순으로 정렬
        sessions.sort(key=lambda x: x.get("last_updated", ""), reverse=True)
        return sessions
    
    # ===== 이미지 및 미디어 파일 관리 =====
    
    def get_user_images_directory(self, user_id: str) -> Path:
        """사용자별 이미지 디렉터리"""
        images_dir = self.get_user_directory(user_id) / "images"
        images_dir.mkdir(exist_ok=True)
        return images_dir
    
    def save_generated_image(self, user_id: str, session_id: str, 
                           conversation_id: str, image_data: bytes, 
                           image_format: str = "png") -> str:
        """생성된 이미지 저장"""
        images_dir = self.get_user_images_directory(user_id)
        
        # 파일명 생성 (conversation_id 기반)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{session_id}_{conversation_id}_{timestamp}.{image_format}"
        image_path = images_dir / filename
        
        # 이미지 저장
        with open(image_path, 'wb') as f:
            f.write(image_data)
        
        print(f"✅ 이미지 저장: {user_id}/{filename}")
        return str(image_path)
    
    def get_image_path(self, user_id: str, filename: str) -> Optional[Path]:
        """이미지 파일 경로 반환"""
        images_dir = self.get_user_images_directory(user_id)
        image_path = images_dir / filename
        
        if image_path.exists():
            return image_path
        return None
    
    # ===== 로그 및 디버그 정보 관리 =====
    
    def get_user_logs_directory(self, user_id: str) -> Path:
        """사용자별 로그 디렉터리"""
        logs_dir = self.get_user_directory(user_id) / "logs"
        logs_dir.mkdir(exist_ok=True)
        return logs_dir
    
    def save_conversation_log(self, user_id: str, session_id: str, log_data: Dict[str, Any]):
        """대화 로그 저장"""
        logs_dir = self.get_user_logs_directory(user_id)
        
        # 날짜별 로그 파일
        today = datetime.now().strftime("%Y%m%d")
        log_file = logs_dir / f"conversations_{today}.jsonl"
        
        # 로그 엔트리 생성
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "session_id": session_id,
            **log_data
        }
        
        # JSONL 형식으로 추가
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    
    def load_conversation_logs(self, user_id: str, date: str = None) -> list:
        """대화 로그 로드"""
        logs_dir = self.get_user_logs_directory(user_id)
        
        if date is None:
            date = datetime.now().strftime("%Y%m%d")
        
        log_file = logs_dir / f"conversations_{date}.jsonl"
        
        if not log_file.exists():
            return []
        
        logs = []
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    logs.append(json.loads(line.strip()))
        
        return logs
    
    # ===== 백업 및 복원 =====
    
    def backup_user_data(self, user_id: str, backup_path: Optional[str] = None) -> str:
        """사용자 데이터 백업"""
        import shutil
        
        user_dir = self.get_user_directory(user_id)
        
        if backup_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"backup_{user_id}_{timestamp}"
        
        backup_dir = Path(backup_path)
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # 사용자 디렉터리 전체 복사
        shutil.copytree(user_dir, backup_dir / user_id, dirs_exist_ok=True)
        
        print(f"✅ 사용자 데이터 백업 완료: {user_id} -> {backup_path}")
        return str(backup_dir)
    
    def get_user_storage_info(self, user_id: str) -> Dict[str, Any]:
        """사용자 스토리지 정보 반환"""
        user_dir = self.get_user_directory(user_id)
        
        def get_directory_size(path: Path) -> int:
            """디렉터리 크기 계산"""
            total_size = 0
            for file_path in path.rglob('*'):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
            return total_size
        
        def count_files(path: Path, pattern: str = "*") -> int:
            """파일 개수 계산"""
            return len(list(path.rglob(pattern)))
        
        storage_info = {
            "user_id": user_id,
            "total_size_bytes": get_directory_size(user_dir),
            "directories": {},
            "file_counts": {}
        }
        
        # 하위 디렉터리별 정보
        for subdir in ["sessions", "images", "logs"]:
            subdir_path = user_dir / subdir
            if subdir_path.exists():
                storage_info["directories"][subdir] = {
                    "size_bytes": get_directory_size(subdir_path),
                    "file_count": count_files(subdir_path)
                }
        
        # 파일 타입별 개수
        storage_info["file_counts"] = {
            "json_files": count_files(user_dir, "*.json"),
            "jsonl_files": count_files(user_dir, "*.jsonl"),
            "image_files": count_files(user_dir, "*.png") + count_files(user_dir, "*.jpg"),
            "total_files": count_files(user_dir)
        }
        
        return storage_info
    
    def cleanup_old_data(self, user_id: str, days_to_keep: int = 30):
        """오래된 데이터 정리"""
        from datetime import timedelta
        
        user_dir = self.get_user_directory(user_id)
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        cleaned_files = 0
        
        # 오래된 로그 파일 삭제
        logs_dir = user_dir / "logs"
        if logs_dir.exists():
            for log_file in logs_dir.glob("*.jsonl"):
                file_date = datetime.fromtimestamp(log_file.stat().st_mtime)
                if file_date < cutoff_date:
                    log_file.unlink()
                    cleaned_files += 1
        
        # 오래된 이미지 파일 삭제
        images_dir = user_dir / "images"
        if images_dir.exists():
            for image_file in images_dir.glob("*"):
                file_date = datetime.fromtimestamp(image_file.stat().st_mtime)
                if file_date < cutoff_date:
                    image_file.unlink()
                    cleaned_files += 1
        
        print(f"✅ 데이터 정리 완료: {user_id}, {cleaned_files}개 파일 삭제")
        return cleaned_files


# 전역 사용자 데이터 매니저 인스턴스
user_data_manager = UserDataManager()

def get_user_data_manager() -> UserDataManager:
    """전역 사용자 데이터 매니저 반환"""
    return user_data_manager