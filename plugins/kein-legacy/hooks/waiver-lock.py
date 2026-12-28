#!/usr/bin/env python3
"""Let a Bash command carry a waiver flag (`--waive-audit` for an execute close, `--waive-review` for a ralplan approval) only in a turn the user opened with `/kein-legacy:cancel --complete <reason>`.

This is a speed bump, not a boundary. It stops a lead that reaches for the waiver on its own from doing it by accident or by habit, and it makes the waiver cost the user one typed line. It does not stop a lead that is set on bypassing it.

Two modes, registered as two hooks:

- `arm`, on `UserPromptSubmit`: when the typed line, after leading whitespace, starts with `/kein-legacy:cancel`, then spaces or tabs, then `--complete` as a whole word, it writes a one-shot token to `<state-dir>/runs/cancel/<session_id>.json`. It prints nothing on stdout, because that output would enter the model's context, and every failure exits 0. The pattern is anchored to the skill's grammar, which enters `--complete` mode only when the arguments begin with it, so `/kein-legacy:cancel-foo`, `/kein-legacy:cancelled`, `/kein-legacy:cancel abandon, do not --complete it` and a `--complete` on a later line do not match. Any other prompt touches nothing, so a project that never uses kein gets no `.agents/` from every prompt. The bare `/cancel` form arms nothing: a hook cannot tell from `prompt` whose skill a bare line loaded when two plugins define `cancel`.
- `guard`, on `PreToolUse` for Bash: a command that contains neither waiver flag passes at once. The two flags share the token, so one typed line opens one call carrying either. A subagent (`agent_id` present) is refused and the token is left alone, since workers never close or approve runs. The lead passes only when the session's token exists, names the same `session_id`, is at most 10 minutes old, and, when both the token and the payload carry `prompt_id`, names the same one. An allowed call deletes the token first, so one typed command is worth exactly one waiver call. A refusal exits 2 and hands the reason to the model.

What binds the token to the turn: `prompt_id` is on both the `UserPromptSubmit` and the `PreToolUse` payload and is equal within one turn (measured on Claude Code 2.1.334). Where a payload carries no `prompt_id`, the 10-minute cap is the whole bound.

Limits, none of which this hook closes:

- It matches command text. A model that writes the flag in any spelling the shell assembles at run time (a line continuation, quoting inside the flag, a variable), that writes a script file which builds the flag, or that imports a `state.py` and calls `close` or `approve` with a waiver, bypasses it.
- A typed `/kein-legacy:cancel --complete` line in a nested `claude -p` session that the model starts arms that session's own token the same way a user's line does.
- Hooks run only in Claude Code, so another vendor's `ocs team` worker and the owner's own terminal are not covered. The owner's terminal use is intended.
- The token is consumed even if another `PreToolUse` hook then blocks the same call.
- Any Bash command that carries the flag text, a `grep` included, consumes the token.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

FLAGS = ("--waive-audit", "--waive-review")
ARM_PROMPT = re.compile(r"/kein-legacy:cancel[ \t]+--complete(?!\S)")
SESSION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
MAX_AGE_SECONDS = 600
PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR_SCRIPT = os.path.join(PLUGIN_ROOT, "libexec", "ocs-state-dir")

WORKER_REFUSAL = "Refused: a worker does not close or approve runs with a waiver flag. Report to the lead that the run needs the owner's waiver."
REFUSAL = (
    "Refused: a waiver flag (--waive-audit, --waive-review) is unlocked only in the turn the user starts with `/kein-legacy:cancel --complete <reason>`. "
    f"Ask the user to type that line, and do not retry this command until they have."
)


def _token_dir() -> str | None:
    try:
        done = subprocess.run([STATE_DIR_SCRIPT, "runs/cancel"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    path = done.stdout.strip()
    return path if done.returncode == 0 and path else None


def _token_path(session_id: object) -> str | None:
    if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
        return None
    directory = _token_dir()
    return os.path.join(directory, f"{session_id}.json") if directory else None


def arm(raw: str) -> int:
    try:
        payload = json.loads(raw)
        prompt = payload["prompt"]
        if not isinstance(prompt, str):
            return 0
        prompt = prompt.lstrip()
        if not ARM_PROMPT.match(prompt):
            return 0
        path = _token_path(payload.get("session_id"))
        if path is None:
            return 0
        prompt_id = payload.get("prompt_id")
        token = {
            "session_id": payload["session_id"],
            "prompt_id": prompt_id if isinstance(prompt_id, str) and prompt_id else None,
            "created_at": time.time(),
        }
        temporary = f"{path}.{os.getpid()}.tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(token, handle)
        os.replace(temporary, path)
    except Exception:
        # The hook must never disturb the prompt, and a missing token only means the waiver stays locked.
        return 0
    return 0


def _refuse(reason: str = REFUSAL) -> int:
    print(reason, file=sys.stderr)
    return 2


def _command(raw: str) -> tuple[str, dict]:
    try:
        payload = json.loads(raw)
    except ValueError:
        return raw, {}
    if not isinstance(payload, dict):
        return raw, {}
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    # A payload whose shape cannot be read is scanned as text, so a call that carries the flag is not let through for being unparseable.
    return (command if isinstance(command, str) else raw), payload


def guard(raw: str) -> int:
    command, payload = _command(raw)
    if not any(flag in command for flag in FLAGS):
        return 0
    if payload.get("agent_id"):
        return _refuse(WORKER_REFUSAL)
    path = _token_path(payload.get("session_id"))
    if path is None:
        return _refuse()
    try:
        with open(path, encoding="utf-8") as handle:
            token = json.load(handle)
        age = time.time() - float(token["created_at"])
        if token["session_id"] != payload["session_id"] or age > MAX_AGE_SECONDS or age < -60:
            return _refuse()
        prompt_id = payload.get("prompt_id")
        if token.get("prompt_id") and prompt_id and token["prompt_id"] != prompt_id:
            return _refuse()
        # Deleting is the consumption: if it cannot be done, the token could be spent twice, so the call is refused.
        os.unlink(path)
    except Exception:
        return _refuse()
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        raw = sys.stdin.read()
    except Exception:
        raw = ""
    if mode == "arm":
        return arm(raw)
    if mode == "guard":
        return guard(raw)
    return 0


if __name__ == "__main__":
    sys.exit(main())
