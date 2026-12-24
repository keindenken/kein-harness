#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""팀원이 역할의 `write`에 없는 파일을 수정하지 못하게 한다.

파일 수정 도구만 확인한다. 실수를 막는 장치이고, Bash로 쓰는 것까지 막지 않는다.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import members


def main():
    event = json.load(sys.stdin)
    tool = event.get("tool_input") or {}
    target = tool.get("file_path") or tool.get("notebook_path")
    folder = members.store(event["cwd"]) or members.store(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    member = members.current(folder, event.get("session_id"))  # 새 세션 ID는 SessionStart 훅이 이미 기록했다
    if not target or not member or members.allowed(member["write"], member["root"], Path(event["cwd"]) / target):
        return 0
    with open(folder.parent / "refusals.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rule": "write", "run": member["name"], "detail": target}, ensure_ascii=False) + "\n")
    print(f"kein-beta의 훅이 막았다. `{member['role']}` 역할이 수정할 수 있는 곳은 {member['root']}의 {', '.join(member['write'])}이다. 이 파일도 수정해야 하면 다른 방법으로 쓰지 말고, 이유와 함께 사용자나 lead에게 알린다.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
