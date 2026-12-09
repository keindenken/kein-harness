#!/usr/bin/env python3
"""Render the harness's statusline from the payload Claude Code writes to stdin.

Informed by reading claude-hud (MIT, Jarrod Watts) — its element order, colours and
thresholds are what this reproduces. No code was copied: claude-hud is TypeScript on Node,
and taking it would put a runtime in a plugin that has none.

What it renders, left to right:

    [<model> <effort>] | <project> git:(<branch>*) | ctx <n>% | 5h <n>% (<reset>) | wk <n>% (<reset>)

Which segments appear is the `segments` list in `<config home>/kein/hud.json`, written by `onboard.sh apply --hud-segments`. The order is fixed and the list only selects. `git` belongs to the project segment and is shown beside it, or alone when `project` is off. With no file, or one that does not parse, every segment is on.

When the same file sets `rate_limit_log` to an absolute path, each rise in a usage window, and each new window, is appended there as a JSON line; see `log_rate_limits`.

A segment whose data is absent is dropped, separators included. The whole line is one line:
Claude Code will render more, but every additional element claude-hud offers is off in its
own defaults, and the setup this replaces ran on those defaults.

Failure is silent and total. A statusline that raises prints a Python traceback into the
user's prompt line, which is worse than no statusline, so `main` returns empty on anything
unexpected.
"""

import json
import os
import subprocess
import sys

RESET = "\x1b[0m"
DIM = "\x1b[2m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
MAGENTA = "\x1b[35m"
CYAN = "\x1b[36m"
BRIGHT_BLUE = "\x1b[94m"
BRIGHT_MAGENTA = "\x1b[95m"


SEGMENTS = ("model", "project", "git", "ctx", "5h", "wk")


def load_config():
    """`<config home>/kein/hud.json` as a dict, or an empty one when it is absent or unusable."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    try:
        with open(os.path.join(home, "kein", "hud.json"), encoding="utf-8") as handle:
            config = json.load(handle)
    except (OSError, ValueError):
        return {}
    return config if isinstance(config, dict) else {}


def enabled_segments(config):
    """The segments the user chose, or all of them when nothing usable says otherwise."""
    chosen = config.get("segments")
    if not isinstance(chosen, list):
        return set(SEGMENTS)
    return {name for name in chosen if name in SEGMENTS}


def advanced(windows, last):
    """The windows that moved past what was last logged: a later reset, or a higher percentage before the same reset.

    Each session's payload carries the windows from its own latest API response, so a session that has been quiet re-renders an older, lower reading than one that just called the model. Usage only rises within a window, so only a rise or a new window is news; anything else is a stale reading.
    """
    def number(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    moved = {}
    for key, window in windows.items():
        before = last.get(key) if isinstance(last, dict) else None
        if not isinstance(before, dict):
            moved[key] = window
            continue
        reset, reset_before = number(window.get("resets_at")), number(before.get("resets_at"))
        higher = window["used_percentage"] > (number(before.get("used_percentage")) or 0)
        if reset is not None and reset_before is not None and reset != reset_before:
            if reset > reset_before:
                moved[key] = window
        elif higher:  # same reset, or a reset that is unknown on either side
            moved[key] = window
    return moved


def log_rate_limits(config, data):
    """Append one JSON line to the file `rate_limit_log` names whenever a usage window advances.

    Off unless hud.json sets `rate_limit_log` to an absolute or `~/` path; a relative one would resolve against each session's directory, so it is ignored. The usage percentages are account-wide and reach no hook, only this payload, so a history of them is what lets token counts be converted into a share of the plan's limit.
    A line carries only the windows that advanced. The logged readings sit beside the log in `<log>.last`, written before the line is appended, so a `.last` that cannot be written costs the line rather than repeating it on every render. `.last` is not locked: two sessions that update it at the same moment can leave the lower reading there, and the next render logs the higher one again. A reader therefore takes the highest percentage per window and `resets_at`.
    Anything at either path that is not a regular file is left alone, since opening a FIFO would block the render.
    """
    path = config.get("rate_limit_log")
    if not isinstance(path, str) or not path.strip():
        return
    path = os.path.expanduser(path.strip())
    if not os.path.isabs(path):
        return
    limits = data.get("rate_limits")
    if not isinstance(limits, dict):
        return
    windows = {
        key: {"used_percentage": value.get("used_percentage"), "resets_at": value.get("resets_at")}
        for key, value in sorted(limits.items())
        if isinstance(value, dict) and isinstance(value.get("used_percentage"), (int, float))
    }
    if not windows:
        return
    state = path + ".last"
    for target in (path, state):
        if os.path.lexists(target) and not os.path.isfile(target):
            return
    last = {}
    if os.path.exists(state):
        try:
            with open(state, encoding="utf-8") as handle:
                last = json.load(handle)
        except (OSError, ValueError):
            last = {}
    moved = advanced(windows, last)
    if not moved:
        return
    merged = dict(last) if isinstance(last, dict) else {}
    merged.update(moved)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = "%s.%d.tmp" % (state, os.getpid())
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(merged, handle, sort_keys=True)
    os.replace(temp, state)
    import time

    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "session_id": data.get("session_id"),
        "model": (data.get("model") or {}).get("id"),
        "windows": moved,
    }
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NONBLOCK, 0o644)
    try:
        os.write(fd, (json.dumps(record, sort_keys=True) + "\n").encode("utf-8"))
    finally:
        os.close(fd)


def paint(text, colour):
    return f"{colour}{text}{RESET}"


def context_colour(percent):
    # 85 / 70 are claude-hud's defaults for critical and warning.
    if percent >= 85:
        return RED
    if percent >= 70:
        return YELLOW
    return GREEN


def quota_colour(percent):
    if percent >= 90:
        return RED
    if percent >= 75:
        return BRIGHT_MAGENTA
    return BRIGHT_BLUE


def format_reset(resets_at):
    """Time until a usage window resets, as `45m`, `2h 30m`, `5d 10h`, or `3d`.

    Empty when the reset is unknown or already past, which is what drops the parenthetical
    rather than printing an empty one.
    """
    if resets_at is None:
        return ""
    try:
        import time

        remaining_ms = float(resets_at) * 1000 - time.time() * 1000
    except (TypeError, ValueError):
        return ""
    if remaining_ms <= 0:
        return ""
    # Ceiling, so a window with thirty seconds left reads `1m` rather than `0m`.
    minutes = int(-(-remaining_ms // 60000))
    if minutes < 60:
        return f"{minutes}m"
    hours, minutes = divmod(minutes, 60)
    if hours >= 24:
        days, hours = divmod(hours, 24)
        return f"{days}d {hours}h" if hours else f"{days}d"
    return f"{hours}h {minutes}m" if minutes else f"{hours}h"


def git_segment(cwd):
    """`git:(branch*)`, or empty outside a repository.

    Two cheap commands with a short timeout. The statusline runs on every render, and a git
    call that blocks is a prompt line that stops updating, so a slow or wedged repository
    costs the segment rather than the line.
    """
    def git(*args):
        return subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=cwd, capture_output=True, text=True, timeout=1.5,
        )

    try:
        head = git("rev-parse", "--abbrev-ref", "HEAD")
        if head.returncode != 0:
            return ""
        branch = head.stdout.strip()
        if not branch:
            return ""
        if branch == "HEAD":
            short = git("rev-parse", "--short", "HEAD")
            branch = short.stdout.strip()
            if not branch:
                return ""
        status = git("-c", "core.quotePath=false", "status", "--porcelain")
        if status.returncode == 0 and status.stdout.strip():
            branch += "*"
    except (OSError, subprocess.SubprocessError):
        return ""
    return paint("git:(", MAGENTA) + paint(branch, CYAN) + paint(")", MAGENTA)


def effort_level(raw):
    """The effort level as a word. claude-hud also prints a symbol; this never does.

    The setup this replaces stripped those symbols back out with `sed`, so rendering them
    in order to remove them is work with no reader.
    """
    if isinstance(raw, str):
        return raw.strip().lower() or None
    if isinstance(raw, dict):
        level = raw.get("level")
        if isinstance(level, str) and level.strip():
            return level.strip().lower()
    return None


def context_percent(window):
    if not isinstance(window, dict):
        return None
    native = window.get("used_percentage")
    if isinstance(native, (int, float)):
        return int(round(native))
    size = window.get("context_window_size")
    usage = window.get("current_usage")
    if not isinstance(size, (int, float)) or not size or not isinstance(usage, dict):
        return None
    used = sum(
        value for key, value in usage.items()
        if key.endswith("input_tokens") and isinstance(value, (int, float))
    )
    return int(round(used / size * 100))


def window_segment(label, window):
    if not isinstance(window, dict):
        return None
    percent = window.get("used_percentage")
    if not isinstance(percent, (int, float)):
        return None
    percent = int(round(percent))
    part = paint(label, DIM) + " " + paint(f"{percent}%", quota_colour(percent))
    reset = format_reset(window.get("resets_at"))
    if reset:
        part += " " + paint(f"({reset})", DIM)
    return part


def render(data, config):
    on = enabled_segments(config)
    segments = []

    if "model" in on:
        model = (data.get("model") or {}).get("display_name") or "Claude"
        effort = effort_level(data.get("effort"))
        segments.append(paint(f"[{model} {effort}]" if effort else f"[{model}]", CYAN))

    if "project" in on or "git" in on:
        workspace = data.get("workspace") or {}
        cwd = workspace.get("current_dir") or data.get("cwd") or os.getcwd()
        project = paint(os.path.basename(os.path.normpath(cwd)), YELLOW) if "project" in on else ""
        git = git_segment(cwd) if "git" in on else ""
        beside = " ".join(part for part in (project, git) if part)
        if beside:
            segments.append(beside)

    percent = context_percent(data.get("context_window"))
    if "ctx" in on and percent is not None:
        segments.append("ctx " + paint(f"{percent}%", context_colour(percent)))

    limits = data.get("rate_limits") or {}
    for label, key in (("5h", "five_hour"), ("wk", "seven_day")):
        if label not in on:
            continue
        segment = window_segment(label, limits.get(key))
        if segment:
            segments.append(segment)

    return RESET + " | ".join(segments) if segments else ""


def main():
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return ""
        data = json.loads(raw)
        config = load_config()
    except Exception:
        return ""
    try:
        log_rate_limits(config, data)
    except Exception:
        pass  # a log that cannot be written must not cost the line
    try:
        return render(data, config)
    except Exception:
        return ""


if __name__ == "__main__":
    line = main()
    if line:
        sys.stdout.write(line + "\n")
