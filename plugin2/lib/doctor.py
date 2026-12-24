# -*- coding: utf-8 -*-
"""`kein doctor`: kein-beta가 사용하는 것이 갖춰졌는지 보여 준다. 아무것도 바꾸지 않는다."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import members
import opening

PLUGIN = Path(__file__).resolve().parent.parent


def shell_kw():
    """플러그인이 세션에 넣어 준 것을 뺀, 사용자의 셸에서 실행될 kein."""
    own = str(PLUGIN / "bin")
    path = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep) if os.path.realpath(p) != own)
    return shutil.which("kein", path=path)


def other_harness():
    """함께 켜져 있으면 지침과 훅이 겹치는 이전 버전."""
    try:
        done = subprocess.run(["claude", "plugin", "list", "--json"], capture_output=True, text=True, timeout=20)
        return [p["id"] for p in json.loads(done.stdout) if p.get("enabled") and p["id"].split("@")[0] == "kein"]
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return []


def listed(folder, pattern):
    return ", ".join(p.name for p in sorted(folder.glob(pattern))) or "없음"


def doctor():
    here = Path.cwd()
    root = members.top(here)
    kein, repo = Path.home() / ".agents" / "kein", root / ".agents" / "kein"
    found = shell_kw()
    print(f"플러그인: {PLUGIN}")
    print(f"python3: {sys.version.split()[0]}" + ("" if sys.version_info >= (3, 9) else " (3.9 이상이 필요하다)"))
    print("Orca: " + ("있음" if opening.has_orca() else "없음. `kein open`은 탭을 여는 대신 실행할 명령을 출력한다"))
    print(f"셸의 kein: {found or '없음. Claude Code 안에서만 실행된다'}")
    print(f"개인 지침 ({kein / 'prompts'}): {listed(kein / 'prompts', '*.md')}")
    if members.store(here):
        print(f"저장소 지침 ({repo / 'prompts'}): {listed(repo / 'prompts', '*.md')}")
        print(f"역할 ({repo / 'roles'}): {listed(repo / 'roles', '*.md')}")
        print(f"역할용 MCP ({repo / 'mcp.json'}): {'있음' if (repo / 'mcp.json').exists() else '없음'}")
    for name in other_harness():
        print(f"주의: {name}이 함께 켜져 있어 지침과 훅이 겹친다. 하나를 끈다.")
