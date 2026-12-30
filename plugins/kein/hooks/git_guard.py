#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stop subagents from running git commands that change this repository's state. The lead's commands are not checked.

A guard against mistakes, not against getting around it. Commands aimed at another repository, text inside quotes or heredocs, and commands whose target folder cannot be known pass. `KEIN_GIT_GUARD=off` turns the check off.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

# Makes commits, moves or deletes existing branches and tags, discards changes, or affects other worktrees and remotes. A new name via `branch` or `tag` loses nothing, so it passes. `checkout -b` and `switch -c` are refused: they change the branch of a shared worktree. `add`, `rm`, `mv`, `apply` change only files and the index, like editing one's own files, so they pass.
DENY = {"commit", "merge", "rebase", "cherry-pick", "revert", "am", "pull", "push", "checkout", "switch", "restore", "reset", "clean", "stash", "worktree", "update-ref", "filter-branch"}
REFS = {"branch": re.compile(r"-[dDmMcCf]\w*|--(delete|move|copy|force)"), "tag": re.compile(r"-[df]\w*|--(delete|force)")}  # listing passes
READ = {("stash", "list"), ("stash", "show"), ("worktree", "list")}
WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
WRAPPERS = {"sudo", "env", "command", "time", "nohup", "exec", "then", "do", "else", "if", "!", "{"}


def commands(text):
    """Split a shell command into token lists of simple commands."""
    text = re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?^\s*\2\s*$", r"\3", text, flags=re.S | re.M)
    text = text.replace("\\\n", " ")
    try:
        yield from split(text)
    except ValueError:  # an unmatched quote, such as an apostrophe in a comment
        for line in text.split("\n"):
            try:
                yield from split(line)
            except ValueError:
                continue


def split(text):
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|()\n")
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    found, current = [], []
    for token in lexer:
        if token and set(token) <= set(";&|()\n"):
            found.append(current)
            current = []
        else:
            current.append(token)
    return found + [current]


def common(folder):
    """Shared git folder of the folder's repository. A folder that does not exist yet may be a repository the command creates, so it is not judged."""
    folder = Path(folder)
    if not folder.is_dir():
        return None
    done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    return (folder / done.stdout.strip()).resolve() if done.returncode == 0 else None


def refused(text, cwd, ours):
    """First git command to refuse and its repository's shared git folder, or None. `ours` says whether a repository is this project's."""
    where = Path(cwd)
    for words in commands(text):
        while words and (words[0] in WRAPPERS or re.match(r"\w+=", words[0])):
            words = words[1:]
        if not words:
            continue
        name = os.path.basename(words[0])
        if name == "cd":
            where = moved(where, words[1] if len(words) > 1 else "~")
        elif name in ("sh", "bash", "zsh") and "-c" in words[:-1]:
            inner = refused(words[words.index("-c") + 1], where, ours) if where else None
            if inner:
                return inner
        elif name == "git":
            target, rest = where, words[1:]
            while rest and rest[0].startswith("-"):
                if rest[0] == "-C" and len(rest) > 1:
                    target = moved(target, rest[1])
                rest = rest[2:] if rest[0] in WITH_VALUE else rest[1:]
            dry = rest and rest[0] == "clean" and any(re.fullmatch(r"-\w*n\w*|--dry-run", w) for w in rest[1:])
            denied = rest and not dry and (rest[0] in DENY and tuple(rest[:2]) not in READ or rest[0] in REFS and any(REFS[rest[0]].fullmatch(w) for w in rest[1:]))
            if denied and target:
                store = common(target)
                if store and ours(store):
                    return rest[0], store
    return None


def moved(where, path):
    path = os.path.expanduser(os.path.expandvars(path))
    if "$" in path or "`" in path or path == "-":
        return None
    return Path(path) if os.path.isabs(path) else where and where / path


def main():
    event = json.load(sys.stdin)
    text = (event.get("tool_input") or {}).get("command") or ""
    if not event.get("agent_id") or "git" not in text or os.environ.get("KEIN_GIT_GUARD") == "off":
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event["cwd"]).resolve()
    project = common(root)
    # A session started in a parent folder of several repositories treats all below it as the project.
    found = refused(text, event["cwd"], lambda store: store == project if project else root in store.parents)
    if not found:
        return 0
    name, store = found
    try:
        (store / "kein").mkdir(exist_ok=True)
        with open(store / "kein" / "refusals.jsonl", "a", encoding="utf-8") as log:
            log.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rule": "git", "detail": text[:300]}, ensure_ascii=False) + "\n")
    except OSError:
        pass
    print(f"Blocked by the kein hook. `git {name}` can erase or mix up other work, so subagents do not run it. If it is needed, put the command to run in your final report. If subagents in this repository must commit, the user can turn this off with `KEIN_GIT_GUARD=off`.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
