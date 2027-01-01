# Antigravity JARVIS — 3D Gemini × Claude Command Center

실시간 **3D 홀로그램 코어**, **Google Gemini × Anthropic Claude 4라운드 교차 협업실**, 그리고 **Airlock 승인 대기함("Nothing goes out without a yes")**을 갖춘 JARVIS 커맨드 센터입니다.

- **라이브 웹페이지 (GitHub Pages)**: https://ops680-maker.github.io/my-jarvis/

## 폴더 구조

```text
my-jarvis/
├── index.html               # 3D JARVIS + Gemini × Claude 협업 대시보드
├── collab_server.py         # 실제 Gemini + Claude API 교차 협업 백엔드 서버
├── worker.py                # inbox -> outbox 자동 처리 워커
├── playbooks/
│   └── house_rules.md       # 작업 처리 시 우선 참조 규칙
├── inbox/                   # 대시보드에서 접수된 명령 JSON
├── outbox/                  # 워커가 생성한 승인 대기 결과 JSON
└── archive/                 # 승인/반려 완료 및 합의 패치 보관
```

## Gemini × Claude 공동 프로젝트 실행 방법

1. **즉시 체험 (시뮬레이션 모드)**: 웹페이지에서 목표를 입력하고 **[🤝 공동 실행]**을 누르면 4라운드 교차 토론과 Airlock 패치 승인을 바로 체험할 수 있습니다.
2. **실제 Gemini + Claude API 연동 (권장 · 서버 모드)**:
   ```bash
   export GEMINI_API_KEY="AIza..."
   export ANTHROPIC_API_KEY="sk-ant-..."
   python3 collab_server.py --port 8787 --project-dir /path/to/your-project
   ```
   대시보드 상단 **[⚙️ API·설정]**에서 `로컬/Cloud Run 협업 서버`를 선택하고 서버 주소를 입력하면 실제 Gemini와 Claude가 프로젝트 파일을 함께 보고 교차 토론합니다.
3. **브라우저 직접 호출 모드**: **[⚙️ API·설정]**에서 `브라우저 직접 API 호출`을 선택하고 Gemini/Claude API 키를 입력해 바로 호출할 수도 있습니다.
