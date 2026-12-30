#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inject the prompt that fits how the session started.

A session started by `kein open` gets the member prompt, other sessions the lead prompt, subagents the subagent prompt. After the plugin's `prompts/<kind>.md` come the files in the user's `~/.agents/kein/prompts/` and the project's `.agents/kein/prompts/` whose front matter `for` names this session. A member then gets its role file's body.
`SessionStart` also runs after resume, `/clear` and compaction, so instructions do not depend on the summary. Work in progress that a summary may drop is found in the records and mentioned too.
Nothing goes into `claude -p` sessions, whose output a script reads. For testing, `KEIN_PROMPTS=1` injects.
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
                yield path, f"<!-- instructions: {path} -->\n{body}"


def bare(member):
    """Whether the session was resumed without the role's settings."""
    return os.environ.get("KEIN_MEMBER") != member["name"] and not member.get("plain")


def member_parts(member, again, problems):
    path, body = Path(member["role_file"]), member["body"]
    try:
        body = members.read_role(path)["body"] if path.is_file() else body
    except ValueError as error:  # keep the instructions from the start even while the role file is being edited
        problems.append(f"{error} Using the role instructions from the start.")
    if body:
        yield f"# Role: {member['role']}\n\n{body}"
    facts = [f"This session is named `{member['name']}`. Its worktree is `{member['root']}`."]
    if member["write"]:
        facts.append(f"Change files only inside {', '.join(member['write'])}. You may read the whole repository.")
    lead = member.get("lead")
    if lead:
        facts.append(f"The lead that started this session is `{lead['name']}`." + (f" If `SendMessage` fails, leave it with `orca orchestration send --to {lead['terminal']} --subject <one line> --body <content>`." if lead.get("terminal") else ""))
    else:
        facts.append("There is no lead to report to. Report the result to the user in this conversation.")
    if again and member["task"]:
        facts.append(f"This is the task given when the session was first started. It may already be done even if this conversation has no record of it, so check git and ask the user before starting it again.\n\n{member['task']}")
    yield "\n\n".join(facts)
    if bare(member):
        yield f"This session was just resumed without the role's settings, so the role's MCP servers and skills are missing. Tell the user first, and ask whether to reopen it with them. Reopening closes this tab and continues the same conversation in a new one. If they agree, run `kein open --resume {member['name']}` in this session and do what it prints. Do not run it before they agree."


def lead_parts(root, folder, session, source):
    found = []
    for name, path in members.roles(root).items():
        try:
            found.append(f"- `{name}`: {members.read_role(path).get('description', '')}")
        except ValueError as error:
            found.append(f"- `{name}`: cannot be read. {error}")
    if found:
        yield "Roles in this repository:\n" + "\n".join(found)
    tab, mine = os.environ.get("ORCA_TERMINAL_HANDLE"), []
    for m in members.load(folder):
        lead = m.get("lead") or {}
        # `/clear` changes the lead's session ID, resume changes its tab. Find it by the other one and record both anew.
        if lead.get("session") == session or (source in ("clear", "fork") and tab and lead.get("terminal") == tab):
            now = {**lead, "session": session, "terminal": tab or lead.get("terminal")}
            if now != lead:
                m = members.update(folder, m["name"], lead=now)
            mine.append(m)
    if source != "startup" and mine:
        yield "Members this session started:\n" + "\n".join(f"- `{m['name']}` ({m['role']}): {m['task'].splitlines()[0][:120] if m['task'] else 'started without a task'}" for m in mine)


def recent_work(root, folder):
    """Name of a task recorded in this worktree within a day."""
    for path in sorted(folder.parent.glob("*.jsonl"), key=lambda p: -p.stat().st_mtime) if folder else ():
        with open(path, encoding="utf-8") as lines:
            first = json.loads(lines.readline() or "{}")
        if first.get("kind") == "start" and first["worktree"] == str(root) and time.time() - path.stat().st_mtime < 86400:
            return first["name"]
    return None


def main():
    kind = sys.argv[1]
    entry = os.environ.get("CLAUDE_CODE_ENTRYPOINT") or "sdk"  # terminal: `cli`; IDE and desktop: `claude-…`; `claude -p` and SDK: `sdk-…`
    interactive = not entry.startswith(("sdk", "mcp"))  # a `claude -p` a member runs as a test does not change the member's record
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
            members.update(folder, other["name"], terminal=None)  # another session uses this tab now
    again = bool(member) and (source != "startup" or bool(member.get("started")))
    if member:
        kind, root = "member", Path(member["root"])
        member = members.update(folder, member["name"], sessions=[s for s in member["sessions"] if s != session] + [session], terminal=tab, started=True)
    parts, out, problems, notes = [], {}, [], []
    # The reviewer was scored with its measured prompt alone, so the plugin's subagent prompt is not added.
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
            parts.append(f"This worktree has records of the task `{work}`. If you continue it, read `kein status --run {work}` first.")
    except (OSError, ValueError, KeyError) as error:
        problems.append(str(error))
    if problems:
        notes.append(f"Could not read part of the {kind} prompt: {' '.join(problems)}")
    elif kind != "subagent":  # instructions are not shown on screen, so tell the user what was applied
        names = ([f"role {member['role']}"] if member else []) + [path.name for path, _ in extra]
        notes.append(f"Applied {'member' if member else 'lead'} instructions" + (f" ({', '.join(names)})" if names else "") + ".")
    if member and bare(member):
        notes.append("Orca or Claude Code reopened the session without the role's MCP servers and skills. To get them back, reply \"reopen it\" in this conversation.")
    old = legacy.news(root) if kind == "lead" and interactive and source == "startup" else []
    if old:
        notes.append(f"Settings left over from 1.x: {', '.join(old)}. Type `/kein:setup` for help cleaning them up.")
    if notes:
        out["systemMessage"] = f"kein: {' '.join(notes)}"
    if parts:
        out["hookSpecificOutput"] = {"hookEventName": event["hook_event_name"], "additionalContext": "\n\n".join(parts)}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
