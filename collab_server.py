#!/usr/bin/env python3
"""Antigravity JARVIS — Gemini × Claude Real-Time Collaboration Server.

Runs a lightweight zero-dependency HTTP API server so the 3D JARVIS dashboard
can orchestrate real Google Gemini and Anthropic Claude cross-talk turns without
exposing API keys in the browser.

Usage:
  export GEMINI_API_KEY="AIza..."
  export ANTHROPIC_API_KEY="sk-ant-..."
  python3 collab_server.py --port 8787 --project-dir .
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-20250514")
PROJECT_DIR = Path(".").resolve()

ROLE_PROMPTS = {
    (1, "gemini"): "당신은 Google Gemini 수석 아키텍트입니다. 제공된 프로젝트 파일 목록과 사용자 목표를 분석해 핵심 설계안, 수정 대상 파일, 위험 요소를 한국어로 간결하게 제시하세요.",
    (2, "claude"): "당신은 Anthropic Claude 시니어 엔지니어입니다. Gemini의 설계안을 비평·보완하고 실제 적용 가능한 코드 변경(Diff 또는 함수 단위 코드)을 한국어로 작성하세요.",
    (3, "gemini"): "당신은 Google Gemini 교차 검증자입니다. Claude가 작성한 코드와 패치에서 누락된 엣지 케이스, 보안, house_rules 준수 여부를 검토해 최종 보완점을 합의하세요.",
    (4, "claude"): "당신은 Anthropic Claude 릴리스 리드입니다. 3라운드까지의 Gemini×Claude 토론을 종합해 최종 합의 요약과 Airlock 승인용 코드 패치(Diff)를 한국어로 정리하세요.",
}


def collect_project_snapshot(root: Path, max_files: int = 30) -> str:
    """Summarize top-level project files so both Gemini and Claude share context."""
    items: list[str] = []
    skip = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
    for path in sorted(root.rglob("*")):
        if any(part in skip for part in path.parts):
            continue
        if path.is_file():
            rel = path.relative_to(root)
            items.append(f"- {rel} ({path.stat().st_size} bytes)")
            if len(items) >= max_files:
                break
    return "\n".join(items) if items else "(프로젝트 파일 없음)"


def call_gemini(system_prompt: str, user_prompt: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY 환경 변수가 설정되지 않았습니다.")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={api_key}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"]


def call_claude(system_prompt: str, user_prompt: str) -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY 환경 변수가 설정되지 않았습니다.")

    payload = {
        "model": CLAUDE_MODEL,
        "max_tokens": 1400,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["content"][0]["text"]


class CollabHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, body: dict) -> None:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        self._send_json(200, {"ok": True})

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            index_path = Path(__file__).resolve().parent / "index.html"
            if index_path.exists():
                raw = index_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
        if self.path == "/api/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "project_dir": str(PROJECT_DIR),
                    "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
                    "claude_configured": bool(os.environ.get("ANTHROPIC_API_KEY")),
                    "gemini_model": GEMINI_MODEL,
                    "claude_model": CLAUDE_MODEL,
                },
            )
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/collab/turn":
            self._send_json(404, {"error": "Not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            agent = str(body.get("agent", "gemini")).lower()
            round_num = int(body.get("round", 1))
            goal = str(body.get("goal", "")).strip()
            transcript = body.get("transcript") or []

            snapshot = collect_project_snapshot(PROJECT_DIR)
            history = "\n\n".join(
                f"[{t.get('agent', '').upper()} - R{t.get('round', '')}]\n{t.get('text', '')}"
                for t in transcript
            )
            system_prompt = ROLE_PROMPTS.get(
                (round_num, agent),
                "당신은 협업 AI 엔지니어입니다. 한국어로 간결하고 실용적으로 답변하세요.",
            )
            user_prompt = (
                f"대상 프로젝트 경로: {PROJECT_DIR.name}\n"
                f"프로젝트 파일 목록:\n{snapshot}\n\n"
                f"프로젝트 목표: {goal}\n\n"
                f"지금까지의 교차 토론 기록:\n{history or '(첫 발언)'}"
            )

            text = (
                call_gemini(system_prompt, user_prompt)
                if agent == "gemini"
                else call_claude(system_prompt, user_prompt)
            )
            self._send_json(200, {"agent": agent, "round": round_num, "text": text})
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
            self._send_json(502, {"error": f"Upstream API HTTP {exc.code}: {detail}"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})


def main() -> None:
    global PROJECT_DIR
    parser = argparse.ArgumentParser(description="Antigravity JARVIS Gemini × Claude Server")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8787")))
    parser.add_argument("--project-dir", default=".", help="Target project directory to inspect")
    args = parser.parse_args()

    PROJECT_DIR = Path(args.project_dir).resolve()
    server = ThreadingHTTPServer(("0.0.0.0", args.port), CollabHandler)
    print(f"JARVIS Gemini × Claude server listening on http://0.0.0.0:{args.port} (project={PROJECT_DIR})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")


if __name__ == "__main__":
    main()
