#!/usr/bin/env python3
"""Refuse a reviewer subagent's attempt to read the reports other review lanes filed; leave the lead's session alone.

A review lane that sees what another lane concluded is no longer blind, and a blind re-review after correction is the point of the round. Reports are files under `<run dir>/lane-reports/`, and a Codex lane's response is copied under `runs/ask/` by `ocs ask --trace`; the lead reads both from its own session and hands the Planner or the executor their paths.

Scope is `agent_id`, which a subagent's tool events carry and the lead's do not: a main session started with `--agent` carries `agent_type` too, so `agent_type` alone would lock it out. A payload without `agent_id` passes. Otherwise `agent_type`, with any `<plugin>:` prefix stripped, decides: `planner` and `executor` pass, because they consume the reports, and every other subagent is refused. That covers every reviewer role, and the lookups a reviewer spawns, since `spawn-guard.py` lets a worker start the built-in `Explore`, which would otherwise read reports on its behalf.

What is refused:

- A Read `file_path`, a Grep `path` or `glob`, or a Glob `path` or `pattern` whose `/`-separated segments hold `lane-reports`, or `runs` then `ask`. A path is tested below the project: the nearest ancestor of the payload's `cwd` that holds `.git`, and `CLAUDE_PROJECT_DIR`, are taken out first, so a checkout whose own absolute path has a `lane-reports` segment does not refuse every call.
- A Bash command that, with heredoc bodies dropped as `spawn-guard.py` drops them, has a shell word or a text holding either of those bounded by `/` on at least one side, or a shell word that is `reopen-lane`, or that holds it as a whitespace-separated word: the code cannot tell a quoted command string such as the argument of `sh -c` from any other quoted string, so `grep -n 'run reopen-lane now' f` is refused and a pattern that joins it to other characters, `--grep=reopen-lane` or `"reopen-lane|"`, passes. A reviewer files its report through `file-report`, whose heredoc body may name those paths, and may not reopen its own lane to replace a `BLOCK`.
- A Bash command whose shell words, in order, hold `lanes` right after `execute` or after a script ending `state.py`, or a quoted command string holding that pair as whitespace-separated words: `ocs state execute lanes` prints each filed lane's verdict and counts for the round, so a reviewer that runs it mid-round is no longer blind of the lanes beside it. The bare word `lanes` passes, and a quoted string holding the pair, `grep -n 'execute lanes' f`, is refused the way `reopen-lane` is.

This is a speed bump with named holes, not a boundary:

- An ancestor search, `grep -r` from Bash over a root that holds the reports, or an `rg` run with a flag that shows hidden directories, or a Grep whose root does. The subagent roles measured so far had no Grep tool, Bash `grep -r` from the repository root reached a filed report, and a default `rg` found nothing in the same run; `rg` with such a flag was not measured. A wildcard or brace inside the directory name of a Glob or Grep pattern, `lane-report*` or `{lane-reports,x}`, or of a Bash path, `cat runs/*/lane-*/round-1/*`, is the same hole, and so is the directory spelled in another case on a case-insensitive volume.
- A path the shell assembles at run time, and a bare `lane-reports` word, as in `cd lane-reports` after a `cd` into the run directory. Refusing the bare word would also refuse every reviewer command that searches for it, `grep -n "lane-reports" <file>` included.
- A heredoc body that a shell or an interpreter runs, `python3 - <<'EOF'` with a script that opens a report: the body is dropped before the test, because a reviewer's own `file-report` call carries the report in one. A `<<X` inside a comment drops the lines after it the same way, as `spawn-guard.py` reads it.
- A project's own directory with one of those names, `src/runs/ask/handler.py` or `docs/lane-reports/index.md`: the test looks at path segments and does not look for the state directory, so a subagent other than the planner and the executor is refused it in any run, with the text that it names filed review reports. This is a false refusal the guard accepts, not a hole.
- The `lanes` command spelled with something other than `execute` or a `state.py` path before it, a shell alias or a wrapper script of the reviewer's own, and the same text read by an interpreter from a heredoc.
- MCP file tools, and a shell command run through another built-in tool such as Monitor, which the matcher does not reach.
- A Codex lane, which no Claude hook reaches.

Exit 2 blocks the call and hands the reason to the model that made it. An unreadable payload exits 0.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Subagents that consume filed reports instead of judging blind.
ALLOWED_TYPES = {"planner", "executor"}


def _load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _strings(tool_input: dict, keys: tuple) -> list:
    return [str(tool_input[key]) for key in keys if isinstance(tool_input.get(key), str)]


def refusal(tool: str, tool_input: dict, cwd: object = None) -> str | None:
    lane_reports = _load(os.path.join(os.path.dirname(HERE), "libexec", "lib", "lane_reports.py"), "_kein_lane_reports")
    roots = lane_reports.project_roots(cwd)
    if tool == "Read":
        paths = _strings(tool_input, ("file_path",))
    elif tool == "Grep":
        paths = _strings(tool_input, ("path", "glob"))
    elif tool == "Glob":
        paths = _strings(tool_input, ("path", "pattern"))
    elif tool == "Bash":
        paths = []
    else:
        return None
    for path in paths:
        if lane_reports.path_names_guarded(lane_reports.below_project(path, roots)):
            return f"{path!r} names filed review reports"
    if tool != "Bash":
        return None
    spawn_guard = _load(os.path.join(HERE, "spawn-guard.py"), "_kein_spawn_guard")
    command = lane_reports.below_project(spawn_guard._without_heredoc_bodies(str(tool_input.get("command", ""))), roots)
    # Both lexer readings, as spawn-guard reads `#`: a quote opened inside a comment must not hide the rest of the command.
    readings = [spawn_guard._tokens(command, "#"), spawn_guard._tokens(command, "")]
    words = list(dict.fromkeys(readings[0] + readings[1]))
    for text in [command] + words:
        if lane_reports.text_names_guarded(text):
            return "this command names filed review reports"
    if lane_reports.names_reopen(words):
        return "this command reopens a review lane"
    # In order, per reading: the deduplicated list above can split `execute` from `lanes`.
    if any(lane_reports.names_lane_listing(tokens) for tokens in readings):
        return "this command lists the lanes that have filed"
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict) or not payload.get("agent_id"):
        return 0
    role = str(payload.get("agent_type") or "").rsplit(":", 1)[-1]
    if role in ALLOWED_TYPES:
        return 0
    tool_input = payload.get("tool_input")
    what = refusal(str(payload.get("tool_name", "")), tool_input if isinstance(tool_input, dict) else {}, payload.get("cwd"))
    if what is None:
        return 0
    print(
        f"Refused: {what}. A review lane works blind of the other lanes' reports, so a reviewer does not read what another lane filed, does not reopen a lane, and does not list what the lanes have filed. "
        "File your own report with the command in your package, when it names one, and make the line it prints your final message; the lead reads the reports it needs. "
        "Everything else you were given to review stays open to you.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
