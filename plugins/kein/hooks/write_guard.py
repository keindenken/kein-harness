#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stop a member from changing files not in its role's `write`.

Only file editing tools are checked. A guard against mistakes; it does not stop writes through Bash.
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
    member = members.current(folder, event.get("session_id"))  # the SessionStart hook has already recorded a new session ID
    if not target or not member or members.allowed(member["write"], member["root"], Path(event["cwd"]) / target):
        return 0
    with open(folder.parent / "refusals.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rule": "write", "run": member["name"], "detail": target}, ensure_ascii=False) + "\n")
    print(f"Blocked by the kein hook. The `{member['role']}` role may change only {', '.join(member['write'])} under {member['root']}. If this file must change too, do not write it some other way; tell the user or the lead, with the reason.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
