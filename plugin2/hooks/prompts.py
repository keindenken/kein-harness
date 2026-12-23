#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""리드 세션과 서브에이전트에 프롬프트를 주입한다.

플러그인의 `prompts/<역할>.md` 뒤에 오너의 `~/.agents/kein/prompts/`와 프로젝트의 `.agents/kein/prompts/`를 이어 붙인다. 두 폴더는 1.x와 공유한다.
출력을 스크립트가 읽는 `claude -p` 세션에는 주입하지 않는다. 시험할 때는 `KEIN2_PROMPTS=1`로 주입한다.
"""
import json
import os
import re
import sys
from pathlib import Path


def layers(role, cwd):
    for base in (Path.home(), Path(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)):
        folder = base / ".agents" / "kein" / "prompts"
        for path in [folder / f"{role}.md", *sorted(folder.glob(f"{role}.*.md"))]:
            if path.is_file():
                text = re.sub(r"\A---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), count=1, flags=re.S).strip()
                if text:
                    yield f"<!-- {role} 프롬프트: {path} -->\n{text}"


def main():
    role = sys.argv[1]
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT") != "cli" and os.environ.get("KEIN2_PROMPTS") != "1":
        return
    event = json.load(sys.stdin)
    parts = []
    # 리뷰어는 측정한 프롬프트만으로 성적을 확인했으므로 플러그인의 워커 프롬프트를 더하지 않는다.
    if not (role == "worker" and event.get("agent_type") == "kein2:reviewer"):
        parts.append((Path(__file__).resolve().parent.parent / "prompts" / f"{role}.md").read_text(encoding="utf-8").strip())
    out = {}
    try:
        parts += layers(role, event.get("cwd") or ".")
    except (OSError, ValueError) as error:
        out["systemMessage"] = f"kein2: {role} 프롬프트 일부를 읽지 못했습니다: {error}"
    if parts:
        out["hookSpecificOutput"] = {"hookEventName": event["hook_event_name"], "additionalContext": "\n\n".join(parts)}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
