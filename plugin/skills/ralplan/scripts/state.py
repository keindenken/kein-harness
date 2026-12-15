#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import copy
from datetime import datetime
import difflib
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple


def _load_flow():
    path = Path(__file__).resolve().parents[3] / "libexec" / "lib" / "flow.py"
    spec = importlib.util.spec_from_file_location("_kein_ralplan_flow", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_flow = _load_flow()


def _load_lane_reports():
    path = Path(__file__).resolve().parents[3] / "libexec" / "lib" / "lane_reports.py"
    spec = importlib.util.spec_from_file_location("_kein_ralplan_lane_reports", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_lane_reports = _load_lane_reports()


def _load_refusal():
    path = Path(__file__).resolve().parents[3] / "libexec" / "lib" / "refusal.py"
    spec = importlib.util.spec_from_file_location("_kein_ralplan_refusal", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_refusal = _load_refusal()
_collapsed = _refusal.collapsed
_refusal_text = _refusal.refusal_text

SCHEMA_VERSION = 1
PLAN_STATUSES = frozenset({"Draft", "In Review", "Approved"})
# Case and inner spacing are the author's; the stored value is not. Parsing folds a written
# status onto its canonical spelling so that two artifacts saying the same thing compare equal.
CANONICAL_STATUS = {status.lower(): status for status in PLAN_STATUSES}


def canonical_status(written: str) -> str:
    return CANONICAL_STATUS.get(" ".join(written.split()).lower(), "")
NONTERMINAL_LIFECYCLES = frozenset({"active", "blocked", "interrupted"})
TERMINAL_LIFECYCLES = frozenset({"completed", "aborted"})
PHASES = frozenset({
    "initializing",
    "drafting",
    "drafted",
    "reviewing",
    "revising",
    "gathering_evidence",
    "blocked",
    "interrupted",
})
# No `created_at` or `updated_at`.
# `reconcile` is the only authority on continuation and it reads no time, so a nonterminal timestamp had no consumer.
# `run_id` already carries the start to the second and is also the directory name; the file's mtime is the last write, and is more accurate than a value a model has to remember to refresh.
NONTERMINAL_FIELDS = frozenset({
    "schema_version",
    "workflow",
    "run_id",
    "lifecycle",
    "working_directory",
    "repository",
    "input",
    "plan",
    "phase",
    "round",
    "verdicts",
    "findings",
    "closure",
    "next_action",
})
COMPLETED_FIELDS = frozenset({
    "schema_version",
    "workflow",
    "run_id",
    "lifecycle",
    "completed_at",
    "plan",
    "approvals",
    # What the approved plan is standing over. A deferral that did not survive compaction would evaporate at the one moment it is addressed to: the executor picking the plan up.
    "findings",
})
# Present only when the run uses them, so a run that does not is shaped exactly as before.
# `primed` and `max_rounds` are the invocation's flags, set at `start` (`max_rounds` may only be raised, and `primed` only turned on, at a round open; `primed_from` is the round a priming turned on at an open took effect from, absent when the run started primed); `fixes` is what a fix-it approval changed after the lanes read the plan.
# `flow` is the pointer to the fsd run this run joined, written once at `start` and carried unchanged into every receipt.
# `planner` is present only as `lead`, fixed at `start` and carried into the receipt: the lead wrote the plan itself, so a blocking lane's deferral needs that lane's agreement and no fix follows approval unless the owner waived its review (`review_waiver`).
# `review_waiver` is `{reason}`, written only by `approve --waive-review`, the flag the waiver-lock hook opens for one call in a turn the owner started with `/kein:cancel --complete`: the owner waived the review of the fix that follows, so a lead-authored plan may then be fixed, and the lead may write the fix itself in either mode. It belongs to the round it was given in: opening the next round drops it.
NONTERMINAL_OPTIONAL = frozenset({"primed", "primed_from", "max_rounds", "fixes", "flow", "planner", "review_waiver"})
# `amendments` is what `amend` appends after close: a mechanical edit to the approved plan, each `{at, reason, from, to}`, chained like `fixes` and ending at `plan.review_sha256`. The texts and diff each one moved between are beside the run.
COMPLETED_OPTIONAL = frozenset({"primed", "primed_from", "fixes", "round", "flow", "planner", "amendments", "review_waiver"})
FIX_FIELDS = frozenset({"from", "to", "findings"})
AMENDMENT_FIELDS = frozenset({"at", "reason", "from", "to"})
ABORTED_FIELDS = frozenset({
    "schema_version",
    "workflow",
    "run_id",
    "lifecycle",
    "aborted_at",
    "reason",
})
# `plan` names the artifact the run was reviewing, copied from the state `abort` compacts, so `approved` can tell an aborted run from no run. A receipt written before it has none and stays invisible to `approved`.
# `unreviewed` is present only as true: no lane reviewed the run and no round recorded anything, which `abort` derives from the state and the run directory and `validate_transition` and `_commit` re-derive on every route, so `approved` does not let such a receipt displace an earlier approval.
ABORTED_OPTIONAL = frozenset({"flow", "plan", "unreviewed"})
ABORTED_PLAN_FIELDS = frozenset({"path", "review_sha256"})
PLAN_FIELDS = frozenset({"path", "artifact_sha256", "review_sha256", "status"})
COMPLETED_PLAN_FIELDS = frozenset({"path", "artifact_sha256", "review_sha256"})
VERDICT_FIELDS = frozenset({"lane", "verdict", "plan_sha256", "reviewed_at"})
# A lane that found something real and non-fatal had two places to put it: `MUST_FIX`, which blocked, or a bare `UNCERTAINTY` line the state had no field for and which therefore evaporated at the next transition. The incentive ran one way, so everything arrived blocking.
# `REVISE` is that missing middle, carrying the same finding shape and reaching approval instead of being spent on a round.
VERDICT_VALUES = frozenset({"PASS", "REVISE", "BLOCK"})
LANE_ROLES = ("architect", "critic")
LANE_PATTERN = re.compile(r"(architect|critic)@([a-z][a-z0-9-]*)(:advisory)?")
FINDING_FIELDS = frozenset({
    "lane",
    "claim",
    "evidence",
    "impact",
    "required_correction",
    "blocking",
})
# Present only on a finding the lead is approving over, which is why it is not in the required set.
FINDING_OPTIONAL = frozenset({"deferral"})
DEFERRAL_FIELDS = frozenset({"reason", "caught_by"})
# Under `--planner lead` a blocking lane's deferral also carries the lane's own agreement, because the plan's author is the lead and the lead cannot be the only one to overrule a ground.
AGREED_BY_FIELDS = frozenset({"lane", "answer"})
# The review contract already defined blocking as these five and then never asked which one a finding hit, so severity was a feeling.
# Naming the ground makes it a claim the lead can check, and stops "this concerns a gate" from being interchangeable with "this moves a gate's bounded paths".
BLOCKING_GROUNDS = frozenset({
    "scope",
    "architecture",
    "acceptance semantics",
    "safety",
    "evidence gate paths",
})
CLOSURE_FIELDS = frozenset({"lane", "finding", "disposition", "evidence"})
# `REWORDED-ONLY` is the whole reason a primed reader is worth asking: it is the one verdict a
# blind lane cannot reach, because reaching it means having seen the text the correction replaced.
CLOSURE_DISPOSITIONS = frozenset({"CLOSED", "PARTIAL", "NOT CLOSED", "REWORDED-ONLY"})


INPUT_FIELDS = frozenset({"reference", "summary", "sha256"})
HEX_64 = re.compile(r"^[0-9a-f]{64}$")
STATUS_PATTERN = re.compile(r"^Status:\s*(.*?)\s*$", re.MULTILINE)
# One header line, `Status: <word>` or `Status: <word> — <reason>`. Non-greedy up to the first em dash, so a reason may carry its own; the dash rather than a period because a reason is full of periods and the word has to stay recoverable from the left.
STATUS_LINE_PATTERN = re.compile(r"^(.*?)(?:\s+—\s+(\S.*))?$")
HEADING_PATTERN = re.compile(r"^#\s+\S", re.MULTILINE)
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# The header lines toss writes to route a run: they say where a run reports and what it starts next, and are not plan content.
ROUTING_KEYS = ("report-to", "fsd-flags", "toss-then")
HEADING_START = re.compile(r"^## ", re.MULTILINE)


def _header_end(text: str) -> int:
    """The offset of the first `## ` heading, or the text's length when it has none: the header is everything above it."""
    heading = HEADING_START.search(text)
    return heading.start() if heading else len(text)


def review_text(text: str) -> str:
    """The text the review hash covers: every line but `Status:` lines and the whole routing lines (see `ROUTING_KEYS`) above the first `## ` heading. A routing line below that heading stays hashed."""
    header_end = _header_end(text)
    lines = []
    offset = 0
    for line in text.splitlines(keepends=True):
        in_header = offset < header_end
        offset += len(line)
        if line.startswith("Status:") or (in_header and any(line.startswith(f"{key}:") for key in ROUTING_KEYS)):
            continue
        lines.append(line)
    return "".join(lines)


def routing_line_value(text: str, key: str) -> str:
    """The value of the first `<key>:` line above the first `## ` heading, empty when there is none."""
    header_end = _header_end(text)
    offset = 0
    for line in text.splitlines(keepends=True):
        if offset >= header_end:
            break
        offset += len(line)
        if line.startswith(f"{key}:"):
            return line[len(key) + 1:].strip()
    return ""


def set_routing_line(path: Path, key: str, value: Optional[str]) -> None:
    """Writes, replaces or (with `value` None) deletes the `<key>:` lines above the first `## ` heading, touching only those lines and never a blank one, so `review_text` reads the document as it did before the write.
    The first line of the key is replaced where it stands and any further ones are deleted; with none, `<key>: <value>` goes directly after the header's last non-blank line, at the very start when the header has none, and directly before that last line when it is the document's last and has no newline of its own, since a line cannot follow it without adding a byte `review_text` would read."""
    if key not in ROUTING_KEYS:
        raise ValueError(f"{key} is not a routing key; the keys are {', '.join(ROUTING_KEYS)}")
    if value is not None and (value.splitlines() != [value] or not value.strip()):
        raise ValueError("a routing line's value is one non-empty line")
    text = Path(path).read_bytes().decode("utf-8")
    header_end = _header_end(text)
    out: List[str] = []
    offset = 0
    placed = False
    last_content = -1
    for line in text.splitlines(keepends=True):
        in_header = offset < header_end
        offset += len(line)
        if in_header and line.startswith(f"{key}:"):
            if value is None or placed:
                continue
            out.append(f"{key}: {value}\n")
            placed = True
            last_content = len(out) - 1
            continue
        out.append(line)
        if in_header and line.strip():
            last_content = len(out) - 1
    if value is not None and not placed:
        unterminated = last_content >= 0 and not out[last_content].endswith(("\n", "\r"))
        out.insert(last_content if unterminated else last_content + 1, f"{key}: {value}\n")
    Path(path).write_bytes("".join(out).encode("utf-8"))


def review_sha256(path: Path) -> str:
    return hashlib.sha256(review_text(path.read_text()).encode("utf-8")).hexdigest()


def parse_plan_text(text: str) -> Dict[str, str]:
    """The header's machine-read half. Empty for an absent or malformed line; `validate_plan_text` says which."""
    statuses = STATUS_PATTERN.findall(text)
    match = STATUS_LINE_PATTERN.match(statuses[0]) if len(statuses) == 1 else None
    return {"status": canonical_status(match.group(1)) if match else "", "reason": (match.group(2) or "") if match else ""}


def validate_plan_text(text: str) -> List[str]:
    errors: List[str] = []
    if HEADING_PATTERN.search(text) is None:
        errors.append("Plan requires a level-one title")
    statuses = STATUS_PATTERN.findall(text)
    if len(statuses) != 1:
        errors.append("Plan requires exactly one Status line")
        return errors
    match = STATUS_LINE_PATTERN.match(statuses[0])
    status = canonical_status(match.group(1)) if match else ""
    if not status:
        errors.append("Status must read `Draft`, `In Review` or `Approved`, optionally followed by an em dash and a reason")
    # A lane reviewing the plan reads this file, so while a gate is open the line carries nothing about the run: the round, the verdicts and the revisions live in state.
    elif status == "In Review" and match.group(2):
        errors.append("An `In Review` Status line carries no reason; the run's account lives in state")
    elif status == "Approved" and not match.group(2):
        errors.append("An `Approved` Status line carries a one-line reason")
    return errors


def validate_plan(path: Path) -> List[str]:
    try:
        return validate_plan_text(path.read_text())
    except (OSError, UnicodeError) as error:
        return [str(error)]


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        return datetime.fromisoformat(value).tzinfo is not None
    except ValueError:
        return False


def _valid_hash(value: Any) -> bool:
    return isinstance(value, str) and HEX_64.fullmatch(value) is not None


def _validate_verdict(value: Any, lane: str, expected_hash: str) -> List[str]:
    if value is None:
        return []
    if not isinstance(value, dict) or set(value) != VERDICT_FIELDS:
        return [f"{lane} verdict must use the exact verdict field set"]
    errors: List[str] = []
    if value.get("lane") != lane:
        errors.append(f"{lane} verdict lane does not match")
    if value.get("verdict") not in VERDICT_VALUES:
        errors.append(f"{lane} verdict must be one of {', '.join(sorted(VERDICT_VALUES))}")
    if value.get("plan_sha256") != expected_hash:
        errors.append(f"{lane} verdict does not match the current review hash")
    if not _valid_timestamp(value.get("reviewed_at")):
        errors.append(f"{lane} verdict requires a timezone-aware reviewed_at")
    return errors


def _parse_lane(key: Any) -> Optional[Tuple[str, str, bool]]:
    # A lane names its role, the vendor that ran it, and whether it gates approval.
    # `--reviewer claude,codex:advisory` becomes the keys `architect@claude`, `architect@codex:advisory`, `critic@claude` and `critic@codex:advisory`, so the roster reads straight off the state instead of being remembered.
    if not isinstance(key, str):
        return None
    match = LANE_PATTERN.fullmatch(key)
    if match is None:
        return None
    return match.group(1), match.group(2), match.group(3) is not None


def _validate_roster(verdicts: Any) -> List[str]:
    if not isinstance(verdicts, dict) or not verdicts:
        return ["Verdicts must be a non-empty lane roster"]
    errors: List[str] = []
    parsed: Dict[str, Tuple[str, str, bool]] = {}
    for key in verdicts:
        lane = _parse_lane(key)
        if lane is None:
            errors.append(f"Lane '{key}' is not <role>@<vendor> with an optional :advisory suffix")
            continue
        parsed[key] = lane
    for role in LANE_ROLES:
        lanes = [lane for lane in parsed.values() if lane[0] == role]
        if not lanes:
            errors.append(f"The roster requires at least one {role} lane")
        elif all(lane[2] for lane in lanes):
            # A role served only by advisory lanes cannot block anything, which silently removes half the consensus gate.
            errors.append(f"Every {role} lane is advisory, so nothing can block on {role} grounds")
    return errors


def _empty_roster(verdicts: Any) -> bool:
    return not _validate_roster(verdicts) and all(value is None for value in verdicts.values())


def _blocking_pass(verdicts: Any, digest: str) -> bool:
    """Every blocking lane read this exact text and said something about it.

    What the lane said is deliberately not tested here. `PASS` and `REVISE` both approve, and a `BLOCK` approves only when `_unresolved` finds no ground left standing -- which is the lead's deferral, recorded on the finding.
    Reading the verdict word instead would put the approval decision back inside the lane, which is the thing this split exists to undo.
    """
    # Advisory lanes are skipped here and nowhere else: their findings still reach Planner, and only the approval decision ignores them.
    if _validate_roster(verdicts):
        return False
    for key, value in verdicts.items():
        if _parse_lane(key)[2]:
            continue
        if not isinstance(value, dict):
            return False
        if value.get("lane") != key or value.get("verdict") not in VERDICT_VALUES:
            return False
        if value.get("plan_sha256") != digest:
            return False
    return True


def _validate_plan_record(value: Any, completed: bool = False) -> List[str]:
    expected = COMPLETED_PLAN_FIELDS if completed else PLAN_FIELDS
    if not isinstance(value, dict) or set(value) != expected:
        return ["Plan state must use the exact plan field set"]
    errors: List[str] = []
    if not isinstance(value.get("path"), str) or not value["path"]:
        errors.append("Plan state requires a path")
    for key in ("artifact_sha256", "review_sha256"):
        if not _valid_hash(value.get(key)):
            errors.append(f"Plan state requires a valid {key}")
    if not completed and value.get("status") not in PLAN_STATUSES:
        errors.append("Plan state status is invalid")
    return errors


def _validate_input(value: Any) -> List[str]:
    if not isinstance(value, dict) or set(value) != INPUT_FIELDS:
        return ["Input state must use the exact input field set"]
    errors: List[str] = []
    reference = value.get("reference")
    summary = value.get("summary")
    if reference is not None and (not isinstance(reference, str) or not reference):
        errors.append("Input reference must be null or a non-empty path")
    if not isinstance(summary, str) or not summary:
        errors.append("Input summary must be non-empty")
    if not _valid_hash(value.get("sha256")):
        errors.append("Input requires a valid sha256")
    return errors


def _validate_findings(value: Any, lead: bool = False) -> List[str]:
    if not isinstance(value, list):
        return ["Findings must be a list"]
    errors: List[str] = []
    for index, finding in enumerate(value):
        if not isinstance(finding, dict) or set(finding) - FINDING_OPTIONAL != FINDING_FIELDS:
            errors.append(f"Finding {index} must use the exact finding field set")
            continue
        if _parse_lane(finding.get("lane")) is None:
            errors.append(f"Finding {index} has an invalid lane")
        for key in FINDING_FIELDS - {"lane", "blocking"}:
            if not isinstance(finding.get(key), str) or not finding[key].strip():
                errors.append(f"Finding {index} requires non-empty {key}")
        blocking = finding.get("blocking")
        if blocking is not None and (not isinstance(blocking, str) or blocking not in BLOCKING_GROUNDS):
            errors.append(
                f"Finding {index} blocking must be null or one of {', '.join(sorted(BLOCKING_GROUNDS))}"
            )
        errors.extend(_validate_deferral(finding.get("deferral"), blocking, index, finding.get("lane"), lead))
    return errors


def _validate_deferral(value: Any, blocking: Any, index: int, lane: Any = None, lead: bool = False) -> List[str]:
    if value is None:
        return []
    # Deferring is the lead overruling a ground a lane staked; a finding that staked none has nothing to overrule and is carried, not deferred.
    if blocking is None:
        return [f"Finding {index} carries a deferral without a blocking ground"]
    # Only a blocking lane's ground gates approval, so only its deferral needs the lane's agreement; an advisory lane's stays the lead's alone.
    parsed = _parse_lane(lane)
    agreed = lead and parsed is not None and not parsed[2]
    if agreed and isinstance(value, dict) and set(value) == DEFERRAL_FIELDS:
        return [f"Finding {index} deferral needs agreed_by from its own blocking lane {lane}: under --planner lead the raising reviewer agrees to a deferral"]
    if not isinstance(value, dict) or set(value) != (DEFERRAL_FIELDS | {"agreed_by"} if agreed else DEFERRAL_FIELDS):
        return [f"Finding {index} deferral must use the exact deferral field set"]
    errors = []
    for key in DEFERRAL_FIELDS:
        if not isinstance(value.get(key), str) or not value[key].strip():
            errors.append(f"Finding {index} deferral requires non-empty {key}")
    if agreed:
        agreement = value["agreed_by"]
        if not isinstance(agreement, dict) or set(agreement) != AGREED_BY_FIELDS:
            errors.append(f"Finding {index} deferral agreed_by must use the exact agreed_by field set")
        else:
            if agreement["lane"] != lane:
                errors.append(f"Finding {index} deferral agreed_by must name its own lane {lane}")
            if not isinstance(agreement["answer"], str) or not agreement["answer"].strip():
                errors.append(f"Finding {index} deferral agreed_by requires a non-empty answer")
    return errors


def _unresolved(findings: Any) -> bool:
    """A finding that claims a ground and has not been answered -- by a revision, or by a deferral."""
    if not isinstance(findings, list):
        return False
    return any(
        isinstance(finding, dict) and finding.get("blocking") and not finding.get("deferral")
        for finding in findings
    )


def _blocking_roles(verdicts: Any) -> frozenset:
    roles = set()
    for key in verdicts if isinstance(verdicts, dict) else []:
        parsed = _parse_lane(key)
        if parsed is not None and not parsed[2]:
            roles.add(parsed[0])
    return frozenset(roles)


def _derived_verdict(lane: str, findings: Any) -> str:
    mine = [item for item in findings if isinstance(item, dict) and item.get("lane") == lane]
    if any(item.get("blocking") is not None for item in mine):
        return "BLOCK"
    return "REVISE" if mine else "PASS"


def _verdict_coherence(verdicts: Any, findings: Any) -> List[str]:
    """The lane declares the verdict; this checks the declaration against the lane's own findings.

    Every other severity call in this workflow is a judgement nobody can re-derive. This one is arithmetic, so the lane does not get to hold it alone: `BLOCK` with nothing blocking behind it, or `PASS` over a finding the same lane wrote, is a disagreement the state can see.
    """
    if not isinstance(verdicts, dict) or not isinstance(findings, list):
        return []
    errors = []
    for lane, value in verdicts.items():
        if not isinstance(value, dict):
            continue
        mine = [f for f in findings if isinstance(f, dict) and f.get("lane") == lane]
        blocking = [f for f in mine if f.get("blocking")]
        verdict = value.get("verdict")
        if verdict == "BLOCK" and not blocking:
            errors.append(f"{lane} returned BLOCK with no finding of its own naming a ground")
        elif verdict == "REVISE" and blocking:
            errors.append(f"{lane} returned REVISE over its own finding naming a ground")
        elif verdict == "REVISE" and not mine:
            errors.append(f"{lane} returned REVISE with no finding of its own")
        elif verdict == "PASS" and mine:
            errors.append(f"{lane} returned PASS over its own recorded finding")
    for index, item in enumerate(findings):
        if isinstance(item, dict) and item.get("lane") not in verdicts:
            errors.append(f"Finding {index} is from {item.get('lane')}, which is not in the roster")
    return errors


def _validate_closure(value: Any) -> List[str]:
    if not isinstance(value, list):
        return ["Closure must be a list"]
    errors: List[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != CLOSURE_FIELDS:
            errors.append(f"Closure {index} must use the exact closure field set")
            continue
        if _parse_lane(item.get("lane")) is None:
            errors.append(f"Closure {index} has an invalid lane")
        if item.get("disposition") not in CLOSURE_DISPOSITIONS:
            errors.append(f"Closure {index} disposition must be one of {', '.join(sorted(CLOSURE_DISPOSITIONS))}")
        for key in ("finding", "evidence"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"Closure {index} requires non-empty {key}")
    return errors


def _validate_run_options(payload: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if "primed" in payload and payload["primed"] is not True:
        errors.append("`primed` is present only as true")
    if "primed_from" in payload:
        if payload.get("primed") is not True:
            errors.append("`primed_from` is present only on a primed run")
        if type(payload["primed_from"]) is not int or payload["primed_from"] < 2:
            errors.append("`primed_from` must be a round number of at least 2, since round 1 has nothing earlier to prime from")
        elif type(payload.get("round")) is int and payload["primed_from"] > payload["round"]:
            errors.append("`primed_from` names a round the run has not reached")
    if "planner" in payload and payload["planner"] != "lead":
        errors.append("`planner` is present only as lead")
    if "max_rounds" in payload and (type(payload["max_rounds"]) is not int or payload["max_rounds"] < 1):
        errors.append("`max_rounds` must be a positive integer")
    if "review_waiver" in payload:
        waiver = payload["review_waiver"]
        if not isinstance(waiver, dict) or set(waiver) != {"reason"} or not isinstance(waiver.get("reason"), str) or not waiver["reason"].strip():
            errors.append("`review_waiver` is exactly {reason}, a non-empty reason")
    return errors


def _validate_fixes(fixes: Any, current: str) -> List[str]:
    """A fix-it approval's record: each entry moved the review hash from `from` to `to` and fixed the `REVISE` findings it lists.

    The entries chain, and the last one ends at the plan as it stands, so the lanes' verdicts still bind to the text they read -- the first `from` -- while the plan on disk is the corrected one.
    """
    if not isinstance(fixes, list):
        return ["`fixes` must be a list"]
    if fixes == []:
        return ["`fixes` is present only when a fix was recorded"]
    errors: List[str] = []
    expected_from = None
    for index, fix in enumerate(fixes):
        if not isinstance(fix, dict) or set(fix) != FIX_FIELDS:
            errors.append(f"Fix {index} must use the exact fix field set")
            continue
        if not _valid_hash(fix.get("from")) or not _valid_hash(fix.get("to")) or fix["from"] == fix["to"]:
            errors.append(f"Fix {index} must move the review hash from one valid hash to another")
        if expected_from is not None and fix.get("from") != expected_from:
            errors.append(f"Fix {index} does not start where the previous fix ended")
        expected_from = fix.get("to")
        fixed = fix.get("findings")
        if not isinstance(fixed, list) or not fixed:
            errors.append(f"Fix {index} must name the findings it fixed")
            continue
        errors.extend(f"Fix {index}: {error}" for error in _validate_findings(fixed))
        if any(isinstance(item, dict) and (item.get("blocking") is not None or "deferral" in item) for item in fixed):
            errors.append(f"Fix {index} may fix only a `REVISE` finding: one naming no ground and carrying no deferral")
    if fixes and expected_from != current:
        errors.append("The last fix must end at the plan's current review hash")
    return errors


def _validate_amendments(amendments: Any, current: str) -> List[str]:
    """A mechanical edit after close, recorded once per edit: each entry moved the review hash from `from` to `to`.

    The entries chain, and the last one ends at the plan as it stands. The chain continues the one `fixes` ends: the first `from` is the text the receipt was closed over.
    """
    if not isinstance(amendments, list):
        return ["`amendments` must be a list"]
    if amendments == []:
        return ["`amendments` is present only when an amendment was recorded"]
    errors: List[str] = []
    expected_from = None
    for index, item in enumerate(amendments):
        if not isinstance(item, dict) or set(item) != AMENDMENT_FIELDS:
            errors.append(f"Amendment {index} must use the exact amendment field set")
            continue
        if not _valid_timestamp(item.get("at")):
            errors.append(f"Amendment {index} requires a timezone-aware at")
        if not isinstance(item.get("reason"), str) or not item["reason"].strip():
            errors.append(f"Amendment {index} requires a non-empty reason")
        if not _valid_hash(item.get("from")) or not _valid_hash(item.get("to")) or item["from"] == item["to"]:
            errors.append(f"Amendment {index} must move the review hash from one valid hash to another")
        if expected_from is not None and item.get("from") != expected_from:
            errors.append(f"Amendment {index} does not continue from the previous amendment")
        expected_from = item.get("to")
    if expected_from != current:
        errors.append("The last amendment must end at the plan's current review hash")
    return errors


def _amendments_start(payload: Dict[str, Any]) -> Optional[str]:
    """Where the first amendment began, which is where the fixes end: the text the receipt was closed over."""
    amendments = payload.get("amendments")
    if isinstance(amendments, list) and amendments and isinstance(amendments[0], dict):
        return amendments[0].get("from", "")
    return None


def _approved_digest(payload: Dict[str, Any]) -> str:
    """The review hash the lanes' verdicts bind to: the text before the first fix, else before the first amendment, or the plan as it stands."""
    fixes = payload.get("fixes")
    if isinstance(fixes, list) and fixes and isinstance(fixes[0], dict):
        return fixes[0].get("from", "")
    started = _amendments_start(payload)
    if started is not None:
        return started
    plan = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
    return plan.get("review_sha256", "")


def _reviewed_findings(payload: Dict[str, Any]) -> List[Any]:
    """Every finding the lanes returned, including the ones a fix has since answered, which is what the verdict words summarise."""
    findings = payload.get("findings") if isinstance(payload.get("findings"), list) else []
    fixes = payload.get("fixes") if isinstance(payload.get("fixes"), list) else []
    fixed = [item for fix in fixes if isinstance(fix, dict) and isinstance(fix.get("findings"), list) for item in fix["findings"]]
    return findings + fixed


UNREVIEWED_REFUSAL = "`unreviewed` needs a run no lane reviewed: a verdict, a finding, a closure, a recorded round or a filed report stands over this one"


def _state_unreviewed(state: Dict[str, Any]) -> bool:
    """Whether the saved state holds no verdict, no finding and no closure: nothing a lane said stands in it."""
    verdicts = state.get("verdicts")
    return (
        isinstance(verdicts, dict)
        and all(value is None for value in verdicts.values())
        and state.get("findings") == []
        and state.get("closure") == []
    )


def _run_dir_unreviewed(run_dir: Path) -> bool:
    """Whether the run directory holds no round's findings file and no file at all under its lane-reports directory, a superseded one included.

    A round the lead blocked leaves `round-<n>-findings.json`, and a lane that filed leaves a report even after `reopen-lane` moves it aside; the state forgets both once `revised` or `open` clears it, so only the directory still says the run was reviewed.
    """
    if any(run_dir.glob("round-*-findings.json")):
        return False
    reports = _lane_reports.reports_dir(run_dir)
    return not (reports.exists() and any(not path.is_dir() for path in reports.rglob("*")))


def validate_state(payload: Any) -> List[str]:
    if not isinstance(payload, dict):
        return ["State must be a JSON object"]
    errors: List[str] = []
    if payload.get("schema_version") != SCHEMA_VERSION:
        errors.append("State schema_version must be 1")
    if payload.get("workflow") != "ralplan":
        errors.append("State workflow must be ralplan")
    if not isinstance(payload.get("run_id"), str) or not payload["run_id"]:
        errors.append("State requires a run_id")
    lifecycle = payload.get("lifecycle")
    if lifecycle in NONTERMINAL_LIFECYCLES:
        if not NONTERMINAL_FIELDS <= set(payload) <= NONTERMINAL_FIELDS | NONTERMINAL_OPTIONAL:
            errors.append("Nonterminal state must use the exact resumable field set")
            return errors
        errors.extend(_validate_run_options(payload))
        if payload.get("planner") == "lead" and "fixes" in payload and "review_waiver" not in payload:
            errors.append("a lead-authored plan carries no fixes unless the owner waived their review")
        if "flow" in payload:
            errors.extend(_flow.validate_flow(payload["flow"]))
        for key in ("working_directory", "repository", "next_action"):
            if not isinstance(payload.get(key), str) or not payload[key]:
                errors.append(f"Nonterminal state requires non-empty {key}")
        if payload.get("phase") not in PHASES:
            errors.append("Nonterminal state phase is invalid")
        if type(payload.get("round")) is not int or payload["round"] < 0:
            errors.append("Nonterminal state round must be a non-negative integer")
        errors.extend(_validate_input(payload.get("input")))
        errors.extend(_validate_plan_record(payload.get("plan")))
        plan = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
        fixes = payload.get("fixes", [])
        if "fixes" in payload:
            errors.extend(_validate_fixes(fixes, plan.get("review_sha256", "")))
        if fixes and plan.get("status") != "Approved":
            errors.append("Only an Approved state carries fixes")
        digest = _approved_digest(payload)
        verdicts = payload.get("verdicts")
        roster_errors = _validate_roster(verdicts)
        errors.extend(roster_errors)
        if not roster_errors:
            for lane in verdicts:
                errors.extend(_validate_verdict(verdicts[lane], lane, digest))
        errors.extend(_validate_findings(payload.get("findings"), payload.get("planner") == "lead"))
        errors.extend(_validate_closure(payload.get("closure")))
        if not roster_errors and any(value is not None for value in verdicts.values()):
            # Keyed on a verdict being recorded, not on `Status`: the run that found this approved under `In Review`, and the incoherent word was only caught at `close`, when nothing could rewrite it.
            errors.extend(_verdict_coherence(verdicts, _reviewed_findings(payload)))
        if plan.get("status") == "Approved":
            if not _blocking_pass(verdicts, digest):
                errors.append("Approved requires a fresh verdict on this hash from every blocking lane")
            if _unresolved(payload.get("findings")):
                errors.append("Approved state cannot retain a blocking finding without a deferral")
            # A positive closure check cannot approve -- `_blocking_pass` never reads this field.
            # A negative one blocks, which is the half the contract had no way to record.
            closure = payload.get("closure")
            if isinstance(closure, list) and any(
                isinstance(item, dict) and item.get("disposition") != "CLOSED" for item in closure
            ):
                errors.append("Approved state cannot retain a closure disposition other than CLOSED")
    elif lifecycle == "completed":
        if not COMPLETED_FIELDS <= set(payload) <= COMPLETED_FIELDS | COMPLETED_OPTIONAL:
            errors.append("Completed receipts must use the exact compact field set")
            return errors
        errors.extend(_validate_run_options(payload))
        if payload.get("planner") == "lead" and "fixes" in payload and "review_waiver" not in payload:
            errors.append("a lead-authored plan carries no fixes unless the owner waived their review")
        if "flow" in payload:
            errors.extend(_flow.validate_flow(payload["flow"]))
        if "round" in payload and (type(payload["round"]) is not int or payload["round"] < 1):
            errors.append("A completed receipt's round is the positive round it was approved at")
        if not _valid_timestamp(payload.get("completed_at")):
            errors.append("Completed receipt requires timezone-aware completed_at")
        errors.extend(_validate_plan_record(payload.get("plan"), completed=True))
        plan = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
        if "amendments" in payload:
            if payload.get("planner") == "lead":
                errors.append("a lead-authored plan carries no amendments")
            errors.extend(_validate_amendments(payload["amendments"], plan.get("review_sha256", "")))
        if "fixes" in payload:
            # The fixes end where the amendments begin: the lanes and the lead read the text up to there, and an amendment is the lead's own edit after it.
            fixes_end = _amendments_start(payload)
            errors.extend(_validate_fixes(payload.get("fixes"), fixes_end if fixes_end is not None else plan.get("review_sha256", "")))
        digest = _approved_digest(payload)
        approvals = payload.get("approvals")
        if not _blocking_pass(approvals, digest):
            errors.append("Completed receipt requires an exact-hash verdict from every blocking lane")
        elif isinstance(approvals, dict):
            for lane in approvals:
                errors.extend(_validate_verdict(approvals[lane], lane, digest))
        errors.extend(_validate_findings(payload.get("findings"), payload.get("planner") == "lead"))
        if _unresolved(payload.get("findings")):
            errors.append("Completed receipt cannot retain a blocking finding without a deferral")
        errors.extend(_verdict_coherence(approvals, _reviewed_findings(payload)))
    elif lifecycle == "aborted":
        if not ABORTED_FIELDS <= set(payload) <= ABORTED_FIELDS | ABORTED_OPTIONAL:
            errors.append("Aborted receipts must use the exact compact field set")
            return errors
        if "flow" in payload:
            errors.extend(_flow.validate_flow(payload["flow"]))
        if "plan" in payload:
            plan = payload["plan"]
            if not isinstance(plan, dict) or set(plan) != ABORTED_PLAN_FIELDS:
                errors.append("Aborted receipt plan must be exactly path and review_sha256")
            else:
                if not isinstance(plan.get("path"), str) or not plan["path"]:
                    errors.append("Aborted receipt plan requires a path")
                if not _valid_hash(plan.get("review_sha256")):
                    errors.append("Aborted receipt plan requires a valid review_sha256")
        if "unreviewed" in payload and payload["unreviewed"] is not True:
            errors.append("`unreviewed` is present only as true")
        if not _valid_timestamp(payload.get("aborted_at")):
            errors.append("Aborted receipt requires timezone-aware aborted_at")
        if not isinstance(payload.get("reason"), str) or not payload["reason"]:
            errors.append("Aborted receipt requires a reason")
    else:
        errors.append("State lifecycle is invalid")
    return errors


def _is_amendment(previous: Dict[str, Any], candidate: Dict[str, Any]) -> bool:
    """Whether `candidate` is `previous` with exactly one amendment added: every key equal but the plan's two hashes and `amendments`, which grows by one entry running from the old review hash to the new."""
    if previous.get("lifecycle") != "completed" or candidate.get("lifecycle") != "completed":
        return False
    before, after = previous.get("plan"), candidate.get("plan")
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    if set(candidate) - {"amendments"} != set(previous) - {"amendments"}:
        return False
    if any(previous[key] != candidate[key] for key in previous if key not in ("plan", "amendments")):
        return False
    if set(before) != set(after) or before.get("path") != after.get("path"):
        return False
    old = previous.get("amendments", [])
    new = candidate.get("amendments")
    return (
        isinstance(old, list)
        and isinstance(new, list)
        and len(new) == len(old) + 1
        and new[:-1] == old
        and isinstance(new[-1], dict)
        and new[-1].get("from") == before.get("review_sha256")
        and new[-1].get("to") == after.get("review_sha256")
    )


def validate_transition(previous: Optional[Dict[str, Any]], candidate: Dict[str, Any]) -> List[str]:
    errors = validate_state(candidate)
    if previous is None:
        is_initial = (
            candidate.get("lifecycle") == "active"
            and candidate.get("phase") == "drafted"
            and candidate.get("round") == 0
            and candidate.get("plan", {}).get("status") == "Draft"
            and _empty_roster(candidate.get("verdicts"))
            and candidate.get("findings") == []
        )
        if not is_initial:
            errors.append(
                "Initial checkpoint must be an active Draft in drafted phase at round 0"
            )
        return errors
    previous_errors = validate_state(previous)
    if previous_errors:
        return [f"Previous state is invalid: {error}" for error in previous_errors] + errors
    for key in ("schema_version", "workflow", "run_id"):
        if previous.get(key) != candidate.get(key):
            errors.append(f"Transition cannot change {key}")
    if previous.get("lifecycle") in TERMINAL_LIFECYCLES:
        # The one transition out of a receipt: a completed one into a completed one, with the text and one more amendment moved and nothing else. The texts and diff beside the run are `_commit`'s to check.
        if not _is_amendment(previous, candidate):
            errors.append("Terminal state cannot transition")
        return errors
    if candidate.get("lifecycle") == "aborted" and candidate.get("unreviewed") is True and not _state_unreviewed(previous):
        errors.append(UNREVIEWED_REFUSAL)
    if previous.get("flow") != candidate.get("flow"):
        errors.append("Transition cannot change flow")
    if candidate.get("lifecycle") in NONTERMINAL_LIFECYCLES:
        if previous.get("working_directory") != candidate.get("working_directory"):
            errors.append("Transition cannot change working_directory")
        if previous.get("repository") != candidate.get("repository"):
            errors.append("Transition cannot change repository")
        if previous.get("input") != candidate.get("input"):
            errors.append("Transition cannot change input identity")
        previous_plan = previous.get("plan", {})
        candidate_plan = candidate.get("plan", {})
        previous_status = previous_plan.get("status")
        candidate_status = candidate_plan.get("status")
        previous_verdicts = previous.get("verdicts", {})
        previous_has_block = isinstance(previous_verdicts, dict) and any(
            isinstance(value, dict) and value.get("verdict") == "BLOCK"
            for value in previous_verdicts.values()
        )
        candidate_verdicts = candidate.get("verdicts")
        opens_round = (
            previous.get("phase") != "reviewing"
            and candidate.get("phase") == "reviewing"
            and isinstance(previous.get("round"), int)
            and candidate.get("round") == previous.get("round") + 1
        )
        if isinstance(previous_verdicts, dict) and isinstance(candidate_verdicts, dict):
            if set(previous_verdicts) != set(candidate_verdicts):
                # A role may change vendor when a round opens -- that is what a vendor fallback is -- and may not leave: otherwise a lane that returned BLOCK could simply be removed from the roster and the plan approved without it.
                if not opens_round:
                    errors.append("The lane roster can change only when a round opens")
                gone = _blocking_roles(previous_verdicts) - _blocking_roles(candidate_verdicts)
                if gone:
                    errors.append(f"A blocking role cannot leave the roster: {', '.join(sorted(gone))}")
        # A fix-it approval: the plan was approved, then a `REVISE` finding was corrected in the text. The hash moves and the verdicts stay, bound to what the lanes read, with the move recorded as one more entry in `fixes`.
        previous_fixes = previous.get("fixes", [])
        candidate_fixes = candidate.get("fixes", [])
        is_fix = (
            previous_status == "Approved"
            and candidate_status == "Approved"
            and previous.get("phase") == "reviewing"
            and candidate.get("phase") == "reviewing"
            and previous.get("round") == candidate.get("round")
            and previous_verdicts == candidate_verdicts
            and isinstance(previous_fixes, list)
            and isinstance(candidate_fixes, list)
            and len(candidate_fixes) == len(previous_fixes) + 1
            and candidate_fixes[:-1] == previous_fixes
            and isinstance(candidate_fixes[-1], dict)
            and candidate_fixes[-1].get("from") == previous_plan.get("review_sha256")
            and candidate_fixes[-1].get("to") == candidate_plan.get("review_sha256")
        )
        if is_fix:
            standing = previous.get("findings") if isinstance(previous.get("findings"), list) else []
            fixed = candidate_fixes[-1].get("findings") if isinstance(candidate_fixes[-1].get("findings"), list) else []
            remaining = list(standing)
            for item in fixed:
                if item in remaining:
                    remaining.remove(item)
                else:
                    errors.append("A fix may name only a finding the approval stood over")
            if candidate.get("findings") != remaining:
                errors.append("A fix moves exactly the findings it names out of the standing list")
        elif candidate_fixes != previous_fixes:
            errors.append("`fixes` changes only by a fix after approval")
        if previous.get("planner") != candidate.get("planner"):
            errors.append("Transition cannot change planner")
        # The waiver is written once, by the approval it rides on, and lasts until the round it was given in ends.
        if opens_round and "review_waiver" in candidate:
            errors.append("Opening a round drops `review_waiver`: the waiver answered the round it was given in")
        if previous.get("review_waiver") != candidate.get("review_waiver"):
            dropped_by_open = opens_round and "review_waiver" not in candidate
            written_by_approval = (
                "review_waiver" not in previous
                and candidate_status == "Approved"
                and candidate.get("phase") == "reviewing"
                and previous.get("phase") == "reviewing"
                and previous.get("round") == candidate.get("round")
                and not previous.get("fixes")
            )
            if not (written_by_approval or dropped_by_open):
                errors.append("`review_waiver` is written once, by `approve --waive-review`, and is dropped only by opening the next round")
        # Priming can be turned on when a round opens, never off, and the round it took effect from is the one that opened.
        if previous.get("primed") != candidate.get("primed") or previous.get("primed_from") != candidate.get("primed_from"):
            turned_on = (
                opens_round
                and "primed" not in previous
                and "primed_from" not in previous
                and candidate.get("primed") is True
                and candidate.get("primed_from") == candidate.get("round")
            )
            if not turned_on:
                errors.append("`primed` can only be turned on, when a round opens, with `primed_from` the round that opens")
        if previous.get("max_rounds") != candidate.get("max_rounds"):
            raised = (
                opens_round
                and type(previous.get("max_rounds")) is int
                and type(candidate.get("max_rounds")) is int
                and candidate["max_rounds"] > previous["max_rounds"]
            )
            if not raised:
                errors.append("`max_rounds` can only be raised, when a round opens")
        if (
            opens_round
            and type(candidate.get("max_rounds")) is int
            and type(candidate.get("round")) is int
            and candidate["round"] > candidate["max_rounds"]
        ):
            errors.append(f"Round {candidate['round']} exceeds --max-rounds {candidate['max_rounds']}; stop unapproved, or raise the bound when opening")
        previous_has_blocker = previous_has_block or bool(previous.get("findings"))
        # An approval already stamped on this round and hash may be restated: the verdict words and the findings it stands over are replaced together, and the coherence and deferral rules bind the restatement as they bound the first.
        approval_standing = (
            previous.get("phase") == "reviewing"
            and candidate.get("phase") == "reviewing"
            and previous.get("round") == candidate.get("round")
            and previous_plan.get("review_sha256") == candidate_plan.get("review_sha256")
            and isinstance(previous_verdicts, dict)
            and any(value is not None for value in previous_verdicts.values())
        )
        # Keyed on `phase` and not on `Status`. What must not happen is a plan reaching reviewers
        # while a finding against it is unresolved, and `phase` is the field that says whether
        # reviewers are reading. Keying it on `Status` also fixed the meaning of that field to
        # "did the last round block", which is not what a reader of the artifact needs from it.
        if candidate.get("phase") != "reviewing" and any(
            value is not None for value in (candidate.get("verdicts") or {}).values()
        ):
            # A verdict is a statement about a round under review. Recorded anywhere else it is a
            # `PASS` with no gate behind it, which `Status` being free text can no longer catch.
            errors.append("Verdicts can only be recorded in a reviewing phase")
        if previous_has_blocker and candidate.get("phase") == "reviewing" and not approval_standing and not is_fix:
            errors.append(
                "A recorded BLOCK or uncleared finding cannot enter a reviewing phase"
            )
        if (
            previous_has_blocker
            and previous_plan.get("review_sha256")
            == candidate_plan.get("review_sha256")
            and not candidate.get("findings")
        ):
            errors.append("Findings can only be cleared by a review-content change")
        if previous.get("phase") != "reviewing" and candidate.get("phase") == "reviewing":
            opens_fresh_round = (
                isinstance(previous.get("round"), int)
                and candidate.get("round") == previous.get("round") + 1
                and _empty_roster(candidate.get("verdicts"))
                and candidate.get("findings") == []
            )
            if not opens_fresh_round:
                errors.append(
                    "Entering a reviewing phase must advance to a fresh round with empty verdicts"
                )
        if candidate_status == "Approved" and not is_fix:
            if previous_has_blocker and not approval_standing:
                # Findings reach approval only through `approve --findings`, which writes them in the same transition that stamps the verdicts. Ones already standing were never answered.
                errors.append(
                    "Approval cannot overwrite a recorded BLOCK or uncleared finding"
                )
            if (
                previous.get("phase") != "reviewing"
                or candidate.get("phase") != "reviewing"
                or previous.get("round") != candidate.get("round")
                or not isinstance(candidate.get("round"), int)
                or candidate.get("round", 0) < 1
                or previous_plan.get("review_sha256")
                != candidate_plan.get("review_sha256")
            ):
                errors.append(
                    "Approval must transition from an official reviewing round"
                )
        if previous_plan.get("path") != candidate_plan.get("path"):
            errors.append("Transition cannot change the canonical plan path")
        previous_round = previous.get("round")
        candidate_round = candidate.get("round")
        if type(previous_round) is int and type(candidate_round) is int:
            if candidate_round < previous_round or candidate_round > previous_round + 1:
                errors.append("Round must remain stable or advance by one")
        if previous_plan.get("review_sha256") != candidate_plan.get("review_sha256") and not is_fix:
            verdicts = candidate.get("verdicts", {})
            if isinstance(verdicts, dict) and any(value is not None for value in verdicts.values()):
                errors.append("A changed plan hash must clear every previous verdict")
            if candidate_plan.get("status") == "Approved":
                errors.append("A changed plan hash cannot retain Approved status")
    if candidate.get("lifecycle") == "completed":
        previous_plan = previous.get("plan", {})
        if previous_plan.get("status") != "Approved":
            errors.append("Completion requires an Approved previous state")
        if candidate.get("plan", {}).get("review_sha256") != previous_plan.get("review_sha256"):
            errors.append("Completion receipt must retain the approved review hash")
        # `amendments` is in the list although no state holds it: a receipt closed with one would have no texts or diff beside the run, and only `amend` after close writes them.
        for key in ("fixes", "primed", "primed_from", "round", "planner", "amendments", "review_waiver"):
            if previous.get(key) != candidate.get(key):
                errors.append(f"Completion receipt must carry {key} as the approved state held it")
    return errors


def _load_json(path: Path) -> Dict[str, Any]:
    payload = json.loads(path.read_text())
    if not isinstance(payload, dict):
        raise ValueError("State must be a JSON object")
    return payload


def reconcile(state_path: Path) -> Dict[str, Any]:
    payload = _load_json(state_path)
    errors = validate_state(payload)
    if errors:
        return {
            "valid": False,
            "errors": _collapsed(errors),
            "plan_hash_matches": False,
            "input_hash_matches": False,
            "required_action": "repair the invalid saved state before resuming",
        }
    if payload["lifecycle"] in TERMINAL_LIFECYCLES:
        return {
            "valid": True,
            "errors": [],
            "plan_hash_matches": True,
            "input_hash_matches": True,
            "required_action": "terminal receipt requires no resume action",
        }
    plan_path = Path(payload["plan"]["path"])
    plan_matches = (
        plan_path.is_file()
        and sha256_file(plan_path) == payload["plan"]["artifact_sha256"]
        and review_sha256(plan_path) == payload["plan"]["review_sha256"]
    )
    reference = payload["input"]["reference"]
    input_matches = True
    if reference is not None:
        input_path = Path(reference)
        input_matches = input_path.is_file() and sha256_file(input_path) == payload["input"]["sha256"]
    if not plan_matches:
        action = "invalidate current verdicts and reassess the exact next action"
    elif not input_matches:
        action = "block and reassess the changed input before resuming"
    else:
        action = payload["next_action"]
    return {
        "valid": True,
        "errors": [],
        "plan_hash_matches": plan_matches,
        "input_hash_matches": input_matches,
        "required_action": action,
    }


def checkpoint(destination: Path, candidate_path: Path) -> None:
    candidate = _load_json(candidate_path)
    previous = _load_json(destination) if destination.exists() else {}
    # The waiver is the owner's, and the hook opens it only on `approve --waive-review`; a hand candidate would bypass that. Dropping it is the transition rules' to judge.
    if "review_waiver" in candidate and candidate.get("review_waiver") != previous.get("review_waiver"):
        raise ValueError("checkpoint cannot write `review_waiver`: it is recorded by `approve --waive-review` in a turn the owner opened with `/kein:cancel --complete <reason>`")
    _commit(destination, candidate)


_HELD_LOCKS: set = set()


@contextlib.contextmanager
def _run_lock(run_dir: Path):
    """Serialise what reads a run's filed reports against what ends the run on them.

    `file-report` holds it from its read of the state through the link of its report, and `abort` and any route to an aborted receipt hold it from the evidence check through the replace of `state.json`. Without it a lane that read the live state before the replace could link its report after the check, leaving a receipt marked `unreviewed` beside a filed report. The lock is an `flock` on the run directory itself, so it creates no file and a wrong path fails with the directory's own error. Held per process, so the nested call of one writer by another does not wait on itself.
    """
    key = os.path.abspath(run_dir)
    if key in _HELD_LOCKS:
        yield
        return
    descriptor = os.open(key, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        _HELD_LOCKS.add(key)
        try:
            yield
        finally:
            _HELD_LOCKS.discard(key)
    finally:
        os.close(descriptor)


def _commit(destination: Path, candidate: Dict[str, Any]) -> None:
    if candidate.get("lifecycle") == "aborted" and destination.parent.is_dir():
        with _run_lock(destination.parent):
            _commit_locked(destination, candidate)
        return
    _commit_locked(destination, candidate)


def _commit_locked(destination: Path, candidate: Dict[str, Any]) -> None:
    previous = _load_json(destination) if destination.exists() else None
    errors = validate_transition(previous, candidate)
    if errors:
        raise ValueError(_refusal_text(errors))
    if candidate["lifecycle"] == "aborted" and candidate.get("unreviewed") is True and not _run_dir_unreviewed(destination.parent):
        raise ValueError(UNREVIEWED_REFUSAL)
    if previous is not None and previous.get("lifecycle") == "completed" and candidate["lifecycle"] == "completed":
        # `validate_transition` let only an amendment through, so what is left is the evidence it leaves beside the run, on every route to it.
        evidence = _amendment_evidence_errors(destination, previous, candidate)
        if evidence:
            raise ValueError(_refusal_text(evidence))
    if candidate["lifecycle"] in NONTERMINAL_LIFECYCLES | {"completed"}:
        plan_path = Path(candidate["plan"]["path"])
        plan_errors = validate_plan(plan_path)
        if plan_errors:
            raise ValueError(_refusal_text(plan_errors))
        if candidate["lifecycle"] in NONTERMINAL_LIFECYCLES:
            parsed = parse_plan_text(plan_path.read_text())
            if parsed["status"] != candidate["plan"]["status"]:
                raise ValueError("State plan status does not match the artifact")
        if sha256_file(plan_path) != candidate["plan"]["artifact_sha256"]:
            raise ValueError("State artifact_sha256 does not match the plan")
        if review_sha256(plan_path) != candidate["plan"]["review_sha256"]:
            raise ValueError("State review_sha256 does not match the plan")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=destination.parent,
            prefix=f".{destination.name}-",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(candidate, temporary_file, indent=2, sort_keys=True)
            temporary_file.write("\n")
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


SLUG_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


def mint_run_dir(run_root: Path, slug: str) -> Path:
    """Build the run directory name so the caller does not have to read a clock.

    `run_id` is the directory name, so the lead was left assembling `<YYMMDD-HHMMSS>-<slug>` in
    the shell -- which is a compound command, and a worktree-isolated session refuses those.
    Both measured runs hit that refusal at this exact step and split it into three calls.
    """
    if not SLUG_PATTERN.match(slug):
        raise ValueError("Slug must start alphanumeric and hold only letters, digits, dot, dash, underscore")
    return run_root / f"{datetime.now().astimezone():%y%m%d-%H%M%S}-{slug}"


def _refresh(candidate: Dict[str, Any]) -> None:
    """The artifact is the authority on its own status and content.

    Every field here is readable from the plan file, so asking the caller for it only creates a
    way for the recorded state and the file to disagree -- which is exactly what the three checks
    in `_commit` existed to catch. Read them instead.
    """
    plan_path = Path(candidate["plan"]["path"])
    candidate["plan"]["status"] = parse_plan_text(plan_path.read_text())["status"]
    candidate["plan"]["artifact_sha256"] = sha256_file(plan_path)
    candidate["plan"]["review_sha256"] = review_sha256(plan_path)


def _advance(destination: Path, mutate, next_action: Optional[str], default_action: str) -> None:
    state = _load_json(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    candidate = copy.deepcopy(state)
    _refresh(candidate)
    mutate(candidate)
    candidate["next_action"] = next_action or default_action
    _commit(destination, candidate)


def start(destination: Path, plan: Path, summary: str, lanes: List[str],
          reference: Optional[Path], working_directory: Path, repository: Path,
          next_action: Optional[str], primed: bool = False, max_rounds: Optional[int] = None,
          flow: Optional[Dict[str, Any]] = None, planner: Optional[str] = None) -> None:
    if destination.exists():
        raise ValueError(f"{destination} already exists; a run is started once")
    digest = sha256_file(reference) if reference is not None else hashlib.sha256(summary.encode("utf-8")).hexdigest()
    candidate = {
        "schema_version": SCHEMA_VERSION,
        "workflow": "ralplan",
        "run_id": destination.parent.name,
        "lifecycle": "active",
        "working_directory": str(working_directory),
        "repository": str(repository),
        "input": {
            "reference": str(reference) if reference is not None else None,
            "summary": summary,
            "sha256": digest,
        },
        "plan": {"path": os.path.abspath(plan), "status": "", "artifact_sha256": "", "review_sha256": ""},
        "phase": "drafted",
        "round": 0,
        "verdicts": {lane: None for lane in lanes},
        "findings": [],
        "closure": [],
        "next_action": next_action or "dispatch round 1 fresh reviewers",
    }
    if primed:
        candidate["primed"] = True
    if max_rounds is not None:
        candidate["max_rounds"] = max_rounds
    if flow is not None:
        candidate["flow"] = flow
    if planner is not None:
        candidate["planner"] = planner
    _refresh(candidate)
    _commit(destination, candidate)


def open_round(destination: Path, lanes: Optional[List[str]], next_action: Optional[str],
               max_rounds: Optional[int] = None, primed: bool = False) -> None:
    state = _load_json(destination)
    upcoming = state.get("round", 0) + 1 if isinstance(state.get("round"), int) else 1
    if primed and state.get("primed") is True:
        raise ValueError("the run is already primed; open the round without --primed")
    if primed and upcoming < 2:
        raise ValueError("round 1 has no earlier round to prime from; pass --primed when opening a later round")

    def mutate(candidate: Dict[str, Any]) -> None:
        if max_rounds is not None:
            candidate["max_rounds"] = max_rounds
        if primed:
            candidate["primed"] = True
            candidate["primed_from"] = upcoming
        candidate["phase"] = "reviewing"
        candidate["round"] = upcoming
        candidate["verdicts"] = {lane: None for lane in (lanes or candidate["verdicts"])}
        candidate["findings"] = []
        # A waiver answers the round it was given in; the next round's approval is a new one.
        candidate.pop("review_waiver", None)

    default = f"await round {upcoming} lane verdicts"
    if primed:
        default = f"dispatch round {upcoming}: a lane that filed findings in round {upcoming - 1} may be primed, handed round-{upcoming - 1}-plan.md and round-{upcoming - 1}-findings.json as history, and round-{upcoming - 1}-briefing.md if you wrote one, never as what to check; every other lane is fresh; then await the verdicts"
    _advance(destination, mutate, next_action, default)


# A lane files its report with `file-report`, which writes only the report; `block`, `approve` and `fix` read the round's reports when no lead-written file is given.
REPORT_FIELDS = ("verdict", "plan_sha256", "findings", "uncertainty")
# The lead's dispositions, which a lane's report may not carry: they are added by reference, never typed into a lane's words.
DEFERRAL_REFERENCE_FIELDS = frozenset({"finding", "reason", "caught_by"})


def _round_dir(destination: Path, state: Dict[str, Any]) -> Path:
    return _lane_reports.reports_dir(destination.parent) / f"round-{state.get('round')}"


def _filed(destination: Path, state: Dict[str, Any]) -> List[Path]:
    return _lane_reports.current_reports(_round_dir(destination, state))


def _reviewing_state(destination: Path, what: str) -> Dict[str, Any]:
    state = _load_json(destination)
    if state.get("lifecycle") not in NONTERMINAL_LIFECYCLES or state.get("phase") != "reviewing":
        raise ValueError(f"{what} needs a run in the reviewing phase; this one is {state.get('lifecycle')} in {state.get('phase') or 'no phase'}")
    return state


def _lane_of(state: Dict[str, Any], lane: str) -> str:
    if lane not in state["verdicts"]:
        raise ValueError(f"{lane} is not in the roster: {', '.join(state['verdicts'])}")
    return lane


def file_report(destination: Path, lane: str, text: str) -> str:
    with _run_lock(destination.parent):
        return _file_report(destination, lane, text)


def _file_report(destination: Path, lane: str, text: str) -> str:
    """Validate a lane's report with the validators `block` and `approve` run, write it beside the run, and return the one summary line.

    Nothing here reads or writes `state.json` for writing, so concurrent lanes never contend for a state write. The lane's words are stored as written, with `lane` filled in; a deferral is the lead's disposition and is refused here.
    """
    state = _reviewing_state(destination, "file-report")
    _lane_of(state, lane)
    report = _lane_reports.extract_report(text)
    if set(report) != set(REPORT_FIELDS):
        raise ValueError(f"the report must use exactly the fields {', '.join(REPORT_FIELDS)}; it has {', '.join(sorted(report))}")
    if not isinstance(report["verdict"], str) or report["verdict"] not in VERDICT_VALUES:
        raise ValueError(f"verdict must be one of {', '.join(sorted(VERDICT_VALUES))}")
    if report["plan_sha256"] != state["plan"]["review_sha256"]:
        raise ValueError("the plan moved since the lane read it: plan_sha256 is not this round's review hash; do not copy the hash from state.json, the lane read another text and the lead re-dispatches it")
    uncertainty = report["uncertainty"]
    if not isinstance(uncertainty, list) or not all(isinstance(item, str) for item in uncertainty):
        raise ValueError("uncertainty must be a list of strings")
    raw = report["findings"]
    if not isinstance(raw, list):
        raise ValueError("Findings must be a list")
    findings: List[Any] = []
    for index, item in enumerate(raw):
        if isinstance(item, dict) and "deferral" in item:
            raise ValueError(f"Finding {index} carries a deferral: a deferral is the lead's disposition, added with `approve --deferrals`, and a lane does not file one")
        if isinstance(item, dict) and item.get("lane", lane) != lane:
            raise ValueError(f"Finding {index} names lane {item.get('lane')}, not {lane}")
        findings.append({"lane": lane, **item} if isinstance(item, dict) else item)
    errors = _validate_findings(findings)
    if not errors:
        errors = _verdict_coherence({lane: {"verdict": report["verdict"]}}, findings)
    if errors:
        raise ValueError(_refusal_text(errors))
    stored = {"lane": lane, "verdict": report["verdict"], "plan_sha256": report["plan_sha256"], "findings": findings, "uncertainty": uncertainty}
    _lane_reports.write_new(_lane_reports.report_path(_round_dir(destination, state), lane), json.dumps(stored, indent=2) + "\n")
    blocking = sum(1 for item in findings if item.get("blocking") is not None)
    return f"{lane} {report['verdict']} findings={len(findings)} blocking={blocking}"


def reopen_lane(destination: Path, lane: str) -> None:
    state = _reviewing_state(destination, "reopen-lane")
    _lane_of(state, lane)
    _lane_reports.reopen(_lane_reports.report_path(_round_dir(destination, state), lane))


def _read_reports(destination: Path, state: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Each roster lane's current report for the state's round, in roster order, and nothing for a lane that filed none."""
    round_dir = _round_dir(destination, state)
    reports: Dict[str, Dict[str, Any]] = {}
    for lane in state["verdicts"]:
        path = _lane_reports.report_path(round_dir, lane)
        if path.exists():
            reports[lane] = json.loads(path.read_text())
    return reports


def _filed_findings(destination: Path, state: Dict[str, Any], plan_path: Path) -> Dict[str, List[Dict[str, Any]]]:
    """The findings by lane of the round's filed reports, each at this round's review hash and every blocking lane filed. An advisory lane that filed nothing is skipped."""
    digest = review_sha256(plan_path)
    reports = _read_reports(destination, state)
    by_lane: Dict[str, List[Dict[str, Any]]] = {}
    for lane in state["verdicts"]:
        parsed = _parse_lane(lane)
        if lane not in reports:
            if parsed is not None and not parsed[2]:
                raise ValueError(f"{lane} has not filed for round {state.get('round')}")
            continue
        if reports[lane].get("plan_sha256") != digest:
            raise ValueError(f"{lane}'s report was read at another plan text: the plan moved since the lane read it")
        by_lane[lane] = reports[lane]["findings"]
    return by_lane


def _resolve_reference(by_lane: Dict[str, List[Dict[str, Any]]], reference: Any) -> Dict[str, Any]:
    if not isinstance(reference, str) or "#" not in reference:
        raise ValueError(f"{reference!r} is not <lane key>#<index>")
    lane, _, index = reference.rpartition("#")
    if lane not in by_lane or not index.isdigit() or int(index) >= len(by_lane[lane]):
        raise ValueError(f"{reference} names no filed finding")
    return by_lane[lane][int(index)]


def _flatten(by_lane: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    return [finding for findings in by_lane.values() for finding in findings]


def _load_deferrals(path: Path) -> List[Dict[str, Any]]:
    payload = json.loads(path.read_text())
    if isinstance(payload, dict) and "deferrals" in payload:
        payload = payload["deferrals"]
    if not isinstance(payload, list) or not all(isinstance(item, dict) for item in payload):
        raise ValueError("Deferrals must be a JSON array of objects, or an object carrying one under `deferrals`")
    return payload


def _attach_deferrals(by_lane: Dict[str, List[Dict[str, Any]]], deferrals: List[Dict[str, Any]]) -> None:
    for entry in deferrals:
        extra = sorted(set(entry) - DEFERRAL_REFERENCE_FIELDS - {"agreed_by"})
        missing = sorted(DEFERRAL_REFERENCE_FIELDS - set(entry))
        if extra or missing:
            raise ValueError(f"A deferral reference is {{finding, reason, caught_by[, agreed_by]}}; it has {', '.join(sorted(entry))}")
        finding = _resolve_reference(by_lane, entry["finding"])
        if "deferral" in finding:
            raise ValueError(f"{entry['finding']} is already deferred")
        if finding.get("blocking") is None:
            raise ValueError(f"{entry['finding']} names no blocking ground, so there is nothing to defer: it is carried, not deferred")
        deferral = {"reason": entry["reason"], "caught_by": entry["caught_by"]}
        if "agreed_by" in entry:
            deferral["agreed_by"] = entry["agreed_by"]
        finding["deferral"] = deferral


def block(destination: Path, findings_path: Optional[Path], next_action: Optional[str]) -> None:
    state = _load_json(destination)
    plan_path = Path(state["plan"]["path"])
    filed = _filed(destination, state)
    if filed and findings_path is not None:
        raise ValueError(f"reports are filed for round {state.get('round')}: drop --findings, the filed reports are this round's findings and a typed copy would replace a lane's words")
    if findings_path is not None:
        findings = _load_findings(findings_path)
    elif filed:
        findings = _flatten(_filed_findings(destination, state, plan_path))
    else:
        raise ValueError(f"no lane has filed for round {state.get('round')}: have the lanes `file-report`, or pass --findings with the findings you wrote")
    # At the bound the run stops rather than revising: nothing is approved by running out of rounds, and whether to go on is the owner's call.
    at_bound = type(state.get("max_rounds")) is int and state.get("round") == state["max_rounds"]
    if at_bound and parse_plan_text(plan_path.read_text())["status"] != "Draft":
        raise ValueError(f"--max-rounds {state['max_rounds']} is reached: set the plan's Status to Draft first, so the stop this records is the one the artifact shows")
    # The text this round reviewed and what it found, beside the run: the only copy a primed reader has once Planner revises the plan, since lanes read the file rather than a pasted package.
    run_dir = destination.parent
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"round-{state.get('round')}-plan.md").write_text(plan_path.read_text())
    (run_dir / f"round-{state.get('round')}-findings.json").write_text(json.dumps(findings, indent=2) + "\n")

    def mutate(candidate: Dict[str, Any]) -> None:
        candidate["phase"] = "blocked" if at_bound else "revising"
        candidate["findings"] = findings
        candidate["verdicts"] = {lane: None for lane in candidate["verdicts"]}

    default = (
        f"--max-rounds {state.get('max_rounds')} reached with a BLOCK standing: report the standing findings and stop; continuing takes a revision and `open --max-rounds <higher>`"
        if at_bound else "revise the same artifact yourself" if state.get("planner") == "lead" else "ask Planner to revise the same artifact"
    )
    _advance(destination, mutate, next_action, default)


def revised(destination: Path, closure_path: Optional[Path], next_action: Optional[str]) -> None:
    """`revised` is the only writer of `closure`, and it writes on every call.

    The check judges one revision against the findings it answered, so a later revision makes an
    earlier disposition stale for the same reason a content change clears every verdict. Calling
    without `--closure` therefore records that this revision was not checked, rather than leaving
    the previous one standing over text it never read.
    """
    state = _load_json(destination)
    upcoming = state.get("round", 0) + 1 if isinstance(state.get("round"), int) else 1
    closure = _load_findings(closure_path, "closure") if closure_path is not None else []

    def mutate(candidate: Dict[str, Any]) -> None:
        candidate["phase"] = "drafted"
        candidate["findings"] = []
        candidate["closure"] = closure

    # This transition is where the round's findings leave the state, and the fresh lanes about to be
    # dispatched are forbidden from seeing them, so it is the last point anything can say they exist.
    # The file beside the run is the only surviving copy and nothing reads it back; a lead who does
    # not open it has no way to tell a finding's second appearance from its first.
    _advance(destination, mutate, next_action,
             f"dispatch round {upcoming}: fresh reviewers{', or on this primed run a lane that filed findings last round, handed round-' + str(upcoming - 1) + '-plan.md and its findings as history, and round-' + str(upcoming - 1) + '-briefing.md if you wrote one, never as what to check' if state.get('primed') is True else ''}; every earlier round's findings stay beside the run, so read them before treating a finding as new, and `revised --closure` records a closure checker's per-item disposition of them")


def approve(destination: Path, overrides: Dict[str, str], findings_path: Optional[Path],
            next_action: Optional[str], deferrals_path: Optional[Path] = None, waive_review: Optional[str] = None) -> None:
    """Approval is the one transition that may stand over findings, so it is the one that writes them.

    `--findings` carries what the approved plan is standing over: a lane's `REVISE` items, and any `BLOCK` item the lead is deferring.
    Validation refuses a blocking ground with no deferral beside it, so the escape hatch costs a written reason and a named catcher rather than a silent word.

    The verdict word is arithmetic over those findings -- `BLOCK` over a ground, `REVISE` over findings, `PASS` over none -- so it is derived here rather than defaulted. The first run to carry findings into an approval got `PASS` stamped over them by the old default and had no transition left that could say `REVISE`.
    `--verdict` still overrides one lane, and the override is checked against the same findings in the same commit.
    """
    state = _load_json(destination)
    if state.get("phase") != "reviewing" or not isinstance(state.get("round"), int) or state["round"] < 1:
        raise ValueError("Approval must transition from an official reviewing round")
    if state.get("fixes"):
        raise ValueError("An approval is not restated after a fix: the lanes read the text before it, and a fix is recorded only once the lead has read its diff")
    if waive_review is not None and not waive_review.strip():
        raise ValueError("--waive-review needs the owner's reason")
    if waive_review is not None and "review_waiver" in state:
        raise ValueError("the owner's review waiver is already recorded on this run")
    plan_status = parse_plan_text(Path(state["plan"]["path"]).read_text())["status"]
    if plan_status != "Approved":
        # Checked before anything is written. An approval recorded under another `Status` leaves `reconcile` offering the receipt for a plan the artifact does not show approved, and the first command to refuse is `fix` or `close`, one step after the cause.
        reading = "the plan's Status line reads `" + plan_status + "`" if plan_status else "the plan has no valid Status line"
        raise ValueError(f"approve records an approval and {reading}: set the plan's Status line to Approved first (`Status: Approved — <who agreed, and when>`), then run approve again. Nothing was written")
    filed = _filed(destination, state)
    if filed:
        # The round's filed reports are the findings, and the lead adds only its own dispositions to them by reference.
        if findings_path is not None:
            raise ValueError(f"reports are filed for round {state['round']}: drop --findings, the filed reports are this round's findings; defer a finding with --deferrals")
        by_lane = _filed_findings(destination, state, Path(state["plan"]["path"]))
        if deferrals_path is not None:
            _attach_deferrals(by_lane, _load_deferrals(deferrals_path))
        findings = _flatten(by_lane)
    else:
        if deferrals_path is not None:
            raise ValueError(f"--deferrals refers to filed reports, and none is filed for round {state['round']}")
        findings = _load_findings(findings_path) if findings_path is not None else []

    def mutate(candidate: Dict[str, Any]) -> None:
        digest = candidate["plan"]["review_sha256"]
        stamped = _now()
        for lane in candidate["verdicts"]:
            parsed = _parse_lane(lane)
            if parsed is not None and parsed[2] and lane not in overrides:
                continue
            candidate["verdicts"][lane] = {
                "lane": lane,
                "verdict": overrides.get(lane, _derived_verdict(lane, findings)),
                "plan_sha256": digest,
                "reviewed_at": stamped,
            }
        candidate["findings"] = findings
        if waive_review is not None:
            candidate["review_waiver"] = {"reason": waive_review}

    _advance(destination, mutate, next_action, "compact to the completed receipt")


def fix(destination: Path, findings_path: Optional[Path], next_action: Optional[str], fixed_references: Optional[List[str]] = None) -> None:
    """Approve over a corrected `REVISE` finding without another round.

    The lanes' verdicts stay bound to the text they read; the plan moves to the corrected text, and the move is recorded with the findings it answered, which leave the standing list. The lead reads the diff -- no lane reviews a fix, because the finding never touched whether the plan could be approved. Under `--planner lead` the lead is the author, so a fix needs the owner's `review_waiver` instead.
    """
    state = _load_json(destination)
    if state.get("planner") == "lead" and "review_waiver" not in state:
        raise ValueError("--planner lead carries REVISE findings as they stand; a lead-authored plan is fixed after approval only when the owner waived the fix's review with `/kein:cancel --complete <reason>`")
    if state.get("plan", {}).get("status") != "Approved":
        raise ValueError("A fix follows an approval; approve first, with the findings it stands over")
    if (findings_path is None) == (not fixed_references):
        raise ValueError("fix takes either --findings with the findings it answered, or --fixed <lane key>#<index> for each finding of the approving round's reports")
    if fixed_references:
        # The reports hold the findings as approval stored them, and each is bound to the text the lane read, so the review hash is not asked of them again.
        reports = _read_reports(destination, state)
        by_lane = {lane: report["findings"] for lane, report in reports.items()}
        fixed = [_resolve_reference(by_lane, reference) for reference in fixed_references]
    else:
        fixed = _load_findings(findings_path)
    reviewed = state["plan"]["review_sha256"]

    def mutate(candidate: Dict[str, Any]) -> None:
        remaining = list(candidate.get("findings", []))
        for item in fixed:
            if item in remaining:
                remaining.remove(item)
        candidate["findings"] = remaining
        candidate["fixes"] = list(candidate.get("fixes", [])) + [
            {"from": reviewed, "to": candidate["plan"]["review_sha256"], "findings": fixed}
        ]

    _advance(destination, mutate, next_action, "compact to the completed receipt")


APPROVED_PLAN = "approved-plan.md"
AMENDMENTS_DIR = "amendments"


def _text_review_sha256(text: str) -> str:
    return hashlib.sha256(review_text(text).encode("utf-8")).hexdigest()


def _amendment_standing_errors(destination: Path, receipt: Dict[str, Any]) -> List[str]:
    """Why this receipt is not one whose plan may be amended now: the plan's Status line, or another run deciding the plan.

    The Status line is not touched by an amendment and must already read `Approved`: the review hash leaves it out, so setting it is not an edit to record. A plan left reading `Draft` or `In Review` has either lost its approval or had a re-review run abort over it, and only the lead can tell which.
    """
    destination = Path(os.path.abspath(destination))
    plan_path = Path(receipt["plan"]["path"])
    try:
        status = parse_plan_text(plan_path.read_text())["status"]
    except (OSError, UnicodeError) as error:
        return [f"{plan_path} cannot be read ({error})"]
    if status != "Approved":
        return [
            f"the plan's Status reads `{status or 'no valid line'}`, and an amendment follows an Approved plan: set the line back to the one the approval wrote, which {destination.parent / APPROVED_PLAN} holds for a run closed after this command existed, "
            "when every later run on the plan is an unreviewed abort, since that approval still stands, and otherwise the approval no longer stands and the plan needs ralplan again"
        ]
    matches, refusal, _ = plan_runs(plan_path, destination.parent.parent)
    if refusal is not None:
        return [refusal]
    live = [item for item in matches if item.get("lifecycle") in NONTERMINAL_LIFECYCLES]
    if live:
        return [f"{live[0].get('run_id')} is a ralplan run on this plan that is {live[0].get('lifecycle')}: its review is still open, so an amendment does not apply"]
    decisive = decisive_receipt(matches)
    if decisive is None or decisive.get("run_id") != receipt.get("run_id"):
        other = decisive.get("run_id") if decisive is not None else "no run"
        return [f"{other} is the run that decides this plan, not {receipt.get('run_id')}: amend that receipt, or run ralplan again"]
    return []


def _amendment_evidence_errors(destination: Path, previous: Dict[str, Any], candidate: Dict[str, Any]) -> List[str]:
    """What an amendment leaves beside the run, on every route to it, and the standing it needs.

    The newest entry's number `k` names `amendments/<k>-before.md`, `<k>-after.md` and `<k>.diff`; the two texts must hash to the entry's `from` and `to`. `amend` writes them and then commits, and `checkpoint` is held to the same, so a recorded amendment always has its texts and diff.
    """
    destination = Path(os.path.abspath(destination))
    entries = candidate.get("amendments")
    if not isinstance(entries, list) or not entries or not isinstance(entries[-1], dict):
        return ["an amendment needs an amendments entry"]
    entry = entries[-1]
    number = len(entries)
    directory = destination.parent / AMENDMENTS_DIR
    errors: List[str] = []
    for suffix, key in (("before", "from"), ("after", "to")):
        path = directory / f"{number}-{suffix}.md"
        try:
            text = path.read_text()
        except FileNotFoundError:
            errors.append(f"amendment {number} needs {path}")
            continue
        except (OSError, UnicodeError) as error:
            errors.append(f"amendment {number}: {path} cannot be read ({error})")
            continue
        if _text_review_sha256(text) != entry.get(key):
            errors.append(f"amendment {number}: {path} hashes to {_text_review_sha256(text)}, not the entry's `{key}` {entry.get(key)}")
    if not (directory / f"{number}.diff").is_file():
        errors.append(f"amendment {number} needs {directory / f'{number}.diff'}")
    return errors + _amendment_standing_errors(destination, candidate)


def amend(destination: Path, reason: str, before_path: Optional[Path]) -> str:
    """Record a mechanical edit to the approved plan on its closed run, and return the line to print.

    The lead judged that the edit changes no decision, scope, task, acceptance criterion or evidence claim; this command records that judgement with its reason and keeps the text before, the text after and their diff beside the run. Nothing here reads the diff, which is why `--planner lead` is refused: the author would be the only reader of its own edit.
    """
    destination = Path(os.path.abspath(destination))
    state = _load_json(destination)
    errors = validate_state(state)
    if errors:
        raise ValueError(f"amend needs a valid completed receipt; this state does not validate ({errors[0]})")
    if state.get("lifecycle") != "completed":
        hint = "a live run takes `fix` after approval, or a new round" if state.get("lifecycle") in NONTERMINAL_LIFECYCLES else "an aborted run approved nothing"
        raise ValueError(f"amend needs a completed receipt; this run is {state.get('lifecycle')} ({hint})")
    if state.get("planner") == "lead":
        raise ValueError("--planner lead carries the plan as the lead wrote it; a lead-authored plan is not amended after approval, since the author would be the only reader of its own edit: an edit after close needs a new round on a new run")
    if not reason.strip():
        raise ValueError("--reason is blank: say what moved and why")
    plan_path = Path(state["plan"]["path"])
    if not plan_path.is_file():
        raise ValueError(f"the plan at {plan_path} is not a file")
    standing = _amendment_standing_errors(destination, state)
    if standing:
        raise ValueError(_refusal_text(standing))
    approved_hash = state["plan"]["review_sha256"]
    plan_errors = validate_plan(plan_path)
    if plan_errors:
        raise ValueError(_refusal_text(plan_errors))
    after_text = plan_path.read_text()
    after_hash = _text_review_sha256(after_text)
    if after_hash == approved_hash:
        raise ValueError("plan unchanged; nothing to amend")
    run_dir = destination.parent
    directory = run_dir / AMENDMENTS_DIR
    existing = state.get("amendments", [])
    number = len(existing) + 1
    before_text = None
    if before_path is not None:
        # An explicit file is used first and alone: the saved copies are not consulted in its place.
        before_text = Path(before_path).read_text()
        if _text_review_sha256(before_text) != approved_hash:
            raise ValueError(f"--before {before_path} hashes to {_text_review_sha256(before_text)}, not the approved review hash {approved_hash}")
    else:
        candidates = ([directory / f"{number - 1}-after.md"] if existing else []) + [run_dir / APPROVED_PLAN]
        for saved in candidates:
            try:
                text = saved.read_text()
            except (OSError, UnicodeError):
                continue
            if _text_review_sha256(text) == approved_hash:
                before_text = text
                break
        if before_text is None:
            raise ValueError(
                f"no saved copy of the approved text (review hash {approved_hash}) is beside the run: pass it with --before <file>; "
                f"it is usually recoverable with `git show <commit>:{plan_path}`, or from the latest {directory}/<k>-after.md"
            )
    directory.mkdir(parents=True, exist_ok=True)
    stamp = state.get("run_id")
    diff = list(difflib.unified_diff(
        before_text.splitlines(keepends=True), after_text.splitlines(keepends=True),
        fromfile=f"{stamp}@{approved_hash[:12]}", tofile=f"{stamp}@{after_hash[:12]}",
    ))
    (directory / f"{number}-before.md").write_text(before_text)
    (directory / f"{number}-after.md").write_text(after_text)
    diff_path = directory / f"{number}.diff"
    # A last line with no newline is marked the way diff(1) marks it, so an edit that only adds or removes the final newline is not recorded as two identical lines.
    diff_path.write_text("".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in diff))
    candidate = copy.deepcopy(state)
    candidate["plan"]["artifact_sha256"] = sha256_file(plan_path)
    candidate["plan"]["review_sha256"] = after_hash
    candidate["amendments"] = list(existing) + [{"at": _now(), "reason": reason.strip(), "from": approved_hash, "to": after_hash}]
    _commit(destination, candidate)
    # The first two lines are the file headers; a content line may itself start with `--` or `++`.
    body = diff[2:]
    added = sum(1 for line in body if line.startswith("+"))
    removed = sum(1 for line in body if line.startswith("-"))
    return f"{diff_path} +{added} -{removed}"


def complete(destination: Path) -> None:
    state = _load_json(destination)
    plan = state.get("plan", {})
    receipt = {
        "schema_version": SCHEMA_VERSION,
        "workflow": "ralplan",
        "run_id": state.get("run_id"),
        "lifecycle": "completed",
        "completed_at": _now(),
        "plan": {key: plan.get(key) for key in ("path", "artifact_sha256", "review_sha256")},
        "approvals": copy.deepcopy(state.get("verdicts", {})),
        "findings": copy.deepcopy(state.get("findings", [])),
    }
    for key in COMPLETED_OPTIONAL:
        if key in state:
            receipt[key] = copy.deepcopy(state[key])
    # The round the plan was approved at: the one piece of the run's account the artifact no longer carries.
    receipt["round"] = state.get("round")
    # The text this receipt vouches for, so a later `amend` has its before text without a git lookup. A `fix` may still move the text before this point, which is why `approve` saves nothing.
    plan_path = Path(plan["path"]) if isinstance(plan.get("path"), str) else None
    if plan_path is not None and plan_path.is_file():
        (destination.parent / APPROVED_PLAN).write_text(plan_path.read_text())
    _commit(destination, receipt)


def abort(destination: Path, reason: str) -> None:
    with _run_lock(destination.parent):
        _abort(destination, reason)


def _abort(destination: Path, reason: str) -> None:
    state = _load_json(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    receipt = {
        "schema_version": SCHEMA_VERSION,
        "workflow": "ralplan",
        "run_id": state.get("run_id"),
        "lifecycle": "aborted",
        "aborted_at": _now(),
        "reason": reason,
    }
    if "flow" in state:
        receipt["flow"] = copy.deepcopy(state["flow"])
    plan = state.get("plan")
    if isinstance(plan, dict) and plan.get("path") and plan.get("review_sha256"):
        receipt["plan"] = {"path": plan["path"], "review_sha256": plan["review_sha256"]}
    # Derived, never asked: a flag the caller passed would be the lead's word with nothing under it.
    if _state_unreviewed(state) and _run_dir_unreviewed(destination.parent):
        receipt["unreviewed"] = True
    _commit(destination, receipt)


# The answer to "is this plan approved" is the run root's own: every ralplan state or receipt under it that names the plan, whatever its lifecycle.
STATE_DIR_SCRIPT = Path(__file__).resolve().parents[3] / "libexec" / "ocs-state-dir"


def _default_run_root() -> Path:
    result = subprocess.run(["sh", str(STATE_DIR_SCRIPT), "runs/ralplan"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
    answer = result.stdout.strip()
    if result.returncode != 0 or not answer:
        raise ValueError(f"could not resolve the run root from {STATE_DIR_SCRIPT}: {result.stderr.strip() or 'no answer'}")
    return Path(answer)


def _plan_name_forms(plan_path: Path) -> List[bytes]:
    names = {os.path.basename(os.path.abspath(plan_path)), os.path.basename(os.path.realpath(plan_path))}
    forms = set()
    for name in names:
        if not name:
            continue
        forms.add(name.encode("utf-8", "surrogateescape"))
        forms.add(json.dumps(name)[1:-1].encode("ascii"))
    return sorted(forms)


def plan_runs(plan_path: Path, run_root: Path) -> Tuple[List[Dict[str, Any]], Optional[str], List[str]]:
    """The ralplan states under `run_root` that name the plan, a refusal when a state stands in the way of ruling on it, and notices for states skipped.

    A run root or a state whose bytes cannot be read is refused, because nothing shows that it does not name the plan. A state whose bytes read but do not parse as a JSON object is refused only when its bytes hold the plan's file name, raw or as `json.dumps` escapes it, and is otherwise skipped with a notice. A parsed object that names the plan and fails `validate_state` is refused, and one that does not name the plan is skipped without a notice.
    """
    wanted = os.path.realpath(plan_path)
    matches: List[Dict[str, Any]] = []
    notices: List[str] = []
    root = Path(run_root)
    try:
        entries = sorted(root.iterdir()) if root.exists() else []
    except OSError as error:
        return matches, f"{root} cannot be read ({error.strerror or error}), so no ralplan run on this plan can be ruled out", notices
    forms = _plan_name_forms(plan_path)
    for entry in entries:
        state_path = entry / "state.json"
        try:
            raw = state_path.read_bytes()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError as error:
            return matches, f"{state_path} cannot be read ({error.strerror or error}), so no ralplan run on this plan can be ruled out", notices
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            payload = None
        if not isinstance(payload, dict):
            if any(form in raw for form in forms):
                return matches, f"{state_path} cannot be parsed as a run state and may name this plan, so the plan cannot be ruled approved: repair or remove it", notices
            notices.append(f"{state_path} cannot be parsed and does not mention {os.path.basename(os.path.abspath(plan_path))}; skipped")
            continue
        plan = payload.get("plan")
        named = plan.get("path") if isinstance(plan, dict) else None
        if payload.get("workflow") != "ralplan" or not isinstance(named, str) or os.path.realpath(named) != wanted:
            continue
        problems = validate_state(payload)
        if problems:
            return matches, f"{state_path} is a ralplan state on this plan that does not validate ({problems[0]}), so the plan cannot be ruled approved", notices
        matches.append(payload)
    return matches, None, notices


def decisive_receipt(matches: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The terminal receipt that decides a plan among `matches`, the validated states that name it, or None when none is terminal.

    It is the latest by the timezone-aware stamp each lifecycle requires, because a run id does not always carry a time, and an aborted receipt wins a tie on the stamp. A receipt aborted with `unreviewed` is passed over while any other terminal receipt exists, because no lane read that run and it has nothing to say against an earlier approval; when every terminal receipt is such an abort, the latest of them decides, and it refuses like any aborted run.
    """
    terminal = []
    for item in matches:
        stamp = item.get("completed_at") if item.get("lifecycle") == "completed" else item.get("aborted_at")
        if item.get("lifecycle") in TERMINAL_LIFECYCLES and _valid_timestamp(stamp):
            terminal.append((datetime.fromisoformat(stamp), item))
    if not terminal:
        return None
    standing = [pair for pair in terminal if not (pair[1]["lifecycle"] == "aborted" and pair[1].get("unreviewed") is True)]
    return max(standing or terminal, key=lambda pair: (pair[0], pair[1]["lifecycle"] == "aborted"))[1]


def approved(plan_path: Path, run_root: Path) -> Optional[str]:
    """None when the plan may be executed as an approved one, else one line saying which run stands in the way and why.

    A plan no ralplan run names is not refused: nothing reviewed it and nothing is open. `plan_runs` says which states are read and which are refused or skipped, and a skipped state is noticed on stderr. Any nonterminal run is a review still open. Otherwise `decisive_receipt` picks the receipt that decides: it must be `completed` at the plan's current review hash.
    """
    matches, refusal, notices = plan_runs(plan_path, run_root)
    for notice in notices:
        print(notice, file=sys.stderr)
    if refusal is not None:
        return refusal
    live = [item for item in matches if item.get("lifecycle") in NONTERMINAL_LIFECYCLES]
    if live:
        item = live[0]
        return f"{item.get('run_id')} is a ralplan run on this plan that is {item.get('lifecycle')}: its review is still open, so the plan is not approved"
    latest = decisive_receipt(matches)
    if latest is None:
        return None
    if latest["lifecycle"] == "aborted":
        return f"{latest.get('run_id')} is the latest ralplan run on this plan and it is aborted, so the plan is not approved"
    if latest["plan"]["review_sha256"] != review_sha256(Path(plan_path)):
        # A lead-authored plan is never amended, so the route that is offered for any other is not offered for it.
        route = (
            "run ralplan again, or toss with --fsd" if latest.get("planner") == "lead"
            else f"a mechanical edit is recorded with ocs state ralplan amend {Path(run_root) / str(latest.get('run_id')) / 'state.json'} --reason <text>; any other edit needs ralplan again, or toss with --fsd"
        )
        return f"{latest.get('run_id')} is the latest ralplan run on this plan and it is completed, but the plan's text has changed since its approval: {route}"
    return None


def _load_findings(path: Path, key: str = "findings") -> List[Dict[str, Any]]:
    payload = json.loads(path.read_text())
    if isinstance(payload, dict) and key in payload:
        payload = payload[key]
    if not isinstance(payload, list):
        raise ValueError("Findings must be a JSON array, or an object carrying one under `findings`")
    return payload


def _resolve_start_destination(args: Any) -> Path:
    minted = args.run_root is not None or args.slug is not None
    if args.destination is not None and minted:
        raise ValueError("Pass a state.json path or --run-root with --slug, not both")
    if not minted:
        if args.destination is None:
            raise ValueError("start needs a state.json path, or --run-root with --slug")
        return args.destination
    if args.run_root is None or args.slug is None:
        raise ValueError("--run-root and --slug are used together")
    return mint_run_dir(args.run_root, args.slug) / "state.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_plan_parser = subparsers.add_parser("validate-plan", help="check a plan file's shape")
    validate_plan_parser.add_argument("path", type=Path)

    reconcile_parser = subparsers.add_parser("reconcile", help="check a state against its plan and input")
    reconcile_parser.add_argument("path", type=Path)

    checkpoint_parser = subparsers.add_parser(
        "checkpoint", help="promote a hand-authored candidate state"
    )
    checkpoint_parser.add_argument("destination", type=Path)
    checkpoint_parser.add_argument("candidate", type=Path)

    # One subcommand per transition the workflow actually makes.
    # Each builds the candidate from the saved state and the plan file and promotes it through the
    # same validation, so the caller supplies only what cannot be derived: the findings of a round,
    # and the free text of `next_action`.
    start_parser = subparsers.add_parser("start", help="first checkpoint of a run")
    start_parser.add_argument("destination", type=Path, nargs="?",
                              help="state.json path; omit and pass --run-root with --slug to have one named for you")
    start_parser.add_argument("--run-root", type=Path, default=None,
                              help="mint <run-root>/<YYMMDD-HHMMSS>-<slug>/state.json instead of naming it")
    start_parser.add_argument("--slug", default=None, help="run slug, used with --run-root")
    start_parser.add_argument("--plan", type=Path, required=True)
    start_parser.add_argument("--summary", required=True, help="prompt-safe task summary")
    start_parser.add_argument("--lanes", required=True, help="comma-separated roster, e.g. architect@claude,critic@claude")
    start_parser.add_argument("--input", type=Path, default=None, dest="reference", help="requirements path; omit to hash the summary instead")
    start_parser.add_argument("--working-directory", type=Path, default=None)
    start_parser.add_argument("--repository", type=Path, default=None)
    start_parser.add_argument("--primed", action="store_true",
                              help="after a revision, a lane that filed findings in the previous round may review the whole plan again, handed that round's text and findings as history, and the lead's change summary `round-<n>-briefing.md` if it wrote one, never as what to check, and its verdict counts")
    start_parser.add_argument("--max-rounds", type=int, default=None, dest="max_rounds",
                              help="stop unapproved when a BLOCK still stands at this round")
    start_parser.add_argument("--planner", choices=("lead",), default=None,
                              help="the lead writes the plan itself: a blocking lane's deferral needs that lane's agreement, and no fix follows approval unless the owner waives its review")
    start_parser.add_argument("--lead", action="store_true",
                              help="shorthand for --planner lead; a --planner naming another value is refused")
    flow_group = start_parser.add_mutually_exclusive_group()
    flow_group.add_argument("--flow", type=str, default=None, metavar="FSD_STATE",
                            help="join this fsd run (its state.json) instead of detecting one")
    flow_group.add_argument("--no-flow", action="store_true", dest="no_flow", help="do not join an fsd run")
    start_parser.add_argument("--next", dest="next_action", default=None)

    open_parser = subparsers.add_parser("open", help="open the next round")
    open_parser.add_argument("destination", type=Path)
    open_parser.add_argument("--lanes", default=None, help="a new roster for this round; a blocking role may change vendor here and may not leave")
    open_parser.add_argument("--max-rounds", type=int, default=None, dest="max_rounds",
                             help="raise the run's round bound, to continue past it")
    open_parser.add_argument("--primed", action="store_true",
                             help="turn priming on from this round: a lane that filed findings in the previous round may review again, handed that round's text and findings as history, and the lead's change summary `round-<n>-briefing.md` if it wrote one, never as what to check")
    open_parser.add_argument("--next", dest="next_action", default=None)

    block_parser = subparsers.add_parser("block", help="record the round's findings; back to Planner")
    block_parser.add_argument("destination", type=Path)
    block_parser.add_argument("--findings", type=Path, default=None, help="JSON array of findings; omit to take the round's filed reports")
    block_parser.add_argument("--next", dest="next_action", default=None)

    revised_parser = subparsers.add_parser("revised", help="Planner's revision landed; clears findings")
    revised_parser.add_argument("destination", type=Path)
    revised_parser.add_argument("--closure", type=Path, default=None, dest="closure",
                                help="JSON array of per-item closure dispositions from a primed reader; omit to record none")
    revised_parser.add_argument("--next", dest="next_action", default=None)

    approve_parser = subparsers.add_parser("approve", help="record verdicts and what the plan stands over")
    approve_parser.add_argument("destination", type=Path)
    approve_parser.add_argument("--findings", type=Path, default=None,
                                help="JSON array of the findings the approved plan stands over; omit to take the round's filed reports")
    approve_parser.add_argument("--deferrals", type=Path, default=None,
                                help="JSON array of {finding: <lane key>#<index>, reason, caught_by[, agreed_by]} over the filed reports")
    approve_parser.add_argument("--verdict", action="append", default=[], metavar="LANE=VERDICT",
                                help="override one lane; repeatable. Blocking lanes are otherwise derived from --findings; advisory lanes stay unset unless named here")
    approve_parser.add_argument("--waive-review", default=None, dest="waive_review", metavar="REASON",
                                help="the owner waives the review of the fix that follows; opened only in a turn started with /kein:cancel --complete")
    approve_parser.add_argument("--next", dest="next_action", default=None)

    fix_parser = subparsers.add_parser("fix", help="after approval, record REVISE findings fixed")
    fix_parser.add_argument("destination", type=Path)
    fix_parser.add_argument("--findings", type=Path, default=None,
                            help="JSON array of the approved findings the correction answered, exactly as approval recorded them")
    fix_parser.add_argument("--fixed", action="append", default=[], metavar="LANE#INDEX",
                            help="a finding of the approving round's filed reports the correction answered; repeatable")
    fix_parser.add_argument("--next", dest="next_action", default=None)

    amend_parser = subparsers.add_parser("amend", help="after close, record an edit to the approved plan")
    amend_parser.add_argument("destination", type=Path)
    amend_parser.add_argument("--reason", required=True, help="what moved and why; the lead read the diff and it changes no decision, scope, task, acceptance or evidence")
    amend_parser.add_argument("--before", type=Path, default=None, help="the approved text, when the run directory holds none; checked against the receipt's review hash")

    approved_parser = subparsers.add_parser("approved", help="exit 0 unless a run stands in the plan's way")
    approved_parser.add_argument("plan", type=Path)
    approved_parser.add_argument("--run-root", type=Path, default=None, help="the directory holding the ralplan run directories; default `ocs state-dir runs/ralplan`")

    header_parser = subparsers.add_parser("header-line", help="read, write or delete a routing line of a plan")
    header_parser.add_argument("path", type=Path)
    header_parser.add_argument("key", help=f"one of {', '.join(ROUTING_KEYS)}")
    header_parser.add_argument("value", nargs="?", default=None, help="the line's value; omit to delete the line")
    header_parser.add_argument("--get", action="store_true", help="print the first line's value, empty when there is none, and write nothing")

    file_parser = subparsers.add_parser("file-report", help="a review lane files its report")
    file_parser.add_argument("destination", type=Path)
    file_parser.add_argument("--lane", required=True, help="the lane's roster key, e.g. critic@claude")
    file_parser.add_argument("--file", type=Path, default=None, dest="report_file",
                             help="read the report from this file, a JSON object or text holding one fenced json block; default stdin")

    reopen_parser = subparsers.add_parser("reopen-lane", help="move a lane's filed report aside")
    reopen_parser.add_argument("destination", type=Path)
    reopen_parser.add_argument("--lane", required=True, help="the lane's roster key")

    # `close` is the name and `complete` is gone, because Claude Code refuses any Bash command naming `complete`, `eval`, `trap` or `source` once a session has entered a worktree with EnterWorktree, even as a plain argument.
    close_parser = subparsers.add_parser("close", help="compact an approved run to its receipt")
    close_parser.add_argument("destination", type=Path)

    abort_parser = subparsers.add_parser("abort", help="compact to an aborted receipt")
    abort_parser.add_argument("destination", type=Path)
    abort_parser.add_argument("--reason", required=True)

    argv = sys.argv[1:]
    if argv[:1] == ["header-line"]:
        # A value such as `--primed` reads as an option to argparse, so the positionals follow a `--`.
        options = [token for token in argv[1:] if token in ("--get", "-h", "--help")]
        argv = ["header-line", *options, "--", *[token for token in argv[1:] if token not in options]]
    args = parser.parse_args(argv)
    builders = {"start", "open", "block", "revised", "approve", "fix", "close", "abort", "file-report", "reopen-lane", "amend"}
    if args.command in builders:
        try:
            if args.command == "start":
                if args.lead:
                    if args.planner not in (None, "lead"):
                        parser.error(f"--lead is --planner lead and cannot go beside --planner {args.planner}")
                    args.planner = "lead"
                here = Path.cwd()
                destination = _resolve_start_destination(args)
                repository = args.repository or here
                input_path = os.path.abspath(args.reference) if args.reference is not None else None
                pointer, notice = _flow.resolve_flow(destination, "ralplan", _flow.canonical_root(repository), args.flow, args.no_flow, True, input_path)
                start(destination, args.plan, args.summary,
                      [lane.strip() for lane in args.lanes.split(",") if lane.strip()],
                      args.reference, args.working_directory or here, repository,
                      args.next_action, args.primed, args.max_rounds, pointer, args.planner)
                if notice is not None:
                    print(notice, file=sys.stderr)
                print(destination)
            elif args.command == "open":
                open_round(args.destination, args.lanes.split(",") if args.lanes else None, args.next_action, args.max_rounds, args.primed)
            elif args.command == "block":
                block(args.destination, args.findings, args.next_action)
            elif args.command == "revised":
                revised(args.destination, args.closure, args.next_action)
            elif args.command == "approve":
                overrides = dict(item.split("=", 1) for item in args.verdict)
                approve(args.destination, overrides, args.findings, args.next_action, args.deferrals, args.waive_review)
            elif args.command == "fix":
                fix(args.destination, args.findings, args.next_action, args.fixed)
            elif args.command == "file-report":
                text = args.report_file.read_text() if args.report_file is not None else sys.stdin.read()
                print(file_report(args.destination, args.lane, text))
            elif args.command == "reopen-lane":
                reopen_lane(args.destination, args.lane)
            elif args.command == "amend":
                print(amend(args.destination, args.reason, args.before))
            elif args.command == "close":
                complete(args.destination)
            else:
                abort(args.destination, args.reason)
            return 0
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1

    if args.command == "header-line":
        try:
            if args.get:
                if args.value is not None:
                    raise ValueError("--get takes no value")
                if args.key not in ROUTING_KEYS:
                    raise ValueError(f"{args.key} is not a routing key; the keys are {', '.join(ROUTING_KEYS)}")
                print(routing_line_value(args.path.read_bytes().decode("utf-8"), args.key))
            else:
                set_routing_line(args.path, args.key, args.value)
        except (OSError, UnicodeError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
        return 0

    if args.command == "approved":
        try:
            refusal = approved(args.plan, args.run_root if args.run_root is not None else _default_run_root())
        except (OSError, UnicodeError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
        if refusal is not None:
            print(refusal, file=sys.stderr)
            return 1
        return 0

    if args.command == "validate-plan":
        errors = validate_plan(args.path)
    elif args.command == "reconcile":
        try:
            result = reconcile(args.path)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
            result = {"valid": False, "errors": [str(error)]}
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("valid") and result.get("plan_hash_matches") and result.get("input_hash_matches") else 1
    else:
        try:
            checkpoint(args.destination, args.candidate)
            return 0
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
    if errors:
        for error in _collapsed(errors):
            print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
