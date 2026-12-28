#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""세션이 시작된 방법에 맞는 프롬프트를 주입한다.

`kein open`으로 띄운 세션은 member, 나머지 세션은 lead, 서브에이전트는 subagent의 프롬프트를 받는다. 플러그인의 `prompts/<종류>.md` 뒤에, 오너의 `~/.agents/kein/prompts/`와 프로젝트의 `.agents/kein/prompts/`에서 머리말의 `for`가 이 세션을 가리키는 파일을 이어 붙인다. 팀원은 그 뒤에 역할 파일의 본문을 받는다.
`SessionStart`는 재개, `/clear`, compaction 뒤에도 실행되므로 지침은 요약에 의존하지 않는다. 요약에서 빠질 수 있는 하던 일은 기록에서 찾아 함께 알린다.
출력을 스크립트가 읽는 `claude -p` 세션에는 주입하지 않는다. 시험할 때는 `KEIN_PROMPTS=1`로 주입한다.
"""
import json
import os
import sys
import time
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN / "lib"))
import legacy
import members


def layers(targets, root, problems):
    for base in (Path.home(), root):
        for path, audience, body in members.prompts(base):
            if isinstance(body, ValueError):
                problems.append(str(body))
            elif body and targets & set(audience):
                yield path, f"<!-- 지침: {path} -->\n{body}"


def bare(member):
    """역할의 설정 없이 재개된 세션인지."""
    return os.environ.get("KEIN_MEMBER") != member["name"] and not member.get("plain")


def member_parts(member, again, problems):
    path, body = Path(member["role_file"]), member["body"]
    try:
        body = members.read_role(path)["body"] if path.is_file() else body
    except ValueError as error:  # 역할 파일을 고치는 중이어도 띄울 때의 지침은 유지한다
        problems.append(f"{error} 띄울 때의 역할 지침을 사용합니다.")
    if body:
        yield f"# 역할: {member['role']}\n\n{body}"
    facts = [f"이 세션의 이름은 `{member['name']}`이다. 작업 트리는 `{member['root']}`다."]
    if member["write"]:
        facts.append(f"파일은 {', '.join(member['write'])} 안에서만 수정한다. 읽기는 저장소 전체에서 할 수 있다.")
    lead = member.get("lead")
    if lead:
        facts.append(f"이 세션을 띄운 lead는 `{lead['name']}`이다." + (f" `SendMessage`가 실패하면 `orca orchestration send --to {lead['terminal']} --subject <한 줄> --body <내용>`으로 남긴다." if lead.get("terminal") else ""))
    else:
        facts.append("보고할 lead가 없다. 결과는 이 대화에서 사용자에게 보고한다.")
    if again and member["task"]:
        facts.append(f"처음 띄울 때 받은 할 일이다. 이 대화에 진행한 기록이 없어도 이미 끝났을 수 있으므로, 다시 시작하기 전에 git과 사용자에게 확인한다.\n\n{member['task']}")
    yield "\n\n".join(facts)
    if bare(member):
        yield f"이 세션은 방금 역할의 설정 없이 재개되어 역할의 MCP와 스킬이 빠져 있다. 사용자에게 먼저 알리고, 설정을 갖춰 다시 열지 묻는다. 다시 열면 이 탭이 닫히고 새 탭에서 같은 대화가 이어진다. 동의하면 이 세션에서 `kein open --resume {member['name']}`을 실행하고 출력된 대로 한다. 동의하기 전에는 실행하지 않는다."


def lead_parts(root, folder, session, source):
    found = []
    for name, path in members.roles(root).items():
        try:
            found.append(f"- `{name}`: {members.read_role(path).get('description', '')}")
        except ValueError as error:
            found.append(f"- `{name}`: 읽을 수 없다. {error}")
    if found:
        yield "이 저장소의 역할:\n" + "\n".join(found)
    tab, mine = os.environ.get("ORCA_TERMINAL_HANDLE"), []
    for m in members.load(folder):
        lead = m.get("lead") or {}
        # `/clear`는 lead의 세션 ID를, 재개는 탭을 바꾼다. 남은 하나로 찾아 둘 다 최신으로 기록한다.
        if lead.get("session") == session or (source in ("clear", "fork") and tab and lead.get("terminal") == tab):
            now = {**lead, "session": session, "terminal": tab or lead.get("terminal")}
            if now != lead:
                m = members.update(folder, m["name"], lead=now)
            mine.append(m)
    if source != "startup" and mine:
        yield "이 세션이 띄운 팀원:\n" + "\n".join(f"- `{m['name']}` ({m['role']}): {m['task'].splitlines()[0][:120] if m['task'] else '할 일 없이 띄움'}" for m in mine)


def recent_work(root, folder):
    """이 작업 트리에서 하루 안에 기록한 작업의 이름."""
    for path in sorted(folder.parent.glob("*.jsonl"), key=lambda p: -p.stat().st_mtime) if folder else ():
        with open(path, encoding="utf-8") as lines:
            first = json.loads(lines.readline() or "{}")
        if first.get("kind") == "start" and first["worktree"] == str(root) and time.time() - path.stat().st_mtime < 86400:
            return first["name"]
    return None


def main():
    kind = sys.argv[1]
    entry = os.environ.get("CLAUDE_CODE_ENTRYPOINT") or "sdk"  # 터미널은 `cli`, IDE와 데스크톱은 `claude-…`, `claude -p`와 SDK는 `sdk-…`
    interactive = not entry.startswith(("sdk", "mcp"))  # 팀원이 시험으로 실행한 `claude -p`는 팀원의 기록을 바꾸지 않는다
    if not interactive and os.environ.get("KEIN_PROMPTS") != "1":
        return
    event = json.load(sys.stdin)
    here = event.get("cwd") or "."
    project = os.environ.get("CLAUDE_PROJECT_DIR") or here
    root, folder = members.top(project), members.store(here) or members.store(project)
    session, source = event.get("session_id"), event.get("source") or "startup"
    member = members.current(folder, session, source if interactive else "recorded") if kind == "lead" else None
    tab = os.environ.get("ORCA_TERMINAL_HANDLE")
    for other in members.load(folder) if kind == "lead" and tab and interactive else ():
        if other.get("terminal") == tab and (not member or other["name"] != member["name"]):
            members.update(folder, other["name"], terminal=None)  # 이 탭은 이제 다른 세션이 사용한다
    again = bool(member) and (source != "startup" or bool(member.get("started")))
    if member:
        kind, root = "member", Path(member["root"])
        member = members.update(folder, member["name"], sessions=[s for s in member["sessions"] if s != session] + [session], terminal=tab, started=True)
    parts, out, problems, notes = [], {}, [], []
    # 리뷰어는 측정한 프롬프트만으로 성적을 확인했으므로 플러그인의 서브에이전트 프롬프트를 더하지 않는다.
    if not (kind == "subagent" and event.get("agent_type") == "kein:reviewer"):
        parts.append((PLUGIN / "prompts" / f"{kind}.md").read_text(encoding="utf-8").strip())
    try:
        extra = list(layers({kind, member["role"]} if member else {kind}, root, problems))
        parts += (text for _, text in extra)
        if member:
            parts += member_parts(member, again, problems)
        elif kind == "lead":
            parts += lead_parts(root, folder, session, source)
        work = recent_work(root, folder) if kind != "subagent" and source != "startup" else None
        if work:
            parts.append(f"이 작업 트리에 `{work}` 작업의 기록이 있다. 그 일을 이어서 하면 먼저 `kein status --run {work}`를 읽는다.")
    except (OSError, ValueError, KeyError) as error:
        problems.append(str(error))
    if problems:
        notes.append(f"{kind} 프롬프트 일부를 읽지 못했습니다: {' '.join(problems)}")
    elif kind != "subagent":  # 지침은 화면에 나오지 않으므로 적용된 것을 사용자에게 알린다
        names = ([f"역할 {member['role']}"] if member else []) + [path.name for path, _ in extra]
        notes.append(f"{'팀원' if member else 'lead'} 지침을 적용했습니다" + (f" ({', '.join(names)})" if names else "") + ".")
    if member and bare(member):
        notes.append("Orca나 Claude Code가 세션을 다시 열면서 역할의 MCP와 스킬이 빠졌습니다. 갖추려면 이 대화에 \"다시 열어 줘\"라고 답해 주세요.")
    old = legacy.news(root) if kind == "lead" and interactive and source == "startup" else []
    if old:
        notes.append(f"1.x에서 설정한 것이 남아 있습니다: {', '.join(old)}. `/kein:setup`을 입력하면 정리를 돕습니다.")
    if notes:
        out["systemMessage"] = f"kein: {' '.join(notes)}"
    if parts:
        out["hookSpecificOutput"] = {"hookEventName": event["hook_event_name"], "additionalContext": "\n\n".join(parts)}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
