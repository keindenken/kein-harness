# -*- coding: utf-8 -*-
"""`kein doctor`: kein이 사용하는 것이 갖춰졌는지 보여 준다. 아무것도 바꾸지 않는다."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import legacy
import members
import opening

PLUGIN = Path(__file__).resolve().parent.parent


def shell_kein():
    """플러그인이 세션에 넣어 준 것을 뺀, 사용자의 셸에서 실행될 kein."""
    own = str(PLUGIN / "bin")
    path = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep) if os.path.realpath(p) != own)
    return shutil.which("kein", path=path)


def other_harness():
    """함께 켜져 있으면 지침과 훅이 겹치는 이전 버전."""
    try:
        done = subprocess.run(["claude", "plugin", "list", "--json"], capture_output=True, text=True, timeout=20)
        return [p["id"] for p in json.loads(done.stdout) if p.get("enabled") and p["id"].split("@")[0] == "kein-legacy"]
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return []


def show_prompts(name, base, roles):
    print(f"{name} ({base / '.agents' / 'kein' / 'prompts'}):" + ("" if any(True for _ in members.prompts(base)) else " 없음"))
    for path, audience, body in members.prompts(base):
        if isinstance(body, ValueError):
            print(f"  주의: 읽지 못해 아무도 받지 않는다. {body}")
            continue
        unknown = [a for a in audience if roles is not None and a not in (*members.KINDS, opening.GENERAL, *roles)]
        print(f"  {path.name} → {', '.join(audience) or '받는 세션 없음'}" + (f" (주의: {', '.join(unknown)} 역할이 없다)" if unknown else ""))


def doctor():
    here = Path.cwd()
    root = members.top(here)
    repo = root / ".agents" / "kein"
    found = shell_kein()
    print(f"플러그인: {PLUGIN}")
    print(f"python3: {sys.version.split()[0]}" + ("" if sys.version_info >= (3, 9) else " (3.9 이상이 필요하다)"))
    print("Orca: " + ("있음" if opening.has_orca() else "없음. `kein open`은 탭을 여는 대신 실행할 명령을 출력한다"))
    print(f"셸의 kein: {found or '없음. Claude Code 안에서만 실행된다'}")
    show_prompts("개인 지침", Path.home(), None)  # 역할은 저장소마다 달라 없는 이름이어도 알리지 않는다
    if members.store(here):
        show_prompts("저장소 지침", root, members.roles(root))
        print(f"역할 ({repo / 'roles'}): {', '.join(members.roles(root)) or '없음'}")
        for path in (repo / "roles" / f"{kind}.md" for kind in members.KINDS):
            if path.exists():
                print(f"  주의: {path.name}은 역할로 쓰지 않는다. 내용을 `prompts/`로 옮기고 `for: {path.stem}`을 적는다")
        print(f"역할용 MCP ({repo / 'mcp.json'}): {'있음' if (repo / 'mcp.json').exists() else '없음'}")
    for path, why in legacy.leftovers(root):
        print(f"1.x에서 남은 것: {path} ({why})")
    for name in other_harness():
        print(f"주의: {name}이 함께 켜져 있어 지침과 훅이 겹친다. 하나를 끈다.")
