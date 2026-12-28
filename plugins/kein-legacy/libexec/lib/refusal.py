"""How a multi-message refusal reads, shared by the execute and ralplan state scripts so the two cannot drift apart.

Both scripts load this file by path, the way they load `flow.py` and `lane_reports.py`, and bind `collapsed` and `refusal_text` to the names they use.
A single message with no hint and no `after` comes out unchanged, so a pin on one message and a message that itself contains `; ` are byte-identical to what the script printed before it joined its messages with newlines.
"""
from __future__ import annotations

from typing import Dict, List, Sequence


def collapsed(messages: List[str]) -> List[str]:
    """Each distinct message once, in first-seen order, and a message seen n > 1 times with the suffix ` (xN)`.
    One stale field in a candidate fails once per entry that repeats it, and the count carries the same information as the repeats do."""
    counts: Dict[str, int] = {}
    for message in messages:
        counts[message] = counts.get(message, 0) + 1
    return [message if count == 1 else f"{message} (x{count})" for message, count in counts.items()]


def refusal_text(messages: List[str], hints: Sequence[str] = (), after: str = "") -> str:
    """How a multi-message refusal reads: the distinct messages on a line each, then one `next: ` line per hint.
    `after` is a cause sentence a command adds to the refusal, and it ends the last message line, where it stood when the messages were joined with `; `, so no hint line ever reads as part of it.
    A single message with no hint and no `after` comes out unchanged, which execute's `close` relies on when it compares a refusal with `FINGERPRINT_MISMATCH`, and which the single-message pins on ralplan's refusals rely on."""
    lines = collapsed(messages)
    if lines:
        lines[-1] += after
    return "\n".join([*lines, *(f"next: {hint}" for hint in hints)])
