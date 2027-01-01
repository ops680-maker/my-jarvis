# Antigravity JARVIS House Rules

이 문서는 JARVIS 워커가 `inbox/`의 작업을 처리해 `outbox/`로 결과를 생성할 때 반드시 먼저 읽어야 하는 기본 운영 규칙입니다.

## 1. Airlock 원칙 (승인 전 격리)
- 모든 산출물은 먼저 `outbox/result_<task_id>.json`으로 작성합니다.
- 사용자의 명시적 승인("승인해" 또는 Airlock 카드의 Approve 클릭) 전에는 외부 전송·배포·확정 처리를 수행하지 않습니다.

## 2. 불확실한 정보 처리
- 날짜, 시작 시간, 마감일, 연락처, 금액 등 사용자가 확정하지 않은 값은 임의로 추측하지 말고 `미기재` 또는 `확인 필요`로 표시합니다.

## 3. 출력 JSON 스키마
```json
{
  "id": "task_1700000000000",
  "category": "브리핑 | 콘텐츠 초안 | 분석 | 일반 명령",
  "title": "짧고 명확한 작업 제목",
  "summary": "음성(TTS)으로 읽기 좋은 1~2문장 핵심 요약",
  "details": "상세 체크리스트 또는 초안 내용",
  "status": "pending_approval",
  "created_at": "YYYY-MM-DD HH:MM:SS"
}
```
