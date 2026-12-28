"""Reader for `plugins/kein-legacy/libexec/lib/tiers.sh`, the one source for the tier-to-model and tier-to-effort mapping and for the auto-compact window of Claude roles.

The shell scripts source that file; this is the only Python reader, and it is strict so the file cannot grow logic the renderer does not see.
A line is a comment, blank, or `NAME='value'` with no `$` or backtick in the value; anything else is refused with the line and its number.
Comment and blank are tested as the shell sees them, space and tab only: Python's own whitespace also counts form feed and the no-break space, which `sh` would run as a command.
A name is `GENERAL_TIER`, `CLAUDE_AUTOCOMPACT_WINDOW`, or a `CLAUDE_`, `CODEX_` or `AGY_` name ending `_MODEL` or `_EFFORT`, so the file cannot assign `PATH`, `IFS` or an environment name the scripts read into the scripts that source it, and a `*_MODEL` value is never empty.
The file is read without newline translation, so a carriage return stays in its line and fails both tests.
Kept 3.9-compatible and standard-library only.
"""
import re

_ASSIGNMENT = re.compile(r"^(GENERAL_TIER|CLAUDE_AUTOCOMPACT_WINDOW|(?:CLAUDE|CODEX|AGY)_[A-Z0-9_]+_(?:MODEL|EFFORT))='([^']*)'$")
_BLANK_OR_COMMENT = re.compile(r"^[ \t]*(#.*)?$")


class TierSourceError(ValueError):
    pass


def load(path):
    """The source's assignments as a dict of name to value."""
    values = {}
    # `newline=""` keeps a carriage return inside its line: text mode would turn a lone `\r` into a line break that `sh` does not see, and a CRLF file would load here with values the shell reads with a trailing `\r`.
    with open(path, encoding="utf-8", newline="") as handle:
        lines = handle.read().split("\n")
    for number, line in enumerate(lines, 1):
        if _BLANK_OR_COMMENT.match(line):
            continue
        match = _ASSIGNMENT.match(line)
        if not match:
            raise TierSourceError(f"{path}:{number}: {line!r} is not a comment, a blank line or NAME='value' with NAME GENERAL_TIER, CLAUDE_AUTOCOMPACT_WINDOW, or a CLAUDE_, CODEX_ or AGY_ name ending _MODEL or _EFFORT")
        name, value = match.groups()
        if "$" in value or "`" in value:
            raise TierSourceError(f"{path}:{number}: the value of {name} carries `$` or a backtick, which only the shell scripts would expand")
        if name.endswith("_MODEL") and not value:
            raise TierSourceError(f"{path}:{number}: {name} is empty")
        if name in values:
            raise TierSourceError(f"{path}:{number}: {name} is assigned twice")
        values[name] = value
    return values
