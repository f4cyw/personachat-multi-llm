# 구현 TODO 리스트

## 📋 Phase 1: 기초 인프라 구축

### 1.1 데이터베이스 설정
- [ ] PostgreSQL + pgvector 설치 및 설정
- [ ] SQLAlchemy 모델 정의
  - [ ] Users 테이블
  - [ ] Personas 테이블
  - [ ] Sessions 테이블
  - [ ] Conversations 테이블 (벡터 필드 포함)
  - [ ] Relationships 테이블
  - [ ] RelationshipHistory 테이블
  - [ ] Memories 테이블 (벡터 필드 포함)
  - [ ] Events 테이블
  - [ ] ImagePrompts 테이블
- [ ] 데이터베이스 마이그레이션 설정 (Alembic)

### 1.2 페르소나 시스템
- [ ] 페르소나 디렉토리 구조 생성
- [ ] YAML 파일 로더 구현
- [ ] 페르소나 스키마 검증 (Pydantic)
- [ ] 페르소나 관리 서비스
  - [ ] 페르소나 로드
  - [ ] 페르소나 검증
  - [ ] 기본값 처리

### 1.3 템플릿 시스템
- [ ] 템플릿 디렉토리 구조 생성
- [ ] 템플릿 로더 구현
- [ ] 템플릿 렌더링 엔진
- [ ] 동적 프롬프트 생성기

## 📋 Phase 2: 핵심 스키마 구현

### 2.1 1차 분석 스키마
- [ ] `AnalysisRequest` 모델 구현
- [ ] `AnalysisResult` 모델 구현
  - [ ] `UserIntent` 서브모델
  - [ ] `EmotionAnalysis` 서브모델
  - [ ] `AttitudeAnalysis` 서브모델
  - [ ] `MemoryRequirements` 서브모델
  - [ ] `ResponseGuidelines` 서브모델
  - [ ] `RelationshipImpact` 서브모델
  - [ ] `SpecialSituation` 서브모델

### 2.2 2차 응답 스키마
- [ ] `ResponseGenerationRequest` 모델 구현
- [ ] `PersonaResponse` 모델 구현
  - [ ] `DialogueResponse` 서브모델
  - [ ] `EmotionalState` 서브모델
  - [ ] `RelationshipChanges` 서브모델
  - [ ] `AppearanceState` 서브모델
  - [ ] `MemoryFormation` 서브모델
  - [ ] `EventTriggers` 서브모델
  - [ ] `ResponseMetadata` 서브모델

## 📋 Phase 3: LLM 프로바이더 리팩토링

### 3.1 기본 프로바이더 인터페이스
- [ ] `BaseProvider` 추상 클래스 구현
- [ ] 동적 프롬프트 지원
- [ ] 구조화된 출력 강제

### 3.2 프로바이더별 구현 수정
- [ ] OpenAI 클라이언트 리팩토링
  - [ ] 동적 프롬프트 수신
  - [ ] 1차/2차 스키마 지원
- [ ] Gemini 클라이언트 리팩토링
- [ ] Anthropic 클라이언트 리팩토링

## 📋 Phase 4: 2단계 워크플로우 구현

### 4.1 분석 서비스 (Phase 1)
- [ ] `AnalysisService` 클래스 구현
- [ ] 컨텍스트 수집기
- [ ] 프롬프트 생성
- [ ] LLM 호출
- [ ] 결과 파싱 및 검증

### 4.2 메모리 서비스
- [ ] `MemoryService` 클래스 구현
- [ ] OpenAI 임베딩 통합
- [ ] 벡터 검색 구현
- [ ] 메모리 저장/조회
- [ ] 관련성 스코어링

### 4.3 응답 서비스 (Phase 2)
- [ ] `ResponseService` 클래스 구현
- [ ] 1차 결과 + 메모리 통합
- [ ] 프롬프트 생성
- [ ] LLM 호출
- [ ] 결과 파싱 및 검증

### 4.4 워크플로우 오케스트레이터
- [ ] `WorkflowOrchestrator` 클래스 구현
- [ ] 2단계 실행 관리
- [ ] 에러 처리
- [ ] 토큰 추적

## 📋 Phase 5: 관계 시스템

### 5.1 관계 관리 서비스
- [ ] `RelationshipService` 클래스 구현
- [ ] 관계 수치 계산 로직
- [ ] 관계 단계 전환 로직
- [ ] 히스토리 추적

### 5.2 관계 변화 처리
- [ ] 변화량 계산 알고리즘
- [ ] 페르소나별 규칙 적용
- [ ] 특별 이벤트 트리거

## 📋 Phase 6: 이벤트 시스템

### 6.1 이벤트 관리자
- [ ] `EventManager` 클래스 구현
- [ ] 이벤트 정의 로드
- [ ] 트리거 조건 확인
- [ ] 이벤트 실행

### 6.2 동적 이벤트
- [ ] 대화 기반 이벤트 생성
- [ ] 중요도 계산
- [ ] 이벤트 저장

## 📋 Phase 7: 이미지 프롬프트 시스템

### 7.1 프롬프트 생성기
- [ ] `ImagePromptGenerator` 클래스 구현
- [ ] 기본 외형 + 동적 외형 조합
- [ ] 감정 상태 반영
- [ ] 최적화 로직

### 7.2 이미지 생성 통합 (선택사항)
- [ ] DALL-E / Stable Diffusion 통합
- [ ] 이미지 저장 관리

## 📋 Phase 8: API 엔드포인트

### 8.1 채팅 API
- [ ] `/api/v1/chat/send` - 메시지 전송
- [ ] `/api/v1/chat/history` - 대화 기록 조회
- [ ] `/api/v1/chat/session` - 세션 관리

### 8.2 페르소나 API
- [ ] `/api/v1/personas/list` - 페르소나 목록
- [ ] `/api/v1/personas/{id}` - 페르소나 상세
- [ ] `/api/v1/personas/create` - 페르소나 생성

### 8.3 관계 API
- [ ] `/api/v1/relationships/status` - 관계 상태
- [ ] `/api/v1/relationships/history` - 관계 변화 기록

### 8.4 메모리 API
- [ ] `/api/v1/memories/search` - 메모리 검색
- [ ] `/api/v1/memories/important` - 중요 메모리

### 8.5 비용 추적 API
- [ ] `/api/v1/costs/usage` - 사용량 조회
- [ ] `/api/v1/costs/summary` - 비용 요약

## 📋 Phase 9: 테스트

### 9.1 단위 테스트
- [ ] 스키마 검증 테스트
- [ ] 서비스 로직 테스트
- [ ] 프롬프트 생성 테스트

### 9.2 통합 테스트
- [ ] 2단계 워크플로우 테스트
- [ ] 메모리 검색 테스트
- [ ] 관계 변화 테스트

### 9.3 E2E 테스트
- [ ] 전체 대화 플로우 테스트
- [ ] 이벤트 트리거 테스트
- [ ] 비용 추적 테스트

## 📋 Phase 10: 최적화 & 모니터링

### 10.1 성능 최적화
- [ ] 프롬프트 캐싱
- [ ] 벡터 검색 최적화
- [ ] 병렬 처리

### 10.2 모니터링
- [ ] 토큰 사용량 대시보드
- [ ] 응답 시간 추적
- [ ] 에러 로깅

## 🚀 우선순위 높은 작업

1. **데이터베이스 설정** - 모든 것의 기반
2. **페르소나 시스템** - 캐릭터 정의
3. **1차/2차 스키마** - 데이터 구조
4. **2단계 워크플로우** - 핵심 로직
5. **메모리 시스템** - 대화 연속성

## 📝 참고사항

- 각 Phase는 순차적으로 진행하되, 병렬 가능한 작업은 동시 진행
- 테스트는 각 Phase 완료 시 즉시 작성
- 문서화는 구현과 동시에 진행
- 성능 이슈는 발견 즉시 해결