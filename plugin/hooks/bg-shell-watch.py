#!/usr/bin/env python3
"""Tell the user about a background shell that has been running a long time, so one started and forgotten does not sit there for hours.

Two modes share one state file per session. `start` runs on PostToolUse for Bash: a call with `tool_input.run_in_background` true carries `tool_response.backgroundTaskId`, and that id is the same one a later Stop payload lists in `background_tasks`, so the real start time is recorded here. A Stop payload has no start time of its own. `stop` runs on Stop: it matches `background_tasks` against the recorded starts and, for a shell running longer than its threshold, prints a `systemMessage` the user sees. A silent exit 0 is every other outcome.

What it leaves alone: a subagent, and a shell whose command runs `ocs team` or `ocs ask`, because the lead is waiting on those on purpose (the same line `fsd`'s stop hook draws). A shell the hook never saw start is timed from the first Stop that lists it. The first notice for a shell comes at KEIN_BG_WATCH_MIN minutes (default 15); each later one at double the previous age, so a dev server left up on purpose is mentioned at 15, 30, 60 minutes and not on every turn. It never blocks and never raises. The state lives under the temp directory, keyed by session id, since a hook runs in any project.
"""
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

DEFAULT_MINUTES = 15
LANE = re.compile(r"(^|[\s;&|(])ocs\s+(team|ask)(\s|$)")


def _state_path(session_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id)[:80] or "unknown"
    return Path(tempfile.gettempdir()) / "kein-bg-shell-watch" / f"{safe}.json"


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)


def _threshold_seconds() -> float:
    try:
        minutes = float(os.environ.get("KEIN_BG_WATCH_MIN", DEFAULT_MINUTES))
    except ValueError:
        minutes = DEFAULT_MINUTES
    return max(minutes, 0.0) * 60


def _start(payload: dict) -> None:
    tool_input = payload.get("tool_input")
    tool_response = payload.get("tool_response")
    if not isinstance(tool_input, dict) or not isinstance(tool_response, dict):
        return
    task_id = tool_response.get("backgroundTaskId")
    if tool_input.get("run_in_background") is not True or not isinstance(task_id, str) or not task_id:
        return
    path = _state_path(str(payload.get("session_id") or ""))
    state = _load(path)
    state[task_id] = {"started": time.time(), "notified_at": 0.0}
    _save(path, state)


def _age_text(seconds: float) -> str:
    minutes = int(seconds // 60)
    if minutes < 60:
        return f"{minutes}분"
    return f"{minutes // 60}시간 {minutes % 60}분" if minutes % 60 else f"{minutes // 60}시간"


def _stop(payload: dict) -> None:
    tasks = payload.get("background_tasks")
    if not isinstance(tasks, list):
        return
    path = _state_path(str(payload.get("session_id") or ""))
    state = _load(path)
    now = time.time()
    threshold = _threshold_seconds()
    live = {}
    lines = []
    for task in tasks:
        if not isinstance(task, dict) or task.get("status") != "running" or task.get("type") != "shell":
            continue
        task_id = task.get("id")
        command = task.get("command")
        if not isinstance(task_id, str) or not task_id:
            continue
        command = command if isinstance(command, str) else ""
        entry = state.get(task_id) if isinstance(state.get(task_id), dict) else {"started": now, "notified_at": 0.0}
        live[task_id] = entry
        if LANE.search(command):
            continue
        age = now - float(entry.get("started", now))
        next_at = float(entry.get("notified_at", 0.0)) * 2 or threshold
        if age >= max(next_at, threshold):
            entry["notified_at"] = age
            label = command or str(task.get("description") or task_id)
            lines.append(f"- {label[:80]} ({_age_text(age)}째)")
    _save(path, live)
    if lines:
        header = f"백그라운드 쉘 {len(lines)}개가 오래 떠 있습니다. 필요 없으면 정리하세요."
        print(json.dumps({"systemMessage": "\n".join([header, *lines])}, ensure_ascii=False))


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return 0
        if mode == "start":
            _start(payload)
        elif mode == "stop":
            _stop(payload)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
