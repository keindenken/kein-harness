# -*- coding: utf-8 -*-
"""1.x(지금 이름은 kein-legacy)가 플러그인 밖에 남긴 설정을 찾는다. 아무것도 바꾸지 않는다.

1.x를 `kein`으로 설치한 사람은 업데이트로 2.0을 받으므로, 1.x의 `onboard`로 지울 기회가 없다.
"""
import json
import os
from pathlib import Path


def installed(config):
    """1.x를 아직 쓰는 컴퓨터. 상태줄과 링크는 남은 것이 아니라 쓰는 것이다."""
    try:
        names = json.loads((config / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))["plugins"]
    except (OSError, ValueError, KeyError):
        names = ()
    return any(name.split("@")[0] == "kein-legacy" for name in names) or (config / "skills" / "kein-legacy").exists()


def machine(config):
    for path in (config / "kein" / "onboard", config / "kein" / "hud.json"):
        if path.exists():
            yield path, "1.x 상태줄의 설정"
    orca = Path.home() / ".orca" / "agent-hooks" / "claude-statusline.sh"
    if orca.is_file() and "# >>> kein hud wrapper" in orca.read_text(encoding="utf-8", errors="replace"):
        yield orca, "1.x 상태줄이 넣은 블록"
    for path, target in ((config / "rules" / "kein-standing-prompt.md", "/prompts/standing-prompt.md"), (config / "rules" / "kein", "/rules")):
        if path.is_symlink() and os.readlink(path).endswith(target):
            yield path, "1.x가 만든 규칙 링크"


def prompts(root):
    """1.x는 받는 세션을 파일 이름으로 정했다. 2.0에서는 `for`가 없으면 lead와 모든 팀원이 받는다."""
    for base in dict.fromkeys((Path.home(), Path(root))):
        for name in ("lead", "worker"):
            path = base / ".agents" / "kein" / "prompts" / f"{name}.md"
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            if text.strip() and not text.startswith("---\n"):
                yield path, "`for:`가 없어 lead와 모든 팀원이 받는다"


def leftovers(root):
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        return [*(() if installed(config) else machine(config)), *prompts(root)]
    except OSError:
        return []


def news(root):
    """아직 알리지 않은 것이 있으면 남은 것 전부. 그대로 두기로 한 사람에게 세션마다 되풀이하지 않는다."""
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
