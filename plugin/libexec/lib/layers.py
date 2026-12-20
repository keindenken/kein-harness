#!/usr/bin/env python3
"""The user's and the project's prompt layers for a role, read one way for every reader.

Two readers hand these layers in: `hooks/prompt-layers.py` appends them to a Claude session and its subagents, and `lib/agent-layers.sh` runs this file for the workers `ocs ask` and `ocs team` start under another vendor. Both go through here so a rule about which files count, in what order, and what a malformed one costs is written once. A second parser in shell would be the drift this module exists to prevent.

Files, per directory. The directories are the user's `~/.agents/kein/prompts` and then the project's `<project>/.agents/kein/prompts`, the project resolved in `ocs state-dir`'s order (`KEIN_STATE_ROOT`, `CLAUDE_PROJECT_DIR`, then git from the caller's cwd) minus its config-home fallback. In each directory `<role>.md` comes first and every `<role>.*.md` follows in byte order of the file name, so `lead.a.local.md` sorts before `lead.b.md`. The `.local.md` ending is only a convention that lets a project's `.gitignore` keep a private file out; the reader treats it like any other. A directory that does not exist, and a file that is empty or holds nothing but whitespace after its block, hand nothing in and say nothing. When the project is the home directory a file is read once.

Frontmatter. A file may open with a block between two lines that are exactly `---`. A leading UTF-8 BOM is ignored, and the file is read with universal newlines, so a CRLF file matches line by line like an LF one and its body arrives with LF endings. Each line inside is blank, which is ignored, or `key: value` with a key of `[A-Za-z0-9_-]+`; whitespace around the key and the value is trimmed. The block and the one newline after it are stripped before the file is handed in, so no `key: value` line ever reaches a session. The registry is KNOWN_KEYS: `disable-in-toss`, a bool written `true` or `false` in any case. A file whose block is unclosed, has a line that is not `key: value`, repeats a key, names a key the registry does not hold, or gives a value its type refuses is skipped as a whole, and the rest still arrive: a typo is reported rather than applied silently. An unreadable file is reported the same way, and so is a directory that cannot be listed. A file that starts with a `---` Markdown rule and no closing line is therefore skipped with a notice: only a first line of exactly `---` opens a block.

Notices come back as plain sentences. The hook prefixes `kein: ` and puts them in `systemMessage`; the command line prefixes `ocs: ` and prints them on stderr. Each handed-in file arrives under a comment naming its path, `<!-- kein <role> layer: <path> -->`, so the reader can find the file it came from.

Command line: `layers.py <role> [--vendor]` prints the layers as the hook appends them, as UTF-8 whatever the locale, and exits 0 whenever it ran, whatever it had to skip. `--vendor` marks a worker that `ocs` started for another vendor, which is never itself a tossed session; nothing reads it yet.

Runs under `/usr/bin/python3` 3.9: no `match`, and annotations are never evaluated.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

# The registry of frontmatter keys. A key outside it skips its file, so a typo never silently turns a layer on everywhere.
KNOWN_KEYS = {"disable-in-toss": bool}

_LINE = re.compile(r"\s*([A-Za-z0-9_-]+)\s*:(.*)")


class FrontmatterError(ValueError):
    """A layer file whose block cannot be trusted; the message says why in a clause."""


def project_root(cwd: str) -> Path | None:
    for var in ("KEIN_STATE_ROOT", "CLAUDE_PROJECT_DIR"):
        if os.environ.get(var):
            return Path(os.environ[var])
    try:
        out = subprocess.run(["git", "-C", cwd or ".", "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None


def _convert(key: str, value: str):
    kind = KNOWN_KEYS[key]
    if kind is bool:
        lowered = value.lower()
        if lowered in ("true", "false"):
            return lowered == "true"
        raise FrontmatterError(f"{key} takes true or false, not '{value}'")
    raise FrontmatterError(f"{key} has no value type")  # pragma: no cover


def parse(text: str) -> tuple[dict, str]:
    """Split a file into its frontmatter and its body. Raises FrontmatterError on a block that cannot be trusted."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.split("\n")
    if lines[0] != "---":
        return {}, text
    meta: dict = {}
    for index in range(1, len(lines)):
        raw = lines[index]
        if raw == "---":
            return meta, "\n".join(lines[index + 1:])
        if not raw.strip():
            continue
        match = _LINE.fullmatch(raw)
        if not match:
            raise FrontmatterError(f"frontmatter line {index + 1} is not 'key: value'")
        key, value = match.group(1), match.group(2).strip()
        if key in meta:
            raise FrontmatterError(f"frontmatter key '{key}' appears twice")
        if key not in KNOWN_KEYS:
            raise FrontmatterError(f"frontmatter key '{key}' is unknown (known: {', '.join(sorted(KNOWN_KEYS))})")
        meta[key] = _convert(key, value)
    raise FrontmatterError("frontmatter block is not closed by a '---' line")


def _directory_files(directory: Path, role: str, notices: list[str]) -> list[Path]:
    """`<role>.md`, then `<role>.*.md` by name in byte order, for the files that exist."""
    first = directory / f"{role}.md"
    found: list[Path] = []
    try:
        first.stat()
        found.append(first)
    except (FileNotFoundError, NotADirectoryError):
        pass
    except (OSError, RuntimeError, ValueError) as exc:
        # The path cannot be reached at all, so its siblings cannot either, and one notice covers the directory.
        notices.append(f"{role} layer {first} is unreadable ({getattr(exc, 'strerror', None) or exc}); skipped.")
        return []
    try:
        names = os.listdir(directory)
    except (FileNotFoundError, NotADirectoryError):
        return found
    except (OSError, RuntimeError, ValueError) as exc:
        notices.append(f"{role} layer directory {directory} is unreadable ({getattr(exc, 'strerror', None) or exc}); skipped.")
        return found
    prefix = f"{role}."
    extras = [n for n in names if n.startswith(prefix) and n.endswith(".md") and len(n) > len(prefix) + len(".md")]
    extras.sort(key=lambda n: n.encode("utf-8", "surrogateescape"))
    return found + [directory / n for n in extras]


def collect(role: str, cwd: str = "") -> tuple[list[str], list[str]]:
    """The layers for `role` as comment-headed texts, and the notices for every file that was skipped."""
    layer_dir = Path(".agents") / "kein" / "prompts"
    texts: list[str] = []
    notices: list[str] = []
    seen: set = set()
    root = project_root(cwd)
    for directory in [Path.home() / layer_dir] + ([root / layer_dir] if root else []):
        for path in _directory_files(directory, role, notices):
            # Everything that touches the file sits inside the try: a layer is hand-written, and no fault in one may cost the core or another layer.
            try:
                # A project rooted at the home directory would otherwise hand the user layer in twice.
                key = path.resolve()
                if key in seen:
                    continue
                seen.add(key)
                text = path.read_text(encoding="utf-8")
                # An empty layer, such as the one onboarding creates, hands nothing in, not even its path comment.
                if not text.strip():
                    continue
                try:
                    _meta, body = parse(text)
                except FrontmatterError as exc:
                    notices.append(f"{role} layer {path} is skipped: {exc}.")
                    continue
                if not body.strip():
                    continue
                texts.append(f"<!-- kein {role} layer: {path} -->\n{body}")
            except (FileNotFoundError, NotADirectoryError):
                continue
            except (OSError, RuntimeError, ValueError) as exc:
                notices.append(f"{role} layer {path} is unreadable ({getattr(exc, 'strerror', None) or exc}); skipped.")
    return texts, notices


def main(argv: list[str]) -> int:
    args = [a for a in argv if a != "--vendor"]
    if len(args) != 1 or args[0].startswith("-") or len(argv) - len(args) > 1:
        print("usage: layers.py <role> [--vendor]", file=sys.stderr)
        return 2
    texts, notices = collect(args[0])
    for notice in notices:
        print(f"ocs: {notice}", file=sys.stderr)
    # Bytes, not the locale's encoding: a layer is UTF-8 whatever LC_ALL says, and a worker must not lose every layer to one non-ASCII character.
    out = sys.stdout.buffer
    for text in texts:
        out.write((text if text.endswith("\n") else text + "\n").encode("utf-8", "surrogateescape"))
        out.write(b"\n")
    out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
