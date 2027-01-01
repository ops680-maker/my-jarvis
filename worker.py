#!/usr/bin/env python3
"""Antigravity JARVIS local inbox/outbox worker.

Watches `inbox/*.json`, reads `playbooks/house_rules.md`, generates structured
Airlock result files into `outbox/result_<id>.json`, and moves processed
requests to `archive/processed_<filename>`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
INBOX_DIR = BASE_DIR / "inbox"
OUTBOX_DIR = BASE_DIR / "outbox"
ARCHIVE_DIR = BASE_DIR / "archive"
PLAYBOOK_PATH = BASE_DIR / "playbooks" / "house_rules.md"


def ensure_dirs() -> None:
    for directory in (INBOX_DIR, OUTBOX_DIR, ARCHIVE_DIR, PLAYBOOK_PATH.parent):
        directory.mkdir(parents=True, exist_ok=True)


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_house_rules() -> str:
    if PLAYBOOK_PATH.exists():
        return PLAYBOOK_PATH.read_text(encoding="utf-8")
    return ""


def build_result(task: dict, house_rules_loaded: bool) -> dict:
    task_id = str(task.get("id") or f"task_{int(time.time() * 1000)}")
    command = str(task.get("command") or "").strip()
    title = str(task.get("title") or command[:24] or task_id)
    lower = command.lower()

    if any(k in lower for k in ("브리핑", "일정", "업무")):
        category = "브리핑"
        summary = f"'{title}' 브리핑 초안이 준비되었습니다. Airlock에서 확인 후 승인해 주세요."
        details = (
            f"• 요청 내용: {command}\n"
            "• 핵심 항목: 오늘의 우선 작업 정리 및 미확정 일정 점검\n"
            "• 주의사항: 세부 시간 및 참석자는 사용자 확인 필요"
        )
    elif any(k in lower for k in ("홍보", "포스터", "초안", "슬라이드")):
        category = "콘텐츠 초안"
        summary = f"'{title}' 홍보 초안을 생성했습니다. 시작 시간과 마감일은 미기재 상태입니다."
        details = (
            f"• 요청 내용: {command}\n"
            "• 구성안: 메인 타이틀 + 핵심 메시지 3줄 + 참여 안내\n"
            "• 미확정 항목: 일시, 장소, 마감일(미기재)"
        )
    else:
        category = "일반 명령"
        summary = f"'{title}' 작업 초안이 완료되어 Airlock 승인을 기다리고 있습니다."
        details = (
            f"• 원문 명령: {command}\n"
            f"• 하우스 룰 적용: {'예 (playbooks/house_rules.md)' if house_rules_loaded else '기본 규칙'}\n"
            "• 다음 단계: 음성으로 '승인해' 또는 카드의 승인 버튼 클릭"
        )

    return {
        "id": task_id,
        "category": category,
        "title": title,
        "summary": summary,
        "details": details,
        "source_command": command,
        "status": "pending_approval",
        "created_at": now_str(),
    }


def process_inbox_once() -> int:
    ensure_dirs()
    house_rules_loaded = bool(load_house_rules().strip())
    processed = 0

    for task_file in sorted(INBOX_DIR.glob("*.json")):
        try:
            task = json.loads(task_file.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[ERROR] Failed to parse {task_file.name}: {exc}")
            continue

        result = build_result(task, house_rules_loaded)
        output_rel = (task.get("constraints") or {}).get("output_path")
        if output_rel:
            out_path = BASE_DIR / output_rel
            out_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            out_path = OUTBOX_DIR / f"result_{result['id']}.json"

        out_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        shutil.move(str(task_file), str(ARCHIVE_DIR / f"request_{task_file.name}"))
        print(f"[OK] {task_file.name} -> {out_path.relative_to(BASE_DIR)}")
        processed += 1

    return processed


def main() -> None:
    parser = argparse.ArgumentParser(description="Antigravity JARVIS local inbox/outbox worker")
    parser.add_argument("--once", action="store_true", help="Process current inbox files once and exit")
    parser.add_argument("--interval", type=float, default=2.0, help="Polling interval in seconds (default: 2.0)")
    args = parser.parse_args()

    ensure_dirs()
    if args.once:
        count = process_inbox_once()
        print(f"Processed {count} task(s).")
        return

    print(f"JARVIS worker watching {INBOX_DIR} (interval={args.interval}s)...")
    try:
        while True:
            process_inbox_once()
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nJARVIS worker stopped.")


if __name__ == "__main__":
    main()
