# -*- coding: utf-8 -*-
"""Find the settings 1.x (now named kein-legacy) left outside the plugin. Changes nothing.

Whoever installed 1.x as `kein` gets 2.0 by update, so never gets to remove them with 1.x's `onboard`.
"""
import json
import os
from pathlib import Path


def installed(config):
    """A computer still using 1.x: its status line and links are in use, not left over."""
    try:
        names = json.loads((config / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))["plugins"]
    except (OSError, ValueError, KeyError):
        names = ()
    return any(name.split("@")[0] == "kein-legacy" for name in names) or (config / "skills" / "kein-legacy").exists()


def machine(config):
    for path in (config / "kein" / "onboard", config / "kein" / "hud.json"):
        if path.exists():
            yield path, "1.x status line settings"
    orca = Path.home() / ".orca" / "agent-hooks" / "claude-statusline.sh"
    if orca.is_file() and "# >>> kein hud wrapper" in orca.read_text(encoding="utf-8", errors="replace"):
        yield orca, "block added by the 1.x status line"
    for path, target in ((config / "rules" / "kein-standing-prompt.md", "/prompts/standing-prompt.md"), (config / "rules" / "kein", "/rules")):
        if path.is_symlink() and os.readlink(path).endswith(target):
            yield path, "rule link made by 1.x"


def prompts(root):
    """1.x chose the receiving session by file name, `lead.md` and `lead.*.md` or the same with `worker`. In 2.0, without `for` the lead and every member get it."""
    for base in dict.fromkeys((Path.home(), Path(root))):
        folder = base / ".agents" / "kein" / "prompts"
        for path in (p for name in ("lead", "worker") for p in (folder / f"{name}.md", *sorted(folder.glob(f"{name}.*.md")))):
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            if text.startswith("---\n") and "disable-in-toss" in text[4:].partition("\n---")[0]:
                yield path, "a 1.x header, so no session gets it"
            elif text.strip() and not text.startswith("---\n"):
                yield path, "no `for:`, so the lead and every member get it"


def leftovers(root):
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        return [*(() if installed(config) else machine(config)), *prompts(root)]
    except OSError:
        return []


def news(root):
    """All leftovers if any has not been told yet. Someone who chose to keep them is not told again every session."""
    found = [str(path) for path, _ in leftovers(root)]
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    if not found or not data:
        return found
    log = Path(data) / "told-1x.json"
    try:
        told = json.loads(log.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        told = []
    if set(found) <= set(told):
        return []
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(json.dumps(sorted({*told, *found}), ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return found
