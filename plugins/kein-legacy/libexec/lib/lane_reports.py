"""The directory a review lane's filed report lives in, and the tests that say whether a path or a shell word names it.

The writers in the ralplan and execute state scripts and the lane guard hook take the directory name from here, so the hook and the writers cannot drift apart.
Nothing here writes or reads a state file: filing touches only the report files, so concurrent lanes and several runs never contend for a state write.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

# A run's filed reports live under `<run dir>/lane-reports/`.
REPORTS_DIR = "lane-reports"
# `ocs ask --trace` copies each Codex lane's response to `<state dir>/runs/ask/<stamp>-<role>/response.txt`, outside `lane-reports/`, and a reviewer has no reason to read another lane's.
ASK_SEGMENTS = ("runs", "ask")

# A directory name bounded by `/` on at least one side and by nothing that continues a name on the other, so `lane-reports-old` and `my-lane-reports/` are not it and a bare `lane-reports` word is not it either.
_NAME_CONTINUES = r"A-Za-z0-9_.@-"


def _word(name: str) -> str:
    escaped = re.escape(name)
    return rf"(?:/{escaped}(?![{_NAME_CONTINUES}])|(?<![{_NAME_CONTINUES}]){escaped}/)"


_REPORTS_WORD = re.compile(_word(REPORTS_DIR))
_ASK_WORD = re.compile(_word("/".join(ASK_SEGMENTS)))
REOPEN_WORD = "reopen-lane"
LANES_WORD = "lanes"


def path_segments(path: str) -> List[str]:
    return [segment for segment in str(path).split("/") if segment]


def path_names_guarded(path: str) -> bool:
    """Whether the `/`-separated segments of a file path, a search root or a glob hold the reports directory, or `runs` then `ask` side by side."""
    segments = path_segments(path)
    if REPORTS_DIR in segments:
        return True
    pair = list(ASK_SEGMENTS)
    return any(segments[index:index + len(pair)] == pair for index in range(len(segments)))


def text_names_guarded(text: str) -> bool:
    """Whether a shell word or a command's text holds the reports directory or `runs/ask` bounded by `/` on at least one side."""
    return bool(_REPORTS_WORD.search(text) or _ASK_WORD.search(text))


def names_reopen(words: Iterable[str]) -> bool:
    """Whether a shell word is the `reopen-lane` subcommand, or a quoted command string such as the argument of `sh -c` holds it as a whitespace-separated word. A pattern that merely holds the text, `--grep=reopen-lane` or `reopen-lane|file-report`, is not the subcommand."""
    return any(part == REOPEN_WORD for word in words for part in str(word).split())


def names_lane_listing(words: Iterable[str]) -> bool:
    """Whether a command's shell words, in order, hold the `lanes` subcommand of `state execute`: the word `lanes` right after `execute`, or right after a script ending `state.py`, a quoted command string such as the argument of `sh -c` being read as its whitespace-separated words.
    `lanes` prints each filed lane's verdict and counts, so a reviewer that runs it mid-round is no longer blind of the lanes beside it. The bare word `lanes` is not refused, since a reviewer searches for it and `execute` or a script path need not stand beside it."""
    parts = [part for word in words for part in str(word).split()]
    return any(after == LANES_WORD and (before == "execute" or before.endswith("state.py")) for before, after in zip(parts, parts[1:]))


def project_roots(cwd: object) -> List[str]:
    """The project roots a path may be taken below: the nearest ancestor of `cwd` that holds `.git` (a file in a linked worktree, a directory elsewhere), and `CLAUDE_PROJECT_DIR` when set.
    A checkout whose own absolute path has a `lane-reports` segment must not lock a reviewer out of every call, so the guard tests only what sits below the project.
    `cwd` itself is not taken as a root when no `.git` is found: a reviewer whose working directory is a reports directory would then hide the reports from the test."""
    roots: List[str] = []
    if isinstance(cwd, str) and os.path.isabs(cwd):
        here = os.path.normpath(cwd)
        while True:
            if os.path.exists(os.path.join(here, ".git")):
                roots.append(here)
                break
            parent = os.path.dirname(here)
            if parent == here:
                break
            here = parent
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and os.path.isabs(env):
        roots.append(os.path.normpath(env))
    return sorted(set(roots), key=len, reverse=True)


def below_project(text: str, roots: Iterable[str]) -> str:
    """`text` with each project root, and the separator after it, taken out, so a path or a command is tested for what sits below the project."""
    for root in roots:
        if root and root != "/":
            text = text.replace(root + "/", "").replace(root, "")
    return text


# `KEIN_LANE_REPORT_TEST_PAUSE` holds a number of seconds the writer sleeps between writing its temporary file and linking it, so a check can force two filings to overlap. Unset, it does nothing.
TEST_PAUSE_VARIABLE = "KEIN_LANE_REPORT_TEST_PAUSE"
_FENCED_JSON = re.compile(r"```json[ \t]*\r?\n(.*?)\r?\n[ \t]*```", re.DOTALL)
_SUPERSEDED = ".superseded-"


def encode_component(name: str) -> str:
    """One path component for a name that may hold `/` or `:`, so a task id `api/auth` or a lane key `critic@claude:advisory` is a single file or directory name."""
    encoded = urllib.parse.quote(str(name), safe="@-._")
    # `.` and `..` would name the directory itself or its parent, outside the reports directory.
    return encoded.replace(".", "%2E") if encoded in (".", "..") else encoded


def reports_dir(run_dir: Path) -> Path:
    return Path(run_dir) / REPORTS_DIR


def report_path(round_dir: Path, name: str) -> Path:
    return Path(round_dir) / f"{encode_component(name)}.json"


def extract_report(text: str) -> Dict[str, Any]:
    """The report a lane wrote: the whole text is exactly one JSON object, or it holds exactly one fenced `json` block, which is how a Codex response arrives. Anything else is refused."""
    stripped = text.strip()
    if not stripped:
        raise ValueError("the report is empty: pass exactly one JSON object on stdin or with --file")
    blocks = _FENCED_JSON.findall(stripped)
    if len(blocks) > 1:
        raise ValueError(f"the input holds {len(blocks)} fenced json blocks: exactly one is expected")
    candidate = blocks[0] if blocks else stripped
    try:
        payload = json.loads(candidate)
    except ValueError as error:
        raise ValueError(f"the report is not JSON: {error}")
    if not isinstance(payload, dict):
        raise ValueError("the report must be exactly one JSON object")
    return payload


class ReportExists(ValueError):
    """The no-clobber write found the name taken."""


def write_new(path: Path, text: str) -> None:
    """Write `text` to `path` only if nothing is there: a temporary file in the same directory, linked to the final name, which fails when the name exists, so two filings for one name cannot both succeed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=str(path.parent), prefix=".filing-", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        pause = os.environ.get(TEST_PAUSE_VARIABLE)
        if pause:
            time.sleep(float(pause))
        try:
            os.link(temporary, str(path))
        except FileExistsError:
            raise ReportExists(f"a report is already filed at {path}; `reopen-lane` moves it aside when the lane is to be run again")
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def reopen(path: Path) -> Path:
    """Move the current report aside as `<name>.superseded-<k>.json`, k the next free integer. Consumers ignore superseded files."""
    path = Path(path)
    if not path.exists():
        raise ValueError(f"no report is filed at {path}")
    stem = path.name[: -len(".json")]
    k = 1
    while True:
        target = path.with_name(f"{stem}{_SUPERSEDED}{k}.json")
        if not target.exists():
            os.rename(str(path), str(target))
            return target
        k += 1


def current_reports(round_dir: Path) -> List[Path]:
    """The reports a round's directory holds now: every `.json` that is not a superseded file or a temporary one."""
    directory = Path(round_dir)
    if not directory.is_dir():
        return []
    return sorted(
        entry for entry in directory.iterdir()
        if entry.is_file() and entry.name.endswith(".json") and not entry.name.startswith(".") and _SUPERSEDED not in entry.name
    )
