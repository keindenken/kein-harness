#!/usr/bin/env python3
"""Refuse a subagent's attempt to start a worker of its own; leave the lead's session alone.

The lead holds the map of which worker owns which file, and a worker's own writer, reviewer or fan-out is invisible on it. A subagent has the spawn tool with no depth guard, and one has been seen invoking `/kein-legacy:execute` on its own task and putting its own work through review. A read-only lookup stays open, because a worker that must find something should not have to report back to ask.

Scope is `agent_id`, which a subagent's tool events carry and the lead's do not (measured for Agent and Skill calls on 2.1.283). `agent_type` is not enough: a main session started with `--agent` carries it too, and would lose all dispatch. What is refused:

- `Agent` or `Task` for any type but a lookup role. An omitted `subagent_type` is general-purpose, which writes.
- `Skill` for any kein skill not listed as non-dispatching, so a skill added later is refused until someone classifies it; `kein-dev bump-version` refuses to release while one is unclassified. A kein skill is `kein-legacy:<name>`, or a bare `<name>` that this plugin's `skills/` holds, since the hook sees the literal the model wrote. Every other skill passes: a role such as `designer` loads skills as reference, which is why `disallowedTools: Skill` in role frontmatter was never an option, and a skill that dispatches still has to go through `Agent` or `ocs`.
- `Workflow`, which fans out by definition.
- `ocs team`, `ocs ask`, `ocs cleanroom` and `ocs toss` in a Bash command, including inside `sh -c` and `eval`, which start a worker. `ocs toss` launches a whole session in a new worktree, and `toss.sh`, the script behind it and the `/kein-legacy:toss` skill, is refused by its basename for the same reason.

A Bash command the check above flags is still allowed when it is a plain read of those files, so a worker can `cat`, `grep` or `sed -n 1,80p` an `ocs` script to see what it does. The test is an allow-list and not a list of readers to trust, because three earlier attempts at the second shape each let real dispatch through: a list of what a reader must not do loses to the next form nobody listed, while a list of the only shapes that pass leaves an unforeseen form on the refusing side. A flagged command passes only when all of this holds, and any parse failure refuses:

- Its text has no `$`, backtick, parenthesis, brace, `<`, `>`, `*`, `?`, `[`, `^`, `~`, `#`, `&` outside `&&`, or control character other than tab and newline, so there is no substitution, subshell, redirection, heredoc, background job, `|&`, or glob (including zsh's extended globs) that could expand to an option such as a file named `--pre=sh`.
- Its separators are `|`, `||`, `&&`, `;` and newline, always bare: no backslash, no `;`, `|` or `&` inside a quote, because the lexer cannot tell a quoted one from a bare one and a split in the wrong place would give one command's options to another reader. A quote never spans a newline, and no command is empty.
- Every simple command starts with one of `cat head tail grep rg wc nl ls file stat sed`, spelled exactly: no `NAME=value` prefix, no path, no `command`, `env`, `xargs` or `sh` in front.
- A long option must be one of a fixed set of harmless ones, which leaves out `rg --pre`, `--pre-glob` and `--hostname-bin`, each of which runs a program. `file -C` writes a file and is refused.
- `sed` takes `-n` and nothing else starting with `-`, and its script is `Np` or `N,Mp`: `e`, `w` and `r` cannot appear.

`git show`, `git grep`, `awk`, `find`, `less` and `xargs` stay refused even when they only read; the Read and Grep tools cover them.

Not covered: `SendMessage` to a worker that already exists, which is also how siblings coordinate; whatever a worker on another vendor does, since no Claude hook runs there; and a worker starting an agent through another CLI (`claude -p`, `codex exec`, `orca`), which nothing in a worker's context suggests and which a measurement probe legitimately runs.

Exit 2 blocks the call and hands the reason to the model that made it.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys

LOOKUP_TYPES = {"Explore", "kein-legacy:document-specialist", "claude-code-guide"}
# Every kein skill is in exactly one of these; `check-spawn-guard` fails otherwise. Only the first is read at runtime.
NON_DISPATCHING_SKILLS = {"cancel", "deliberate", "instructions", "interview", "handoff", "onboard", "ping", "guide", "standing-prompt"}
DISPATCHING_SKILLS = {"execute", "ralplan", "plan", "fsd", "paralplan", "toss", "research", "diagnose", "generate-verify-skill", "review", "cleanroom"}
KEIN_SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills")


def _is_kein_skill(name: str) -> bool:
    return os.path.isfile(os.path.join(KEIN_SKILLS_DIR, name, "SKILL.md"))


SHELLS = {"sh", "bash", "zsh", "dash", "eval"}
# Not a here-string `<<<`, not a shift such as `$((1<<2))`: taking either for a heredoc would drop every later line from the scan.
HEREDOC = re.compile(r"(?<![<\d$(])<<-?(?!<)\s*(['\"]?)(\w+)\1")


def _without_heredoc_bodies(command: str) -> str:
    kept, terminator = [], None
    for line in command.split("\n"):
        if terminator is not None:
            if line.strip() == terminator:
                terminator = None
            continue
        kept.append(line)
        for match in HEREDOC.finditer(line):
            before = line[:match.start()]
            # Inside an open quote, `<<EOF` is text, not a heredoc.
            if before.count('"') % 2 == 0 and before.count("'") % 2 == 0:
                terminator = match.group(2)
                break
    return "\n".join(kept)


def _tokens(command: str, commenters: str = "#") -> list[str]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = commenters
    try:
        return list(lexer)
    except ValueError:
        return command.split()


def _ocs_dispatches(command: str, depth: int = 0) -> list[str]:
    # Any position counts, not only a command's first word: `for ... do`, `timeout 600`, `xargs -n1` and the rest of shell grammar all put `ocs` somewhere else, and a false refusal costs a worker one reworded call where a missed one costs the rule. A quoted string stays one token and a heredoc body is dropped, so prose that names the command mostly passes.
    text = _without_heredoc_bodies(command)
    hits = []
    if depth < 2:
        # A substitution inside double quotes is one token that still runs, `echo "$(ocs ask codex x)"`; inside single quotes it is text, so only double-quoted spans are read again.
        for span in re.findall(r'"([^"]*)"', text):
            if "$(" in span or "`" in span:
                hits += _ocs_dispatches(re.sub(r"[$`()]", " ", span), depth + 1)
    # Two readings, because the lexer and the shell disagree about `#` in both directions. With the comment character, `echo a#;ocs team x` loses everything after the `#`, which the shell runs; without it, `# don't` / `ocs ask x` / `# isn't` reads the apostrophes as a quote around the dispatch line, which the shell sees as two comments around a command. A hit in either reading counts.
    for commenters in ("#", ""):
        hits += _dispatches_in(_tokens(text, commenters), depth)
    return list(dict.fromkeys(hits))


def _dispatches_in(tokens: list[str], depth: int) -> list[str]:
    hits = []
    for i, token in enumerate(tokens):
        name = os.path.basename(token)
        if name in ("ocs-team", "ocs-ask", "ocs-cleanroom", "ocs-toss"):
            hits.append(name.replace("-", " "))
        elif name == "toss.sh":
            hits.append("toss.sh")
        elif name == "ocs" and i + 1 < len(tokens) and tokens[i + 1] in ("team", "ask", "cleanroom", "toss"):
            hits.append(f"ocs {tokens[i + 1]}")
        elif depth < 2 and name in SHELLS:
            # The command string of `eval`, or of `sh -c` found by a short-option cluster so `--norc` is not taken for it, is a command too.
            for j in range(i + 1, len(tokens)):
                if name == "eval" or (tokens[j].startswith("-") and not tokens[j].startswith("--") and "c" in tokens[j][1:]):
                    target = j if name == "eval" else j + 1
                    if target < len(tokens):
                        hits += _ocs_dispatches(tokens[target], depth + 1)
                    break
    return hits


READERS = {"cat", "head", "tail", "grep", "rg", "wc", "nl", "ls", "file", "stat", "sed"}
SEPARATORS = {"|", "||", "&&", ";"}
# Long options of the readers that only change what is read or how it is shown. `rg --pre`, `--pre-glob` and `--hostname-bin`, and `grep --exec`-like options in other builds, are not here.
SAFE_LONG = {
    "line-number", "ignore-case", "recursive", "count", "files-with-matches", "files-without-match", "fixed-strings", "no-filename", "with-filename",
    "word-regexp", "invert-match", "only-matching", "quiet", "silent", "context", "after-context", "before-context", "max-count", "include", "exclude",
    "exclude-dir", "glob", "type", "hidden", "no-ignore", "color", "colour", "lines", "bytes", "all", "almost-all", "human-readable", "heading", "no-heading",
}
SED_SCRIPT = re.compile(r"^[0-9]+(,[0-9]+)?p$")


def _only_reads(command: str) -> bool:
    # `*`, `?` and `[` too, and `^`, `~` and `#`, which zsh with `extendedglob` expands: the shell expands them before the reader starts, so a file named `--pre=sh` beside the script would turn `rg x * script` into a program run.
    if any(c in command for c in "$`(){}<>*?[^~#") or "&" in command.replace("&&", ""):
        return False
    if any((ord(c) < 32 and c not in "\t\n") or ord(c) == 127 for c in command):
        return False
    # The lexer returns a quoted or escaped `;` as the same token as a bare one, which would split a command in two here while the shell runs it as one, and the second half's options would then be read as another reader's. So no backslash, and no separator character inside a quote: every separator token below is then bare.
    if "\\" in command:
        return False
    quote = ""
    for c in command:
        if quote:
            if c == quote:
                quote = ""
            elif c in ";|&":
                return False
        elif c in "'\"":
            quote = c
    commands, current = [], []
    for line in command.split("\n"):
        if not line.strip():
            continue
        # A quote cannot span lines here, so an unterminated one is a parse failure and refuses. No comment character: text after `#` is read like any other.
        lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        lexer.commenters = ""
        try:
            tokens = list(lexer)
        except ValueError:
            return False
        for token in tokens:
            if token in SEPARATORS:
                commands.append(current)
                current = []
            elif all(c in ";|&" for c in token):
                return False
            else:
                current.append(token)
        commands.append(current)
        current = []
    # A trailing `;`, `|` or `&&` leaves an empty command, which refuses: a continued line is read by the shell as one command and cannot be checked here.
    return bool(commands) and all(_reads(argv) for argv in commands)


def _reads(argv: list[str]) -> bool:
    if not argv or argv[0] not in READERS:
        return False
    name, args = argv[0], argv[1:]
    for arg in args:
        if arg.startswith("--") and arg.split("=", 1)[0][2:] not in SAFE_LONG:
            return False
        if name == "file" and arg.startswith("-") and not arg.startswith("--") and "C" in arg:
            return False
    if name == "sed":
        dashed = [a for a in args if a.startswith("-") and len(a) > 1]
        plain = [a for a in args if not (a.startswith("-") and len(a) > 1)]
        return dashed == ["-n"] and bool(plain) and SED_SCRIPT.match(plain[0]) is not None
    return True


def refusal(tool: str, tool_input: dict) -> str | None:
    if tool in ("Agent", "Task"):
        kind = str(tool_input.get("subagent_type") or "general-purpose")
        # Compared without case: a live worker wrote `explore` for the built-in `Explore`.
        if kind.casefold() not in {t.casefold() for t in LOOKUP_TYPES}:
            return f"a {kind} subagent"
    elif tool == "Skill":
        name = str(tool_input.get("skill", "")).strip().lstrip("/").casefold()
        if name.startswith("kein-legacy:"):
            base = name[len("kein-legacy:"):]
        elif ":" not in name and _is_kein_skill(name):
            base = name
        else:
            return None
        if base not in NON_DISPATCHING_SKILLS:
            return f"the kein-legacy:{base} skill"
    elif tool == "Workflow":
        return "a workflow"
    elif tool == "Bash":
        command = str(tool_input.get("command", ""))
        hits = _ocs_dispatches(command)
        if hits and not _only_reads(command):
            return ", ".join(hits)
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict) or not payload.get("agent_id"):
        return 0
    tool_input = payload.get("tool_input")
    what = refusal(str(payload.get("tool_name", "")), tool_input if isinstance(tool_input, dict) else {})
    if what is None:
        return 0
    # The command text, not its purpose, is what the Bash check sees, so a worker that only meant to read or search those files is pointed at tools that never reach it.
    reading = " If you only meant to read or search those files or that text, the Read and Grep tools do that without Bash and are not refused." if payload.get("tool_name") == "Bash" else ""
    print(
        f"Refused: you are a worker, and starting {what} would put a writer, reviewer or fan-out outside the lead's map of who owns what. "
        f"Do the work yourself, or stop and report what you would have dispatched and why. "
        f"A read-only lookup is fine: {', '.join(sorted(LOOKUP_TYPES))}.{reading}",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
