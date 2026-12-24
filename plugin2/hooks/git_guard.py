#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서브에이전트가 이 저장소의 상태를 바꾸는 git 명령을 실행하지 못하게 한다. lead의 명령은 확인하지 않는다.

실수를 막는 장치이고 우회를 막는 장치가 아니다. 다른 저장소를 대상으로 한 명령, 따옴표나 heredoc 안의 글자, 대상 폴더를 알 수 없는 명령은 통과시킨다. `KEIN_GIT_GUARD=off`이면 확인하지 않는다.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

# 커밋을 만드는 것, 이미 있는 브랜치와 태그를 옮기거나 지우는 것, 변경을 버리는 것, 다른 작업 트리와 원격에 영향을 주는 것. `branch`와 `tag`로 새 이름을 만드는 것은 잃을 것이 없어 막지 않는다. `checkout -b`와 `switch -c`는 함께 쓰는 작업 트리의 브랜치를 바꾸므로 막는다. 파일과 인덱스만 바꾸는 `add`, `rm`, `mv`, `apply`는 맡은 파일을 고치는 일과 같아 막지 않는다.
DENY = {"commit", "merge", "rebase", "cherry-pick", "revert", "am", "pull", "push", "checkout", "switch", "restore", "reset", "clean", "stash", "worktree", "update-ref", "filter-branch"}
REFS = {"branch": re.compile(r"-[dDmMcCf]\w*|--(delete|move|copy|force)"), "tag": re.compile(r"-[df]\w*|--(delete|force)")}  # 목록을 보는 것은 막지 않는다
READ = {("stash", "list"), ("stash", "show"), ("worktree", "list")}
WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
WRAPPERS = {"sudo", "env", "command", "time", "nohup", "exec", "then", "do", "else", "if", "!", "{"}


def commands(text):
    """셸 명령을 단순 명령의 토큰 목록으로 나눈다."""
    text = re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?^\s*\2\s*$", r"\3", text, flags=re.S | re.M)
    text = text.replace("\\\n", " ")
    try:
        yield from split(text)
    except ValueError:  # 주석의 아포스트로피처럼 짝이 맞지 않는 따옴표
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
    """폴더가 속한 저장소의 공용 git 폴더. 아직 없는 폴더는 그 명령이 새로 만드는 저장소일 수 있어 판단하지 않는다."""
    folder = Path(folder)
    if not folder.is_dir():
        return None
    done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    return (folder / done.stdout.strip()).resolve() if done.returncode == 0 else None


def refused(text, cwd, ours):
    """막아야 할 첫 git 명령의 이름과 그 저장소의 공용 git 폴더, 없으면 None. `ours`는 이 프로젝트의 저장소인지 판단한다."""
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
    # 저장소 여러 개를 담은 상위 폴더에서 시작한 세션은 그 아래의 모든 저장소를 프로젝트로 본다.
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
    print(f"kein-beta의 훅이 막았다. `git {name}`은 다른 작업을 지우거나 섞을 수 있어 서브에이전트는 실행하지 않는다. 필요하면 실행할 명령을 최종 보고에 적는다. 이 저장소에서 서브에이전트가 커밋까지 해야 하면 사용자가 `KEIN_GIT_GUARD=off`로 끌 수 있다.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
