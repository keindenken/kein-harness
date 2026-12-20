#!/usr/bin/env python3
"""The user's and the project's prompt layers for a role, read one way for every reader.

Two readers hand these layers in: `hooks/prompt-layers.py` appends them to a Claude session and its subagents, and `lib/agent-layers.sh` runs this file for the workers `ocs ask` and `ocs team` start under another vendor. Both go through here so a rule about which files count, in what order, and what a malformed one costs is written once. A second parser in shell would be the drift this module exists to prevent.

Files, per directory. The directories are the user's `~/.agents/kein/prompts` and then the project's `<project>/.agents/kein/prompts`, the project resolved in `ocs state-dir`'s order (`KEIN_STATE_ROOT`, `CLAUDE_PROJECT_DIR`, then git from the caller's cwd) minus its config-home fallback. In each directory `<role>.md` comes first and every `<role>.*.md` follows in byte order of the file name, so `lead.a.local.md` sorts before `lead.b.md`. The `.local.md` ending is only a convention that lets a project's `.gitignore` keep a private file out; the reader treats it like any other. A directory that does not exist, and a file that is empty or holds nothing but whitespace after its block, hand nothing in and say nothing. When the project is the home directory a file is read once.

Frontmatter. A file may open with a block between two lines that are exactly `---`. A leading UTF-8 BOM is ignored, and the file is read with universal newlines, so a CRLF file matches line by line like an LF one and its body arrives with LF endings. Each line inside is blank, which is ignored, or `key: value` with a key of `[A-Za-z0-9_-]+`; whitespace around the key and the value is trimmed. The block and the one newline after it are stripped before the file is handed in, so no `key: value` line ever reaches a session. The registry is KNOWN_KEYS: `disable-in-toss`, a bool written `true` or `false` in any case. A file whose block is unclosed, has a line that is not `key: value`, repeats a key, names a key the registry does not hold, or gives a value its type refuses is skipped as a whole, and the rest still arrive: a typo is reported rather than applied silently. An unreadable file is reported the same way, and so is a directory that cannot be listed. A file that starts with a `---` Markdown rule and no closing line is therefore skipped with a notice: only a first line of exactly `---` opens a block.

Notices come back as plain sentences. The hook prefixes `kein: ` and puts them in `systemMessage`; the command line prefixes `ocs: ` and prints them on stderr. Each handed-in file arrives under a comment naming its path, `<!-- kein <role> layer: <path> -->`, so the reader can find the file it came from.

Tossed sessions. `disable-in-toss: true` in a layer's block drops that layer from a session `/kein:toss` started, and in its place the session gets `<!-- kein <role> layer skipped in tossed session: <path> -->`, so a transcript shows that recognition happened. A session counts as tossed through records under `<root>/.agents/kein/runs/toss/`, `<root>` the project root as above; the directory sits outside every fingerprint. There are three kinds, each one UTF-8 JSON object on one line (`at` an integer of epoch seconds, `session` a string; a record dated more than 120 seconds ahead of the clock is not young either), written whole to `.tmp-<nonce>` in the same directory and then published by a hard link (an exclusive create) or a rename (a replacement), so a reader never sees half a record:

- a pending claim `pending-<nonce>`, `{at}`, written by `toss.sh` just before it launches, and only when it created the worktree, since no owner session can be in a worktree toss itself created;
- a handle marker `<ORCA_TERMINAL_HANDLE>`, `{at, session}`, written by `toss.sh` from the launch result with `session` empty, which the first hook that recognises its session binds to that session's id;
- a session alias `session-<session_id>`, `{at}`, written by the hook, so a session counts as tossed again when Orca wakes its hibernated pane under a new handle with the same session id.

The lead hook decides from its handle `h`, session id `s` and `source`, the first row that matches winning:

1. alias `s` exists: tossed; marker `h` is bound to `s`, replacing any other.
2. marker `h` is bound to `s`: tossed; alias `s` is written if missing.
3. marker `h` is unbound, younger than 120 seconds, `source` is `startup`: tossed; the marker is bound to `s` and alias `s` written.
4. marker `h` is unbound, `source` is `clear` or `compact`: tossed; bound, alias written.
5. marker `h` is bound to another session, `source` is `clear` or `compact`: tossed; alias `s` written.
6. marker `h` in any other case with `source` `startup` or `resume`: not tossed; the marker is removed. That is how the owner's own session, a fresh `claude` after the tossed one exited or a `/resume` back to an owner conversation in the same pane, stops inheriting the toss, and with the marker gone a later `/clear` there is not tossed either.
7. no marker `h`, a claim younger than 120 seconds, `source` `startup`: tossed; the claim is taken by unlinking it (only one unlink can succeed; an unlink that fails for another reason than the claim being gone gives a notice and the session still counts as tossed), then marker `h` is bound to `s` and alias `s` written.
8. otherwise: not tossed, nothing written.

The marker is read first and the claims after; when the table falls to row 8, or the unlink loses the race to `toss.sh` (which writes the marker before it removes the claim), the marker is read once more and the table applied again. A subagent's hook only reads: it counts as tossed when its `session_id` has an alias, or marker `h` exists and is unbound or bound to its session; it never takes a claim. `--vendor` workers are never tossed, and a lead hook input without a usable `session_id` is never tossed, since there is nothing to bind or alias.

Every record write and removal is best effort. A failure becomes one notice and changes neither the result in the table nor any layer; a record that is not a regular file, is empty, is not a JSON object or lacks a field of the right type counts as absent, with one notice naming it. `ORCA_TERMINAL_HANDLE` and the session id name a file only when they match `[A-Za-z0-9_-]+` and do not begin with `pending-` or `session-`; otherwise that key is absent. Aliases are never deleted, so one small file per tossed session accumulates under `runs/toss/` until it is removed by hand. Residuals: a session launched under `--here`, `--in` or `--then` (no claim) whose first SessionStart ran before its marker leaves the marker unbound, so if it exits and the owner starts a fresh `claude` in that pane within 120 seconds of the marker's write, the owner's session counts as tossed; a `/clear` or compaction in a resumed tossed session counts as tossed, in the owner's own pane too until the next owner session there; when removing a marker fails, a later `/clear` or compaction in that pane is tossed until it is removed; and an unbound marker that no lead hook clears, because its removal failed, `KEIN_LEAD_PROMPT=none` keeps the lead hook from running, or the hook could not load this module, makes the owner's own subagents in that pane count as tossed whatever the marker's age, since the subagent hook only reads.

Command line: `layers.py <role> [--vendor]` prints the layers as the hook appends them, as UTF-8 whatever the locale, and exits 0 whenever it ran, whatever it had to skip. `--vendor` marks a worker that `ocs` started for another vendor, which is never itself a tossed session and writes no record.

Runs under `/usr/bin/python3` 3.9: no `match`, and annotations are never evaluated.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import stat
import subprocess
import sys
import time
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


BOUND = 120  # seconds a pending claim or an unbound marker can still name a session that has not started yet
_NAME = re.compile(r"[A-Za-z0-9_-]+")


def _plain(value) -> str | None:
    """A handle or session id that is safe as a file name, else None. The prefixes belong to the other record kinds."""
    if not isinstance(value, str) or not _NAME.fullmatch(value) or value.startswith(("pending-", "session-")):
        return None
    return value


def list_claims(directory: Path) -> list[Path]:
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    return sorted(directory / n for n in names if n.startswith("pending-"))


def take_claim(path: Path) -> bool:
    """Only one unlink can succeed, which is what makes a claim belong to one session. False means it was already gone, another session or `toss.sh` got there first; any other failure raises OSError."""
    try:
        os.unlink(path)
        return True
    except FileNotFoundError:
        return False


def _young(at: int, now: int) -> bool:
    """Younger than the bound. A record dated further ahead than the bound after a clock step is not young either."""
    return -BOUND < now - at < BOUND


class Records:
    """The toss records of one project, `<root>/.agents/kein/runs/toss/`. Every failure is a notice, never an exception."""

    def __init__(self, root: Path, notices: list[str]):
        self.dir = root / ".agents" / "kein" / "runs" / "toss"
        self.notices = notices
        self.write_failed = False
        self.reported: set = set()

    def _report(self, path: Path, text: str) -> None:
        # A record is read again when the table is applied twice, and a bad one is named once.
        if path not in self.reported:
            self.reported.add(path)
            self.notices.append(text)

    def read(self, name: str, fields: dict) -> dict | None:
        path = self.dir / name
        try:
            mode = os.lstat(path).st_mode
        except (FileNotFoundError, NotADirectoryError):
            return None
        except OSError as exc:
            self._report(path, f"toss record {path} is unreadable ({getattr(exc, 'strerror', None) or exc}); treated as absent.")
            return None
        try:
            if not stat.S_ISREG(mode):
                raise ValueError("not a regular file")
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or any(not isinstance(data.get(k), t) or isinstance(data.get(k), bool) for k, t in fields.items()):
                raise ValueError("not a JSON object with " + ", ".join(fields))
        except (OSError, ValueError) as exc:
            self._report(path, f"toss record {path} is not valid ({exc}); treated as absent.")
            return None
        return data

    def marker(self, handle: str | None) -> dict | None:
        return self.read(handle, {"at": int, "session": str}) if handle else None

    def alias(self, session: str | None) -> dict | None:
        return self.read(f"session-{session}", {"at": int}) if session else None

    def write(self, name: str, record: dict, exclusive: bool) -> bool:
        """Publish a whole record: a hard link of a temp file fails when the name exists, a rename replaces it."""
        if self.write_failed:
            return False
        final = self.dir / name
        tmp = self.dir / f".tmp-{secrets.token_hex(6)}"
        try:
            os.makedirs(self.dir, exist_ok=True)
            tmp.write_text(json.dumps(record) + "\n", encoding="utf-8")
            if exclusive:
                os.link(tmp, final)
            else:
                os.replace(tmp, final)
            return True
        except FileExistsError:
            return False
        except OSError as exc:
            self.write_failed = True
            self.notices.append(f"toss record {final} could not be written ({getattr(exc, 'strerror', None) or exc}); recognition goes on without it.")
            return False
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass

    def remove(self, name: str) -> None:
        try:
            os.unlink(self.dir / name)
        except FileNotFoundError:
            pass
        except OSError as exc:
            self.notices.append(f"toss record {self.dir / name} could not be removed ({getattr(exc, 'strerror', None) or exc}).")

    def bind(self, handle: str | None, session: str | None, now: int) -> None:
        if handle and session:
            self.write(handle, {"at": now, "session": session}, exclusive=False)

    def note_alias(self, session: str | None, now: int) -> None:
        if session:
            self.write(f"session-{session}", {"at": now}, exclusive=True)


def lead_is_tossed(records: Records, handle: str | None, session: str | None, source: str, now: int) -> bool:
    """The table in this module's docstring, for a SessionStart; it writes what the table says to write."""
    if session is None:
        # Nothing to bind a marker to or name an alias for, and a hook input always carries one: not tossed is the side the owner's own session is safe on.
        return False
    alias = records.alias(session)
    for attempt in (0, 1):
        marker = records.marker(handle)
        if alias is not None:
            if marker is None or marker["session"] != session:
                records.bind(handle, session, now)
            return True
        if marker is not None:
            bound = marker["session"]
            if session and bound == session:
                records.note_alias(session, now)
                return True
            if bound == "" and (source == "startup" and _young(marker["at"], now) or source in ("clear", "compact")):
                records.bind(handle, session, now)
                records.note_alias(session, now)
                return True
            if bound not in ("", session) and source in ("clear", "compact"):
                records.note_alias(session, now)
                return True
            if source in ("startup", "resume"):
                records.remove(handle)
            return False
        if handle and source == "startup":
            for claim in list_claims(records.dir):
                record = records.read(claim.name, {"at": int})
                if record is None or not _young(record["at"], now):
                    continue
                try:
                    taken = take_claim(claim)
                except OSError as exc:
                    # A failed write does not change the table's result: the claim row matched, so the session is tossed, and the notice says the claim stays.
                    records.notices.append(f"toss claim {claim} could not be taken ({getattr(exc, 'strerror', None) or exc}); the session counts as tossed all the same.")
                    taken = True
                if taken:
                    records.bind(handle, session, now)
                    records.note_alias(session, now)
                    return True
                break
        # Nothing matched: `toss.sh` writes the marker before it removes the claim, so one more read of the marker settles a race with it.
    return False


def worker_is_tossed(records: Records, handle: str | None, session: str | None) -> bool:
    """A subagent belongs to its session, so it is tossed when its session is. It only reads."""
    if records.alias(session) is not None:
        return True
    marker = records.marker(handle)
    return marker is not None and marker["session"] in ("", session or "\0")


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


def collect(role: str, cwd: str = "", session_id: str = "", source: str = "", vendor: bool = False) -> tuple[list[str], list[str]]:
    """The layers for `role` as comment-headed texts, and the notices for every file that was skipped."""
    layer_dir = Path(".agents") / "kein" / "prompts"
    texts: list[str] = []
    notices: list[str] = []
    seen: set = set()
    root = project_root(cwd)
    tossed: list = []

    def is_tossed() -> bool:
        # Decided once. A lead decides at once, whether or not a layer asks, because the decision writes what a later hook needs; a worker decides when a layer asks.
        if not tossed:
            result = False
            if root is not None and not vendor:
                try:
                    records = Records(root, notices)
                    handle, session = _plain(os.environ.get("ORCA_TERMINAL_HANDLE")), _plain(session_id)
                    if role == "lead":
                        result = lead_is_tossed(records, handle, session, source, int(time.time()))
                    else:
                        result = worker_is_tossed(records, handle, session)
                except Exception as exc:
                    notices.append(f"toss recognition failed ({type(exc).__name__}: {exc}); this session is treated as not tossed.")
            tossed.append(result)
        return tossed[0]

    if role == "lead":
        is_tossed()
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
                    meta, body = parse(text)
                except FrontmatterError as exc:
                    notices.append(f"{role} layer {path} is skipped: {exc}.")
                    continue
                if not body.strip():
                    continue
                if meta.get("disable-in-toss") and is_tossed():
                    texts.append(f"<!-- kein {role} layer skipped in tossed session: {path} -->")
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
    texts, notices = collect(args[0], vendor="--vendor" in argv)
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
