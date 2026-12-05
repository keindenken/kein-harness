"""The directory a review lane's filed report lives in, and the tests that say whether a path or a shell word names it.

The writers in the ralplan and execute state scripts and the lane guard hook take the directory name from here, so the hook and the writers cannot drift apart.
Nothing here writes or reads a state file.
"""
from __future__ import annotations

import os
import re
from typing import Iterable, List, Optional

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
