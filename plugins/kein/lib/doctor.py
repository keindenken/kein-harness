# -*- coding: utf-8 -*-
"""`kein doctor`: show whether what kein uses is in place. Changes nothing."""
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
    """The kein the user's shell would run, without what the plugin adds to the session."""
    own = str(PLUGIN / "bin")
    path = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep) if os.path.realpath(p) != own)
    return shutil.which("kein", path=path)


def other_harness():
    """The previous version, whose instructions and hooks overlap if it is also on."""
    try:
        done = subprocess.run(["claude", "plugin", "list", "--json"], capture_output=True, text=True, timeout=20)
        return [p["id"] for p in json.loads(done.stdout) if p.get("enabled") and p["id"].split("@")[0] == "kein-legacy"]
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return []


def show_prompts(name, base, roles):
    print(f"{name} ({base / '.agents' / 'kein' / 'prompts'}):" + ("" if any(True for _ in members.prompts(base)) else " none"))
    for path, audience, body in members.prompts(base):
        if isinstance(body, ValueError):
            print(f"  Warning: could not read it, so no session gets it. {body}")
            continue
        unknown = [a for a in audience if roles is not None and a not in (*members.KINDS, opening.GENERAL, *roles)]
        print(f"  {path.name} → {', '.join(audience) or 'no session gets it'}" + (f" (Warning: no role named {', '.join(unknown)})" if unknown else ""))


def show_roles(folder, root):
    """List the roles, with what would stop `kein open` from starting each."""
    found = members.roles(root)
    print(f"Roles ({folder}):" + ("" if found else " none"))
    for name, path in found.items():
        wrong = None
        try:
            role = members.read_role(path)
            opening.tools(root, role, [], [])
            if not (root / (role.get("cwd") or ".")).is_dir():
                wrong = f"The start folder does not exist: {role['cwd']}"
        except (OSError, ValueError, AttributeError) as error:
            wrong = str(error)
        except SystemExit as error:  # how `kein open` refuses
            wrong = str(error)[len("kein: "):]
        print(f"  {name}" + (f" (Warning: cannot be opened. {wrong})" if wrong else ""))


def doctor():
    here = Path.cwd()
    root = members.top(here)
    repo = root / ".agents" / "kein"
    found = shell_kein()
    print(f"Plugin: {PLUGIN}")
    print(f"python3: {sys.version.split()[0]}" + ("" if sys.version_info >= (3, 9) else " (3.9 or later is required)"))
    print("Orca: " + ("available" if opening.has_orca() else "not available. `kein open` prints the command to run instead of opening a tab"))
    print(f"kein in your shell: {found or 'none. It runs only inside Claude Code'}")
    show_prompts("Personal instructions", Path.home(), None)  # roles differ by repository, so unknown names are not reported
    if members.store(here):
        show_prompts("Repository instructions", root, members.roles(root))
        show_roles(repo / "roles", root)
        for path in (repo / "roles" / f"{kind}.md" for kind in members.KINDS):
            if path.exists():
                print(f"  Warning: {path.name} is not used as a role. Move its content to `prompts/` and add `for: {path.stem}`")
        print(f"MCP for roles ({repo / 'mcp.json'}): {'present' if (repo / 'mcp.json').exists() else 'none'}")
    for path, why in legacy.leftovers(root):
        print(f"Left over from 1.x: {path} ({why})")
    for name in other_harness():
        print(f"Warning: {name} is also on, so instructions and hooks overlap. Turn one off.")
