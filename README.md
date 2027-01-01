# Antigravity JARVIS — Virtual Command Center

음성·텍스트 명령, 3D 플라즈마 코어 상태 시각화, Airlock(승인 대기함) 및 `inbox → outbox → archive` 폴더 연동 워크플로를 지원하는 JARVIS 프로그램입니다.

## 폴더 구조

```text
my-jarvis/
├── index.html               # JARVIS 대시보드 (단일 HTML 앱)
├── worker.py                # inbox -> outbox 자동 처리 워커
├── playbooks/
│   └── house_rules.md       # 작업 처리 시 우선 참조 규칙
├── inbox/                   # 대시보드에서 접수된 명령 JSON
├── outbox/                  # 워커가 생성한 승인 대기 결과 JSON
└── archive/                 # 승인/반려 완료 및 처리된 요청 보관
```

## 사용 방법

1. **가상 모드(바로 실행)**: Chrome 또는 Edge에서 `index.html`을 열면 폴더 연결 없이 즉시 음성/텍스트 명령, Airlock 승인·반려, 아카이브, TTS 설정을 사용할 수 있습니다.
2. **폴더 연동 모드**:
   - 터미널에서 워커를 실행합니다:
     ```bash
     python3 worker.py
     ```
   - `index.html` 상단의 **[📂 폴더 연결]** 버튼을 눌러 `my-jarvis` 폴더를 선택합니다.
   - 명령을 입력하거나 말하면 `inbox/`에 저장되고, `worker.py`가 결과를 `outbox/`에 생성하며, Airlock에서 승인 시 `archive/`로 이동합니다.
