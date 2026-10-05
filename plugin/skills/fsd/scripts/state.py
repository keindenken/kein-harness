#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
from datetime import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple


SCHEMA_VERSION = 1
LIFECYCLES = frozenset({"active", "paused", "completed", "halted", "aborted"})
NONTERMINAL_LIFECYCLES = frozenset({"active", "paused"})
TERMINAL_LIFECYCLES = frozenset({"completed", "halted", "aborted"})
STAGES = ("interview", "ralplan", "execute", "closeout")
STAGE_STATUSES = frozenset({"skipped", "pending", "entered"})
STAGE_FIELDS = frozenset({"status", "run", "resolved_reference"})
STAGE_STATUS_TRANSITIONS = {
    "skipped": frozenset({"skipped"}),
    "pending": frozenset({"pending", "entered"}),
    "entered": frozenset({"entered", "pending"}),
}
ENTRY_VALUES = frozenset({"interview", "ralplan", "execute"})
INPUT_FIELDS = frozenset({"kind", "reference", "summary"})
INPUT_KIND_VALUES = frozenset({"idea", "requirements", "plan"})
AGENTS_MD_SPAN_FIELDS = frozenset({"span_started_at", "sha256"})
AGENTS_MD_SPAN_OPTIONAL = frozenset({"respan"})
RESPAN_FIELDS = frozenset({"from", "commit", "reason"})
HALT_FIELDS = frozenset({"reason"})
ASSUMPTION_FIELDS = frozenset({"id", "stage", "decision", "chosen", "alternatives", "reversal_cost", "where"})
QUESTION_FIELDS = frozenset({"id", "stage", "question", "options", "recommended", "why_irreversible", "parks", "answer"})
LESSON_FIELDS = frozenset({"id", "line", "why"})
CHAIN_FIELDS = frozenset({"previous", "slice"})
CONTINUED_FIELDS = frozenset({"covered", "reason", "next"})
COVERED_ID_PATTERN = re.compile(r"^AC[1-9][0-9]*$")
# The one newline separating a chained state's ordinary `invoke /kein:ralplan <path>` action from the chain suffix appended after it: the slice number, each remaining acceptance criterion, and every earlier slice's own receipts and continue reason.
# A module constant rather than a literal at each call site, so this one value names the boundary everywhere it is built, rather than a bare newline repeated at each place that constructs it.
CHAIN_SUFFIX_SEPARATOR = "\n"
# A `- [ ]` / `- [x]` line under `## Acceptance criteria` is a criterion; `[ \t]*` stops at that same line's own end rather than crossing into the next line the way `\s*` would, and the captured group must start with a non-whitespace character, so a checkbox with nothing after it on its own line simply fails to match instead of swallowing the following line's text as its own.
CHECKBOX_PATTERN = re.compile(r"^- \[[ xX]\][ \t]*(\S.*)$", re.MULTILINE)
FSD_FIELDS = frozenset({
    "schema_version", "workflow", "run_id", "lifecycle", "worktree", "entry", "input",
    "agents_md", "halt", "stages", "assumptions", "questions", "lessons",
    "retrospective", "next_action",
})
# Optional: `chain` and `continued` chain one whole fsd state into the next without moving `schema_version` -- `validate_transition` refuses any change to it, so a version bump could never continue a slice already written as version 1.
# `chain` names the state's predecessor; `continued` records what the state that closes a slice handed off, and why, written only by `continue`.
# A state carrying neither key validates, reads, and prints with nothing here ever touching it.
FSD_OPTIONAL = frozenset({"chain", "continued"})
ID_PATTERNS = {
    "assumptions": re.compile(r"^A\d+$"),
    "questions": re.compile(r"^Q\d+$"),
    "lessons": re.compile(r"^L\d+$"),
}
HEX_64 = "0123456789abcdef"
STATUS_LINE = re.compile(r"^Status:\s*(\S.*?)\s*$", re.MULTILINE)


# fsd leans on the three workflows it chains rather than re-deriving their shapes: `guard`'s scope-collision reading, `execute`'s per-worktree claim reading (used only to word the entry-stage gap message when an occupant is in the way, never to establish an association), and the plan/requirements Status parsing all come from the sibling scripts by import, read-only, so nothing here can drift from what `execute` and `ralplan` actually enforce.
# Interview has no importable state module -- its ledger is a hand-parsed YAML-ish frontmatter -- so only its artifact validator is imported and the ledger frontmatter is read locally.
_SKILLS_ROOT = Path(__file__).resolve().parents[2]


def _import_sibling(relative: str, name: str):
    path = _SKILLS_ROOT / relative
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_execute = _import_sibling("execute/scripts/state.py", "_kein_fsd_execute_state")
_ralplan = _import_sibling("ralplan/scripts/state.py", "_kein_fsd_ralplan_state")
_interview_validate = _import_sibling("interview/scripts/validate_artifacts.py", "_kein_fsd_interview_validate")
# The pointer helper the ralplan and execute children write their `flow` key with; fsd only reads through it, and `libexec/lib` sits beside `skills`.
_flow = _import_sibling("../libexec/lib/flow.py", "_kein_fsd_flow")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _valid_time(value: Any) -> bool:
    return _execute._valid_time(value)


def _valid_hash(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(character in HEX_64 for character in value)


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _read_agents_md_hash(root: Path) -> Optional[str]:
    path = Path(root) / "AGENTS.md"
    if not path.is_file():
        return None
    return _sha256_bytes(path.read_bytes())


def _field_set_error(label: str, actual: Any, expected: frozenset, optional: frozenset = frozenset()) -> str:
    keys = set(actual) if isinstance(actual, dict) else set()
    missing = sorted(expected - keys)
    unexpected = sorted(keys - expected - optional)
    return (label
            + (f"; missing {missing}" if missing else "")
            + (f"; unexpected {unexpected}" if unexpected else ""))


def _mint_id(existing_ids: List[str], prefix: str) -> str:
    pattern = re.compile(rf"^{prefix}(\d+)$")
    numbers = []
    for item in existing_ids:
        match = pattern.match(item)
        if match:
            numbers.append(int(match.group(1)))
    return f"{prefix}{(max(numbers) + 1) if numbers else 1}"


# ---------------------------------------------------------------------------
# Reading the two workflows this script chains, and interview's ledger, without editing any of them.


def _load(path: Path) -> Dict[str, Any]:
    value = json.loads(Path(path).read_text())
    if not isinstance(value, dict):
        raise ValueError("State must be a JSON object")
    return value


def _parse_ledger(text: str) -> Dict[str, str]:
    """The active ledger's own frontmatter, read the way `validate_artifacts.py` reads it: `key: value` lines between two `---` markers. Read-only; nothing here writes a ledger."""
    if not text.startswith("---\n"):
        return {}
    match = re.match(r"\A---\n(?P<raw>.*?)\n---(?:\n|\Z)", text, re.DOTALL)
    if match is None:
        return {}
    values: Dict[str, str] = {}
    for line in match.group("raw").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"')
        if key:
            values[key] = value
    return values


def _requirements_status(path: Path) -> Optional[str]:
    matches = STATUS_LINE.findall(Path(path).read_text())
    return matches[0] if len(matches) == 1 else None


def classify_input(raw_input: str, root: Path) -> Dict[str, Any]:
    """Mechanical classification, in the order U3 fixes: requirements shape first, then plan shape, else an idea.
    A relative `raw_input` is joined onto `root` -- the canonical worktree, not the process's current working directory, which `start --worktree` may point somewhere else entirely -- with a plain `Path` join and no further `.resolve()` call; that joined path, exactly as constructed, is what a matching classification stores as `reference`.
    A file is read as a requirements document when it passes interview's own artifact validator regardless of its declared status; only then does the Status line decide whether the entry is `ralplan` (Approved) or `interview` (still Draft).
    Failing that, the same two-step test runs against ralplan's own plan-text validator.
    Anything else -- free text, or a path that is neither shape -- is an idea and starts at `interview`."""
    candidate = Path(raw_input)
    if not candidate.is_absolute():
        candidate = root / candidate
    if candidate.is_file():
        text = candidate.read_text()
        if not _interview_validate.validate_requirements(candidate):
            status = _requirements_status(candidate)
            entry = "ralplan" if status == "Approved" else "interview"
            return {"kind": "requirements", "reference": str(candidate), "summary": raw_input, "entry": entry}
        if not _ralplan.validate_plan_text(text):
            parsed = _ralplan.parse_plan_text(text)
            entry = "execute" if parsed["status"] == "Approved" else "ralplan"
            return {"kind": "plan", "reference": str(candidate), "summary": raw_input, "entry": entry}
    return {"kind": "idea", "reference": None, "summary": raw_input, "entry": "interview"}


# ---------------------------------------------------------------------------
# Validation


def _validate_input(value: Any) -> List[str]:
    if not isinstance(value, dict) or set(value) != INPUT_FIELDS:
        return [_field_set_error("Input must use the exact field set", value, INPUT_FIELDS)]
    errors: List[str] = []
    kind = value.get("kind")
    if kind not in INPUT_KIND_VALUES:
        errors.append("Input kind must be idea, requirements, or plan")
    reference = value.get("reference")
    if reference is not None and (not isinstance(reference, str) or not reference):
        errors.append("Input reference must be null or a non-empty path")
    if kind == "idea" and reference is not None:
        errors.append("An idea input carries no reference")
    if kind in {"requirements", "plan"} and reference is None:
        errors.append(f"A {kind} input requires a reference")
    if not isinstance(value.get("summary"), str) or not value["summary"]:
        errors.append("Input requires a non-empty summary")
    return errors


def _validate_agents_md(value: Any) -> List[str]:
    if not isinstance(value, list) or not value:
        return ["agents_md requires at least one span"]
    errors: List[str] = []
    for index, span in enumerate(value):
        if not isinstance(span, dict) or not AGENTS_MD_SPAN_FIELDS <= set(span) <= AGENTS_MD_SPAN_FIELDS | AGENTS_MD_SPAN_OPTIONAL:
            errors.append(_field_set_error(f"agents_md span {index} must use the exact field set", span, AGENTS_MD_SPAN_FIELDS, AGENTS_MD_SPAN_OPTIONAL))
            continue
        if "respan" in span:
            provenance = span["respan"]
            if not isinstance(provenance, dict) or set(provenance) != RESPAN_FIELDS:
                errors.append(_field_set_error(f"agents_md span {index} respan must use the exact field set", provenance, RESPAN_FIELDS))
            elif not all(isinstance(provenance[key], str) and provenance[key].strip() for key in RESPAN_FIELDS):
                errors.append(f"agents_md span {index} respan requires non-empty from, commit, and reason")
        if not _valid_time(span.get("span_started_at")):
            errors.append(f"agents_md span {index} requires a timezone-aware span_started_at")
        sha = span.get("sha256")
        if sha is not None and not _valid_hash(sha):
            errors.append(f"agents_md span {index} sha256 must be null or a valid hash")
    return errors


def _validate_halt(value: Any, lifecycle: Any) -> List[str]:
    if value is None:
        return ["Halted state requires halt facts"] if lifecycle == "halted" else []
    if lifecycle != "halted":
        return ["Only a halted state may carry halt facts"]
    if not isinstance(value, dict) or set(value) != HALT_FIELDS:
        return [_field_set_error("halt must use the exact field set", value, HALT_FIELDS)]
    if not isinstance(value.get("reason"), str) or not value["reason"].strip():
        return ["halt requires a non-empty reason"]
    return []


def _validate_stages(value: Any) -> List[str]:
    if not isinstance(value, dict) or set(value) != set(STAGES):
        return [_field_set_error("stages must name exactly interview, ralplan, execute, closeout", value, frozenset(STAGES))]
    errors: List[str] = []
    for stage in STAGES:
        entry = value[stage]
        if not isinstance(entry, dict) or set(entry) != STAGE_FIELDS:
            errors.append(_field_set_error(f"stage {stage} must use the exact field set", entry, STAGE_FIELDS))
            continue
        if entry.get("status") not in STAGE_STATUSES:
            errors.append(f"stage {stage} status is invalid")
        run = entry.get("run")
        if run is not None and (not isinstance(run, str) or not run):
            errors.append(f"stage {stage} run must be null or a non-empty path")
        if stage == "closeout" and run is not None:
            errors.append("closeout has no stage run root, so its run stays empty")
        if entry.get("status") == "skipped" and run is not None:
            errors.append(f"a skipped stage {stage} cannot carry a run")
        resolved_reference = entry.get("resolved_reference")
        if resolved_reference is not None and (not isinstance(resolved_reference, str) or not resolved_reference):
            errors.append(f"stage {stage} resolved_reference must be null or a non-empty path")
        if stage in ("execute", "closeout") and resolved_reference is not None:
            errors.append(f"{stage} has no next stage of this flow's own to compare against, so its resolved_reference stays empty")
        if entry.get("status") == "skipped" and resolved_reference is not None:
            errors.append(f"a skipped stage {stage} cannot carry a resolved_reference")
        if resolved_reference is not None and run is None:
            errors.append(f"stage {stage} resolved_reference requires a kept run to have been resolved from")
    return errors


def _validate_list(value: Any, fields: frozenset, label: str, id_key: str = "id") -> List[str]:
    if not isinstance(value, list):
        return [f"{label} must be a list"]
    errors: List[str] = []
    pattern = ID_PATTERNS[label]
    seen: set = set()
    for index, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != fields:
            errors.append(_field_set_error(f"{label[:-1]} {index} must use the exact field set", item, fields))
            continue
        identifier = item.get(id_key, "")
        if not pattern.match(identifier):
            errors.append(f"{label[:-1]} {index} id must match {pattern.pattern}")
        elif identifier in seen:
            errors.append(f"{label[:-1]} {index} id is reused")
        else:
            seen.add(identifier)
    return errors


def _validate_assumptions(value: Any) -> List[str]:
    errors = _validate_list(value, ASSUMPTION_FIELDS, "assumptions")
    if not isinstance(value, list):
        return errors
    for index, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != ASSUMPTION_FIELDS:
            continue
        for key in ("stage", "decision", "chosen", "reversal_cost", "where"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"assumption {index} requires non-empty {key}")
        alternatives = item.get("alternatives")
        if not isinstance(alternatives, list) or not all(isinstance(a, str) and a for a in alternatives):
            errors.append(f"assumption {index} alternatives must be a list of non-empty strings")
    return errors


def _validate_questions(value: Any) -> List[str]:
    errors = _validate_list(value, QUESTION_FIELDS, "questions")
    if not isinstance(value, list):
        return errors
    for index, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != QUESTION_FIELDS:
            continue
        for key in ("stage", "question", "recommended", "why_irreversible", "parks"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"question {index} requires non-empty {key}")
        options = item.get("options")
        if not isinstance(options, list) or not all(isinstance(o, str) and o for o in options):
            errors.append(f"question {index} options must be a list of non-empty strings")
        answer = item.get("answer")
        if answer is not None and (not isinstance(answer, str) or not answer.strip()):
            errors.append(f"question {index} answer must be null or non-empty text")
    return errors


def _validate_lessons(value: Any) -> List[str]:
    errors = _validate_list(value, LESSON_FIELDS, "lessons")
    if not isinstance(value, list):
        return errors
    for index, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != LESSON_FIELDS:
            continue
        for key in ("line", "why"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"lesson {index} requires non-empty {key}")
    return errors


def _validate_chain(payload: Dict[str, Any]) -> List[str]:
    """`chain` names the state's predecessor, written only by `continue` when it mints a slice's successor: entry `ralplan`, an input kind of `requirements`, and `stages.interview.status` `skipped`, the shape `start` already builds for any other requirements-entry state.
    A state with no `chain` key at all is untouched by any of this; the key must actually be present, not merely absent-or-null, since a present `null` is not a dict and is refused below by the same field-set check every other malformed shape hits."""
    if "chain" not in payload:
        return []
    value = payload["chain"]
    if not isinstance(value, dict) or set(value) != CHAIN_FIELDS:
        return [_field_set_error("chain must use the exact field set", value, CHAIN_FIELDS)]
    errors: List[str] = []
    previous = value.get("previous")
    if not isinstance(previous, str) or not previous or not Path(previous).is_absolute():
        errors.append("chain previous must be a non-empty absolute path")
    slice_number = value.get("slice")
    if isinstance(slice_number, bool) or not isinstance(slice_number, int) or slice_number < 2:
        errors.append("chain slice must be an integer of at least 2")
    input_value = payload.get("input")
    stages_value = payload.get("stages")
    interview_stage = stages_value.get("interview") if isinstance(stages_value, dict) else None
    interview_skipped = isinstance(interview_stage, dict) and interview_stage.get("status") == "skipped"
    requirements_kind = isinstance(input_value, dict) and input_value.get("kind") == "requirements"
    if payload.get("entry") != "ralplan" or not requirements_kind or not interview_skipped:
        errors.append("chain requires entry ralplan, an input kind of requirements, and stages.interview.status skipped")
    return errors


def _validate_continued(payload: Dict[str, Any]) -> List[str]:
    """`continued` records what the state that closes a slice handed off, and why, written only by `continue`: present only once that state is `completed` with its own `retrospective` still null, a mid-chain close, never the chain's own last state, which carries a real retrospective instead.
    `covered` names, in strictly ascending order and with no repeat, which of the requirements' `- [ ]` or `- [x]` criteria (`AC<n>`, in document order) this slice took.
    A state with no `continued` key at all is untouched, the same as `_validate_chain`; a present `null` is refused the same way, by the field-set check below."""
    if "continued" not in payload:
        return []
    value = payload["continued"]
    errors: List[str] = []
    if payload.get("lifecycle") != "completed" or payload.get("retrospective") is not None:
        errors.append("continued requires a completed lifecycle and a null retrospective")
    if not isinstance(value, dict) or set(value) != CONTINUED_FIELDS:
        errors.append(_field_set_error("continued must use the exact field set", value, CONTINUED_FIELDS))
        return errors
    covered = value.get("covered")
    if not isinstance(covered, list) or not covered:
        errors.append("continued covered must be a non-empty list of acceptance criterion ids")
    elif not all(isinstance(item, str) and COVERED_ID_PATTERN.fullmatch(item) for item in covered):
        errors.append(f"continued covered ids must match {COVERED_ID_PATTERN.pattern}")
    elif len(set(covered)) != len(covered):
        errors.append("continued covered ids must not repeat")
    else:
        numbers = [int(item[2:]) for item in covered]
        if any(numbers[index] >= numbers[index + 1] for index in range(len(numbers) - 1)):
            errors.append("continued covered ids must be in strictly ascending number order")
    if not isinstance(value.get("reason"), str) or not value["reason"].strip():
        errors.append("continued reason must be non-empty")
    next_path = value.get("next")
    if not isinstance(next_path, str) or not next_path or not Path(next_path).is_absolute():
        errors.append("continued next must be a non-empty absolute path")
    return errors


def validate_state(payload: Any) -> List[str]:
    if not isinstance(payload, dict):
        return ["State must be a JSON object"]
    if not (FSD_FIELDS <= set(payload) <= FSD_FIELDS | FSD_OPTIONAL):
        return [_field_set_error("State must use the exact fsd field set", payload, FSD_FIELDS, FSD_OPTIONAL)]
    errors: List[str] = []
    if payload.get("schema_version") != SCHEMA_VERSION:
        errors.append("State schema_version must be 1")
    if payload.get("workflow") != "fsd":
        errors.append("State workflow must be fsd")
    if not isinstance(payload.get("run_id"), str) or not payload["run_id"]:
        errors.append("State requires a run_id")
    lifecycle = payload.get("lifecycle")
    if lifecycle not in LIFECYCLES:
        errors.append("State lifecycle is invalid")
        return errors
    if not isinstance(payload.get("worktree"), str) or not payload["worktree"]:
        errors.append("State requires a non-empty worktree")
    if payload.get("entry") not in ENTRY_VALUES:
        errors.append("State entry must be interview, ralplan, or execute")
    errors.extend(_validate_input(payload.get("input")))
    errors.extend(_validate_agents_md(payload.get("agents_md")))
    errors.extend(_validate_halt(payload.get("halt"), lifecycle))
    errors.extend(_validate_stages(payload.get("stages")))
    errors.extend(_validate_assumptions(payload.get("assumptions")))
    errors.extend(_validate_questions(payload.get("questions")))
    errors.extend(_validate_lessons(payload.get("lessons")))
    errors.extend(_validate_chain(payload))
    errors.extend(_validate_continued(payload))
    retrospective = payload.get("retrospective")
    if retrospective is not None and (not isinstance(retrospective, str) or not retrospective):
        errors.append("State retrospective must be null or a non-empty path")
    if not isinstance(payload.get("next_action"), str) or not payload["next_action"]:
        errors.append("State requires the exact next action")
    return errors


def _validate_stage_transition(previous: Any, candidate: Any) -> List[str]:
    errors: List[str] = []
    for stage in STAGES:
        prev_entry = (previous or {}).get(stage, {}) if isinstance(previous, dict) else {}
        cand_entry = (candidate or {}).get(stage, {}) if isinstance(candidate, dict) else {}
        prev_status = prev_entry.get("status")
        cand_status = cand_entry.get("status")
        if cand_status not in STAGE_STATUS_TRANSITIONS.get(prev_status, frozenset()):
            errors.append(f"stage {stage} status transition {prev_status} -> {cand_status} is not allowed")
    return errors


def _validate_append_only(previous_list: Any, candidate_list: Any, label: str) -> List[str]:
    previous_list = previous_list or []
    candidate_list = candidate_list or []
    if candidate_list[: len(previous_list)] != previous_list:
        return [f"{label} entries cannot change or be removed, only appended"]
    return []


def _validate_questions_transition(previous_list: Any, candidate_list: Any) -> List[str]:
    previous_list = previous_list or []
    candidate_list = candidate_list or []
    if len(candidate_list) < len(previous_list):
        return ["questions cannot be removed"]
    errors: List[str] = []
    for index, prev_item in enumerate(previous_list):
        cand_item = candidate_list[index]
        if cand_item == prev_item:
            continue
        diff_keys = {key for key in QUESTION_FIELDS if cand_item.get(key) != prev_item.get(key)}
        if diff_keys != {"answer"} or prev_item.get("answer") is not None or cand_item.get("answer") is None:
            errors.append(f"question {prev_item.get('id')} can only move from an unanswered to an answered state")
    return errors


LIFECYCLE_TRANSITIONS = {
    "active": frozenset({"active", "paused", "completed", "halted", "aborted"}),
    "paused": frozenset({"paused", "active", "aborted"}),
}


def _optional_field_changed(previous: Dict[str, Any], candidate: Dict[str, Any], key: str) -> bool:
    """Whether an optional top-level key differs between two states, counting a key's presence as part of its value: a plain `previous.get(key) != candidate.get(key)` cannot tell a key that is absent from one that is present and explicitly `null`, so a candidate could otherwise smuggle `"chain": null` past this comparison onto a state that never had a `chain` key at all."""
    return (key in previous) != (key in candidate) or previous.get(key) != candidate.get(key)


def validate_transition(previous: Optional[Dict[str, Any]], candidate: Dict[str, Any]) -> List[str]:
    errors = validate_state(candidate)
    if previous is None:
        if candidate.get("lifecycle") != "active":
            errors.append("Initial checkpoint must be active")
        if len(candidate.get("agents_md") or []) != 1:
            errors.append("Initial checkpoint opens exactly one agents_md span")
        return errors
    previous_errors = validate_state(previous)
    if previous_errors:
        return [f"Previous state is invalid: {error}" for error in previous_errors] + errors
    for key in ("schema_version", "workflow", "run_id", "worktree", "entry"):
        if previous.get(key) != candidate.get(key):
            errors.append(f"Transition cannot change {key}")
    if _optional_field_changed(previous, candidate, "chain"):
        errors.append("Transition cannot change chain")
    if previous.get("input") != candidate.get("input"):
        errors.append("Transition cannot change input identity")
    if previous.get("lifecycle") in TERMINAL_LIFECYCLES:
        errors.append("Terminal state cannot transition")
        return errors
    if _optional_field_changed(previous, candidate, "continued"):
        if previous.get("lifecycle") != "active" or candidate.get("lifecycle") != "completed":
            errors.append("continued may only appear on an active -> completed transition")
    allowed = LIFECYCLE_TRANSITIONS.get(previous.get("lifecycle"), frozenset())
    if candidate.get("lifecycle") not in allowed:
        errors.append(f"Lifecycle transition {previous.get('lifecycle')} -> {candidate.get('lifecycle')} is not allowed")
    previous_spans = previous.get("agents_md") or []
    candidate_spans = candidate.get("agents_md") or []
    if candidate_spans[: len(previous_spans)] != previous_spans:
        errors.append("agents_md spans cannot change or be removed, only appended")
    elif len(candidate_spans) > len(previous_spans):
        # Two builders open a span, each on its own transition: `resume` on paused -> active, and `respan` on active -> active with exactly one span carrying the `respan` provenance it checked against git. Any other append would let a fabricated hash stand in for `close`'s own comparison against AGENTS.md's current bytes. `checkpoint` refuses a `respan` span outright before reaching here, so this shape alone never admits a hand-authored one.
        appended = candidate_spans[len(previous_spans):]
        lifecycles = (previous.get("lifecycle"), candidate.get("lifecycle"))
        resumed = lifecycles == ("paused", "active") and not any("respan" in span for span in appended)
        respanned = lifecycles == ("active", "active") and len(appended) == 1 and "respan" in appended[0]
        if not (resumed or respanned):
            errors.append("a new agents_md span may only be appended on a paused -> active transition, or by respan on an active run")
    if previous.get("halt") is not None and candidate.get("halt") != previous.get("halt"):
        errors.append("halt facts cannot change once recorded")
    if candidate.get("lifecycle") == "halted" and candidate.get("halt") is None:
        errors.append("Entering halted requires halt facts")
    errors.extend(_validate_stage_transition(previous.get("stages"), candidate.get("stages")))
    errors.extend(_validate_append_only(previous.get("assumptions"), candidate.get("assumptions"), "assumptions"))
    errors.extend(_validate_append_only(previous.get("lessons"), candidate.get("lessons"), "lessons"))
    errors.extend(_validate_questions_transition(previous.get("questions"), candidate.get("questions")))
    return errors


def _commit(destination: Path, candidate: Dict[str, Any]) -> None:
    previous = _load(destination) if destination.exists() else None
    errors = validate_transition(previous, candidate)
    if errors:
        raise ValueError("; ".join(errors))
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=destination.parent, prefix=f".{destination.name}-", suffix=".tmp", delete=False) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(candidate, temporary, indent=2, sort_keys=True)
            temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _stage_link_fields(payload: Dict[str, Any], stage: str) -> Tuple[Any, Any]:
    entry = (payload.get("stages") or {}).get(stage, {})
    return entry.get("run"), entry.get("resolved_reference")


def checkpoint(destination: Path, candidate_path: Path) -> None:
    """Promotes a hand-authored candidate -- the escape hatch -- except over a stage's own kept link: `run` and its companion `resolved_reference` change only through `attach` and the `post-bash` hook (which calls `attach` once it has run `_candidate_belongs` on a run it watched start), never through a candidate this function's own caller wrote by hand. Those two builders each commit straight through `_commit`, never through this function, so refusing a link change here does not touch them at all -- there is no exemption to thread through, only a door this function itself never opens. Refusing it here, rather than as a general rule every commit obeys, is what keeps the checkpoint escape hatch from being the one path that could otherwise promote a candidate whose `run` was simply copied from somewhere else, bypassing the checks the other two builders always run first.
    That guard only has a previous state to compare against once `destination` already exists, so `checkpoint` refuses outright, before ever loading the candidate for anything but this check, when it does not: a first checkpoint to a brand-new destination has no `previous` for the per-stage `run`/`resolved_reference` comparison to run against, and would otherwise commit a hand-authored candidate's own `run`, `resolved_reference`, and `agents_md` (whose own initial-checkpoint rule in `validate_transition` only checks the span count, not where its `sha256` came from) exactly as given -- the same bypass this function exists to close, just reached by never having a destination for `_stage_link_fields` to read instead of by changing one. `start` is the one builder of a new fsd run; a checkpoint naming a destination `start` has not already created is refused by name, pointing at `start`.
    Five things are refused in all, each message naming the builder to use: a destination `start` has not created, a change to a stage's `run` or `resolved_reference`, a new `agents_md` span, a move into `paused`, and a change to `continued`."""
    if not destination.exists():
        raise ValueError(
            f"{destination} does not exist; checkpoint promotes a candidate onto a run `start` already created, "
            "it does not create one -- run `ocs state fsd start` first"
        )
    candidate = _load(candidate_path)
    previous = _load(destination)
    for stage in STAGES:
        if _stage_link_fields(previous, stage) != _stage_link_fields(candidate, stage):
            raise ValueError(
                f"checkpoint cannot change stage {stage}'s run or resolved_reference; a kept link changes "
                "only through attach or the post-bash hook, never through a hand-authored checkpoint candidate"
            )
    if len(candidate.get("agents_md") or []) > len(previous.get("agents_md") or []):
        # A span is trusted because a builder read its hash from AGENTS.md: `resume` on paused -> active, `respan` after checking the change against git. A candidate's span was written by hand, so its hash is unverified whatever transition carries it.
        raise ValueError(
            "checkpoint cannot open an agents_md span; `resume` opens one on a paused run, and "
            "`ocs state fsd respan <state> --from <ref> --reason <text>` on an active one whose AGENTS.md came from another ref"
        )
    if candidate.get("lifecycle") == "paused" and previous.get("lifecycle") != "paused":
        # `close` is the one builder of `paused`, and only over an unanswered question. A hand-authored pause would let `resume` open a span over any AGENTS.md at all, the run's own edit included.
        raise ValueError("checkpoint cannot pause a run; `close` pauses one when a question is unanswered")
    if _optional_field_changed(previous, candidate, "continued"):
        # `continued` has exactly one writer, `continue`, closing the slice it describes in the same call that mints its successor -- never this escape hatch, however the candidate is shaped, and however `validate_transition`'s own active -> completed rule would read it standing alone.
        # Refusing it here, ahead of `_commit`, keeps that one-writer rule true regardless of what `continue` is built to accept.
        raise ValueError(
            "checkpoint cannot write continued; continued is recorded only by continue closing a slice, "
            "never through a hand-authored checkpoint candidate"
        )
    _commit(destination, candidate)


# ---------------------------------------------------------------------------
# Stage association: recorded when a stage's run is created, not inferred afterward.
#
# Earlier drafts of this file tried to decide which pre-existing run belongs to a stage after the fact -- a snapshot diff against the stage's run root, execute's own per-worktree claim read as a resume signal, a repository scan for `ralplan`/`interview`, a restart marker file for the window `guard`'s own recovery opens, and, in `attach` alone, a looser worktree-sharing fallback for a run the automatic path could not verify and a willingness to match a candidate that had already compacted to a terminal shape. Review kept finding another hole in each exception: a strict-only reading over a terminal receipt lost the flow's own completed `ralplan` in one pass and admitted a stranger in the next, and the loose fallback traded a confirmed mismatch for an unconfirmed guess by worktree alone.
# This round removes every exception rather than patching another one in. `stages.<stage>.run` -- the "kept link" -- is written only by `attach` (explicit, from the lead) or by the `post-bash` hook (automatic, from the very `ocs state ralplan start` / `ocs state execute start` / `ocs validate interview ledger` command that creates or first validates the run, read in `hook.py`), and, for the interview, only once that candidate has passed the stage's own strict belonging test (`_interview_candidate_belongs`) while it was still live -- nonterminal -- to check, or, through `attach` alone, the narrower completed-run test (`_completed_candidate_link`). The `post-bash` hook still runs `_candidate_belongs` on a ralplan or execute run it watched start until the hook is trimmed, whereas `attach` for those two stages is a pin that tests existence, workflow kind, a nonterminal fsd state and a stage that is not skipped. Once written, a kept link is trusted outright and never re-verified or overridden -- not by a later read of the run's own current shape, not by whichever run currently holds execute's own worktree claim -- so every reader (`enter`, `gap`, `guard`, `close`, `status`, `resume`) sees the same association regardless of what has happened to the run's own file since, including its own compaction to a terminal receipt. A stage that never had a strictly-verified live candidate pinned to it simply has no association: `gap` and `guard` then treat it exactly as an unresolved stage, allowing by default, the same policy they already apply to any other missing evidence.


def _same_plan_reference(candidate_reference: Any, candidate_root: Any, expected_reference: Any, flow_worktree_root: Path, candidate_working_directory: Any = None) -> bool:
    """Whether two references name the same file, each resolved against its *own* root rather than both against the flow's, and whether the candidate's own root is genuinely this flow's canonical worktree rather than merely a path that happens to resolve to an equal-looking one. `candidate_root` is compared to `flow_worktree_root` by canonicalizing both through `_execute.canonical_worktree` -- the same git-toplevel resolution `execute start` already applies to its own `worktree.root` -- rather than a plain `Path.resolve()`: `ralplan start` stores `--repository`, or `Path.cwd()` when it is omitted, exactly as given, so a run started from a subdirectory of the repository carries that subdirectory as its own root, and only canonicalizing both sides lets it still match the flow's own (already-canonical) worktree.
    `candidate_root` must be present and must canonicalize to the same worktree as `flow_worktree_root`, or the candidate is refused outright -- there is no reading left in which a missing or non-canonicalizing root is treated as unconfirmed-but-acceptable evidence; a run that genuinely lives in a different repository, or whose own root cannot be read as a worktree at all, is refused even where a coincidental absolute-path collision of the reference alone might otherwise suggest a match.
    Once the root has cleared, each reference is resolved against its own root, with a plain `Path.resolve()`, which handles `..`-bearing paths and an absolute spelling `os.path.realpath` has not touched (macOS's own `/var` -> `/private/var`, the same gap `_normalize_scope_entry` accounts for in `guard`) without requiring the file to exist. `expected_reference` always resolves against `flow_worktree_root`. `candidate_reference` resolves against `candidate_working_directory` when the caller supplies one -- `ralplan` alone records that field (`working_directory`'s own literal value, the exact cwd `ralplan start` ran from, not its canonicalized worktree) -- and falls back to the candidate's own canonical root otherwise, which is `execute`'s only option: an execute run records no cwd of its own, only the already-canonical `worktree.root` `execute start` computed at the time, so a relative `--input` typed from a subdirectory of the repository is read as relative to the repository's own root instead, the one place left able to name it, and a genuinely subdirectory-relative execute reference does not match by this path -- resolving it against the *literal* `candidate_root` here, rather than its canonicalized form, would not fix that either, since `candidate_root` for execute is already `worktree.root`, always canonical to begin with. A `ralplan` candidate's own relative reference, by contrast, was typed relative to whatever directory `ralplan start` actually ran from -- `working_directory` records exactly that, verbatim, and resolving against it (rather than against the candidate's canonicalized root, a different directory entirely once the run started below the repository's top level) is what lets a subdirectory-started ralplan run with a relative `--input`/`--plan` still land on the same file the flow's own absolute reference names. `resolve()` can raise for reasons that have nothing to do with a genuine mismatch -- a symlink loop raises `RuntimeError` on some Python versions, `OSError` on others -- so the catch here is broad by design: every caller reads its answer as ordinary evidence rather than expecting it to raise. Neither `candidate_reference` nor `expected_reference` may be `None`: two absent references are not treated as a match, since there would be nothing there to compare."""
    if not isinstance(candidate_reference, str) or not isinstance(expected_reference, str):
        return False
    if not isinstance(candidate_root, str) or not candidate_root or candidate_root == "none":
        return False
    try:
        resolved_candidate_root, _ = _execute.canonical_worktree(Path(candidate_root))
    except Exception:
        return False
    if resolved_candidate_root != flow_worktree_root.resolve():
        return False
    reference_root = resolved_candidate_root
    if isinstance(candidate_working_directory, str) and candidate_working_directory:
        reference_root = Path(candidate_working_directory)
    return _resolve_reference_path(candidate_reference, reference_root) == _resolve_reference_path(expected_reference, flow_worktree_root)


def _resolve_reference_path(value: Any, root: Path) -> Optional[Path]:
    """A reference joined onto `root` first when it is relative, then resolved with a plain `Path.resolve()` -- the same join-then-resolve `_same_plan_reference`'s own comparison applies to each side, factored out here so the identical resolved value can also be *stored*, at the moment a candidate is attached, as a stage's own `resolved_reference` rather than only ever recomputed in place for a single comparison. `resolve()` can raise for reasons that have nothing to do with a genuine mismatch -- a symlink loop raises `RuntimeError` on some Python versions, `OSError` on others -- so a raise here falls back to the joined-but-unresolved path rather than `None`, the same tolerance `_same_plan_reference`'s own comparison has always had. `None` only when `value` itself is not a non-empty string, which every caller here already reads as "nothing to resolve" rather than a path of its own."""
    if not isinstance(value, str) or not value:
        return None
    path = Path(value)
    if not path.is_absolute():
        path = root / path
    try:
        return path.resolve()
    except Exception:
        return path


def _expected_execute_plan_reference(state: Dict[str, Any]) -> Optional[str]:
    """The plan path this flow is driving `execute` against: the fsd input's own `reference` when `execute` is the entry stage -- the only classification that reaches `execute` directly, and one that always carries a plan reference (`classify_input`'s plan branch) -- or, when `ralplan` led here instead, `stages.ralplan.resolved_reference` -- the plan's own absolute path, already resolved against the ralplan candidate's own `working_directory` at the moment `attach` linked it (`_resolved_reference_for_attach`) while that field was still live and readable -- or, when `attach` linked a run that had already completed (`_completed_candidate_link`), against this flow's worktree root, since the completed shape has dropped `working_directory`. That stored absolute is what actually closes the gap a raw re-read of the completed receipt cannot: `ralplan`'s own completed shape keeps `plan.path` exactly as `ralplan start` was given it -- possibly relative to a subdirectory `working_directory` the completed shape itself drops -- so resolving it fresh here, after completion, against this flow's own worktree root would land on the wrong file for a subdirectory-started ralplan run.
    The kept ralplan run's own current lifecycle is checked *before* the stored value is ever consulted, not after: `resolved_reference` is written the moment `attach` links ralplan, while that run is still live, not only once it completes -- so trusting it unconditionally would let an execute candidate started while ralplan is still open read as belonging, which `_execute_candidate_belongs` must never do (the phrase `a candidate never belongs` in state-schema.md's Stage association section). Only once the kept run reads back `completed` does the stored absolute (or, for a state written before this field existed, a raw re-read of the completed receipt's own `plan.path`) ever get returned. `None` when the kept run is missing, unreadable, or not yet completed: too little evidence to call any candidate a match, so it reads as a mismatch rather than a guess in either direction."""
    if state["entry"] == "execute":
        return state["input"].get("reference")
    run_path = _resolve_association(state, "ralplan")
    if run_path is None:
        return None
    try:
        payload = _load(run_path)
    except Exception:
        return None
    if payload.get("lifecycle") != "completed":
        return None
    stored = state["stages"]["ralplan"].get("resolved_reference")
    if stored:
        return stored
    # Falls back to today's logic -- re-reading the completed receipt's own (possibly relative, possibly subdirectory-relative) `plan.path` -- only for a state written before `resolved_reference` existed, or for a stage `attach` linked without ever managing to compute one.
    return payload.get("plan", {}).get("path")


def _expected_ralplan_reference(state: Dict[str, Any]) -> Optional[str]:
    """The reference this flow's own `ralplan` stage has to match, established the same way `_expected_execute_plan_reference` establishes execute's: the fsd input's own `reference` when `ralplan` is the entry stage -- carrying either a requirements path or a not-yet-approved plan path, `classify_input`'s two ways to reach `ralplan` directly -- or, when `interview` led here instead, `stages.interview.resolved_reference` -- the ledger's own `output_path`, already resolved absolute against the ledger's own `working_directory` at the moment `attach` linked it, while the ledger was still active and both fields still readable (or, for a ledger `attach` linked after it had completed, `requirements_path` resolved against this flow's worktree root, since the completed shape has dropped both fields). Falls back to a raw re-read of the ledger's completed `requirements_path` only for a state written before `resolved_reference` existed, or a stage `attach` linked without managing to compute one -- the same re-read this function always did, still exact for a ledger whose `working_directory` and `repository` never diverged.
    The kept interview ledger's own current `status` is checked *before* the stored value is ever consulted, for the identical reason `_expected_execute_plan_reference` checks ralplan's own lifecycle first: `resolved_reference` is written the moment `attach` links interview, while the ledger is still `active`, not only once it completes, so a ralplan candidate started while interview is still open must not read as belonging either (the same rule one stage earlier, the phrase `a candidate never belongs` in state-schema.md's Stage association section). `None` when the kept ledger is missing, unreadable, or not yet `completed`."""
    if state["entry"] == "ralplan":
        return state["input"].get("reference")
    if state["entry"] != "interview":
        return None
    run_path = _resolve_association(state, "interview")
    if run_path is None:
        return None
    try:
        payload = _parse_ledger(run_path.read_text())
    except (OSError, UnicodeError):
        return None
    if payload.get("status") != "completed":
        return None
    stored = state["stages"]["interview"].get("resolved_reference")
    if stored:
        return stored
    return payload.get("requirements_path") or None


def _expected_ralplan_field(state: Dict[str, Any]) -> str:
    """Which of a candidate ralplan run's own fields `_expected_ralplan_reference` has to be checked against: `plan.path` when this flow's own reference names a plan document -- `ralplan` is the entry stage and the fsd input's own `kind` is `plan`, `classify_input`'s other way to reach `ralplan` directly, over an unapproved plan rather than a requirements document -- and `input.reference` for every other case, since interview only ever hands `ralplan` a requirements path and `classify_input`'s other `ralplan` branch is a requirements document too. Comparing `plan.path` against a requirements path (or the reverse) would never match by construction -- they name two different documents entirely -- so which field is checked has to follow what kind of document `expected` actually names, not both fields against the one value."""
    if state["entry"] == "ralplan" and state["input"].get("kind") == "plan":
        return "plan"
    return "input"


def _ralplan_candidate_reference(state: Dict[str, Any], payload: Dict[str, Any]) -> Any:
    field = _expected_ralplan_field(state)
    if field == "plan":
        return payload.get("plan", {}).get("path")
    return payload.get("input", {}).get("reference")


def _execute_candidate_reference(payload: Dict[str, Any]) -> Any:
    """`input.reference` from a candidate's own payload, present, though possibly `null` for a `--kind brief` run's own copy, on both the shapes this is ever called with: a nonterminal run's own `NONTERMINAL_FIELDS` shape (`_execute_candidate_belongs`, which checks `lifecycle` first), and a completed run's own compact `COMPLETED_FIELDS` shape (`_candidate_terminal_but_matches`, which keeps `input` too -- unlike interview's and ralplan's own completed shapes, execute's never drops the field this needs). Never called with an *aborted* receipt: `ABORTED_FIELDS` drops `input` entirely, and both callers gate on `lifecycle` before ever reaching here. `None` when the field is absent either way, since neither an absent nor a `null` reference ever compares equal to a real one."""
    input_field = payload.get("input")
    return input_field.get("reference") if isinstance(input_field, dict) else None


def _execute_candidate_root(payload: Dict[str, Any]) -> Optional[str]:
    """The candidate's own idea of where it lives, read from `worktree.root` -- present on both shapes this is ever called with, the same nonterminal-or-completed split `_execute_candidate_reference` reads (`_execute_candidate_belongs` checks `lifecycle` first for the one, `_candidate_terminal_but_matches` for the other; a completed run's own `COMPLETED_FIELDS` still nests `root` under `worktree`, same as a nonterminal run's own `NONTERMINAL_FIELDS` does). The flat `worktree_root` field a *terminal aborted* receipt carries in its place is never read here: both callers gate on `lifecycle` before ever reaching this function with one."""
    worktree = payload.get("worktree")
    if isinstance(worktree, dict) and isinstance(worktree.get("root"), str):
        return worktree["root"]
    return None


def _execute_candidate_matches(state: Dict[str, Any], payload: Dict[str, Any]) -> bool:
    """Whether an already-loaded execute candidate's own `input.reference` matches this flow's own expected reference by resolved path, each side resolved against its own canonical root (`_same_plan_reference`) -- judged apart from whether the candidate is still live, which `_execute_candidate_belongs` checks separately before ever reaching here. Factored out so `attach`'s own refusal message can ask the identical reference question of a candidate it already knows has failed the liveness check, to tell "genuinely this flow's own run, just terminal" from "never this flow's run to begin with" (`_candidate_terminal_but_matches`). A `None` reference -- a `--kind brief` run, which this flow, always executing a plan, never starts as its own -- is a non-match, not merely unconfirmed evidence: refusing it is what keeps an operator's own unrelated execute run from ever being read as this flow's own."""
    expected = _expected_execute_plan_reference(state)
    if expected is None:
        return False
    return _same_plan_reference(_execute_candidate_reference(payload), _execute_candidate_root(payload), expected, Path(state["worktree"]))


def _execute_candidate_belongs(state: Dict[str, Any], run_path: Path) -> bool:
    """Strict, and the only belonging test ever applied to an `execute` candidate: it must be live -- nonterminal -- with its own `input.reference` known and matching this flow's own expected reference by resolved path (`_execute_candidate_matches`). A terminal receipt, completed or aborted, never belongs here, however faithfully its own surviving fields might still match: `post-bash` links a run at creation, while it is still live, so there is nothing left for a terminal reading to rescue."""
    try:
        payload = _load(run_path)
    except Exception:
        return False
    if payload.get("lifecycle") not in _execute.NONTERMINAL_LIFECYCLES:
        return False
    return _execute_candidate_matches(state, payload)


def _ralplan_candidate_root(payload: Dict[str, Any]) -> Optional[str]:
    """`repository`, present on every nonterminal ralplan run -- the only shape `_ralplan_candidate_belongs` ever reads this from."""
    repository = payload.get("repository")
    return repository if isinstance(repository, str) else None


def _ralplan_resolved_plan_reference(payload: Dict[str, Any]) -> Optional[Path]:
    """The absolute path a nonterminal ralplan candidate's own `plan.path` names, resolved against its own `working_directory` -- present and required non-empty on every nonterminal run, the literal directory `ralplan start` actually ran from -- rather than against its canonicalized `repository`: the same reasoning `_same_plan_reference` already applies when comparing a relative reference on this same candidate, since a run started below the repository's own top level records `plan.path` relative to that subdirectory, not to the repository root. This is what a later `execute` stage compares against once this ralplan run is linked (`_resolved_reference_for_attach` stores it, at attach time, on `stages.ralplan.resolved_reference`), so it need never be re-derived from a completed receipt that has since dropped `working_directory` entirely. `None` when `working_directory` or `plan.path` is missing."""
    plan = payload.get("plan")
    plan_path = plan.get("path") if isinstance(plan, dict) else None
    working_directory = payload.get("working_directory")
    if not isinstance(working_directory, str) or not working_directory:
        return None
    return _resolve_reference_path(plan_path, Path(working_directory))


def _ralplan_candidate_matches(state: Dict[str, Any], payload: Dict[str, Any]) -> bool:
    """Whether an already-loaded ralplan candidate's own reference (whichever of its fields `_expected_ralplan_field` names) matches this flow's own expected reference by resolved path, judged apart from whether the candidate is still live -- `_ralplan_candidate_belongs` checks liveness separately before ever reaching here. Factored out for the identical reason `_execute_candidate_matches` is: so `attach`'s own refusal message can ask this same question of a candidate that has already failed the liveness check (`_candidate_terminal_but_matches`). Passes the candidate's own `working_directory` through to `_same_plan_reference` -- present on every nonterminal ralplan run, required non-empty by `validate_state`, but absent from a completed or aborted receipt -- so a relative candidate reference resolves against the literal directory `ralplan start` actually ran from rather than against that run's canonicalized repository root, a different directory once the run started below the repository's top level."""
    expected = _expected_ralplan_reference(state)
    if expected is None:
        return False
    return _same_plan_reference(_ralplan_candidate_reference(state, payload), _ralplan_candidate_root(payload), expected, Path(state["worktree"]), payload.get("working_directory"))


def _ralplan_candidate_belongs(state: Dict[str, Any], run_path: Path) -> bool:
    """Strict, and live -- nonterminal -- only, the same reasoning `_execute_candidate_belongs` applies. `ralplan`'s own completed and aborted receipts never belong here, whatever they still carry: `post-bash` links a ralplan run at creation, while it is still live, so there is nothing left for a terminal reading to rescue."""
    try:
        payload = _load(run_path)
    except Exception:
        return False
    if payload.get("lifecycle") not in _ralplan.NONTERMINAL_LIFECYCLES:
        return False
    return _ralplan_candidate_matches(state, payload)


def _interview_output_reference(ledger: Dict[str, str], candidate_root: Path) -> Optional[Path]:
    """The absolute path `output_path` names, resolved -- when relative -- against the ledger's own `working_directory` (the literal directory the interview skill actually wrote it from) rather than against `candidate_root` (its `repository`, once canonicalized): the same reasoning `_same_plan_reference` applies to a ralplan candidate's own relative reference, since a ledger written from a subdirectory of the repository can record `output_path` relative to that subdirectory rather than to the repository's own top level, whatever the ledger template's own instruction to write it already resolved. Falls back to `candidate_root` when `working_directory` is missing or empty. `None` only when `output_path` itself is missing or empty -- `_resolve_reference_path` never returns `None` once given a non-empty value."""
    output_path = ledger.get("output_path")
    if not isinstance(output_path, str) or not output_path:
        return None
    working_directory = ledger.get("working_directory")
    root = Path(working_directory) if isinstance(working_directory, str) and working_directory else candidate_root
    return _resolve_reference_path(output_path, root)


def _interview_candidate_matches(state: Dict[str, Any], ledger: Dict[str, str]) -> bool:
    """Whether an already-parsed interview ledger is genuinely this flow's own, factored apart from whether it is still `active` so `_interview_candidate_belongs` can check liveness first and short-circuit before ever reading these two fields: its own `repository` canonicalizing to this flow's canonical worktree (`_execute.canonical_worktree`, the same root check `_same_plan_reference` applies elsewhere, since a hand-authored `repository` line is not guaranteed to already be canonical), and its own `output_path` (`_interview_output_reference`, resolved against the ledger's own `working_directory`) resolving to a path inside that same worktree. Unlike `_execute_candidate_matches`, this is not also reused by `_candidate_terminal_but_matches`: a real `completed` ledger drops both `repository` and `output_path` entirely (`_parse_ledger`'s five-key active shape compacts to the three-key `{status, requirements_path, completed_at}` completed shape), so this function can never answer anything once a ledger has gone terminal -- `_candidate_terminal_but_matches` asks a different, cheaper question of a terminal candidate instead (`_terminal_candidate_document`, this file's own worktree-location and stored-reference check)."""
    repository = ledger.get("repository")
    if not isinstance(repository, str) or not repository or repository == "none":
        return False
    try:
        candidate_root, _ = _execute.canonical_worktree(Path(repository))
    except Exception:
        return False
    flow_root = Path(state["worktree"]).resolve()
    if candidate_root != flow_root:
        return False
    resolved_output = _interview_output_reference(ledger, candidate_root)
    if resolved_output is None:
        return False
    try:
        resolved_output.relative_to(flow_root)
    except ValueError:
        return False
    return True


def _interview_candidate_belongs(state: Dict[str, Any], run_path: Path) -> bool:
    """Interview carries fsd no reference of its own to check a candidate against -- an idea input, the only one that ever leads here, has a `null` `input.reference` -- so there is no expected value to match, only whether this ledger is genuinely this flow's own: `active` (live; a `completed` ledger is terminal and never belongs here, whatever `requirements_path` it still carries -- the same live-only rule execute's and ralplan's own candidates follow), and `_interview_candidate_matches`. The expected reference for an interview is simply "none yet", so the first ledger to clear both checks is accepted -- there is nothing further to rank candidates by."""
    try:
        ledger = _parse_ledger(run_path.read_text())
    except (OSError, UnicodeError):
        return False
    if ledger.get("status") != "active":
        return False
    return _interview_candidate_matches(state, ledger)


def _candidate_belongs(state: Dict[str, Any], stage: str, run_path: Path) -> bool:
    """The strict belonging test: what `post-bash` checks before ever attaching a run it watched a Bash command create, and, through `_interview_candidate_belongs`, the first test `attach` applies to an interview ledger; `attach` for ralplan and execute no longer calls it. A candidate that fails it is not linked as a live run by the hook; `attach` for an interview ledger then has one narrower route, for a completed run of this flow's own that no hook linked (`_completed_candidate_link`)."""
    if stage == "execute":
        return _execute_candidate_belongs(state, run_path)
    if stage == "ralplan":
        return _ralplan_candidate_belongs(state, run_path)
    return _interview_candidate_belongs(state, run_path)


def _terminal_candidate_document(stage: str, run_path: Path) -> Optional[str]:
    """The document a completed interview or ralplan candidate still names on its own surviving compact fields -- the ledger's own `requirements_path`, or the ralplan receipt's own `plan.path` -- read straight off `run_path` with no resolution against any root yet. Two callers resolve this raw value the identical way, against the flow's own worktree: `_candidate_terminal_but_matches`, to cross-check it against an already-pinned `resolved_reference`, and `_completed_candidate_link`, to check the document exists inside the worktree and pin it. Factored out once here so those two questions can never read the field two different ways. `None` on any read failure, or when the candidate's own compact shape does not actually carry the field -- `execute` never calls this: its own completed shape still keeps `worktree.root` and `input.reference`, the same fields the live test already reads, so `_execute_candidate_matches` alone answers both of this function's callers for that stage."""
    if stage == "ralplan":
        try:
            payload = _load(run_path)
        except Exception:
            return None
        plan = payload.get("plan")
        return plan.get("path") if isinstance(plan, dict) else None
    try:
        ledger = _parse_ledger(run_path.read_text())
    except (OSError, UnicodeError):
        return None
    return ledger.get("requirements_path")


def _candidate_terminal_but_matches(state: Dict[str, Any], stage: str, run_path: Path) -> bool:
    """Whether `run_path` fails `_candidate_belongs` solely because it has already gone terminal, judged by a test this function alone applies -- never `_candidate_belongs`, and never anything `post-bash` calls. It is the first condition `_completed_candidate_link` asks before `attach` links a completed run, and it also decides whether `attach`'s refusal appends the follow-up sentence (`_attach_refusal_follow_up`). For `interview` and `ralplan` the evidence it can ask is weaker than the live belonging test, since their completed shapes drop the fields that test needs: a completed lifecycle and the run's file inside this flow's worktree. So a link rests on the further conditions `_completed_candidate_link` adds (start time, the document produced, the expected reference), never on this alone; loosening this function loosens what may link.
    `execute` keeps the strict field comparison unchanged: a completed execute receipt's own compact shape still carries `worktree.root` and `input.reference`, the identical fields the live test reads, so `_execute_candidate_matches` still answers this correctly once its own lifecycle is checked separately -- this is the one shape of the six that already reached the sentence correctly, and reusing the same field-exact test here is what keeps a genuinely foreign completed receipt sitting in the same worktree (a different real plan, still refused, still without the sentence) from ever being confused with this flow's own. Gated on `lifecycle == "completed"` explicitly, not on "not live": an aborted execute receipt happens to fail the reference comparison anyway, since `ABORTED_FIELDS` drops `input` entirely, but that was never this function's own gate doing the work, and stating it explicitly is what finding 1 asked for rather than leaving it to a coincidence of a different schema.
    `interview` and `ralplan` cannot reuse their own live tests at all: `_interview_candidate_matches` needs `repository`, and `_ralplan_candidate_matches` needs `working_directory` alongside it, and both fields are dropped from every terminal shape either stage ever compacts to -- completed or aborted alike -- so the live test refuses every terminal interview or ralplan candidate a real flow could ever produce, sentence included, before it is ever asked whether the sentence belongs. That was finding 1's own blocking defect: gating on "not live" rather than on `status`/`lifecycle == "completed"` let an *aborted* ledger or receipt clear this function too -- a candidate this flow never finished, pointing the lead at a document that run never produced. Gating on completed explicitly closes that: `interview`'s own `status` and `ralplan`'s own `lifecycle` must read `"completed"`, not merely "anything other than active/nonterminal", before either stage's document is ever consulted.
    Once a candidate has cleared that completed gate, this asks a second, cheaper question: is the candidate's own file (`run_path`'s own parent directory, read through `_execute.canonical_worktree` -- the same git-toplevel resolution every other root comparison in this file already applies, rather than a plain `relative_to`) genuinely inside this flow's own canonical worktree (`state["worktree"]`)? `relative_to` alone answers only "is this path textually nested under that one," which a nested repository's own toplevel -- a git repo at `<worktree>/vendor/nested` with its own completed ledger -- would also pass; canonicalizing the candidate's own directory is what tells that nested repository's own run apart from a run that is genuinely part of this flow's worktree, the same distinction `canonical_worktree` already draws for every other candidate's own root. On its own even that is too weak to ever call belonging -- any terminal run genuinely inside the worktree would pass it -- but it is exactly the evidence the incident itself left behind: an interview or ralplan stage this flow never linked at all carries no `resolved_reference` yet (`stages.<stage>.resolved_reference` is still `None`, since that field is only ever written alongside a kept `run`), so there is nothing sharper on record to ask, and the worktree test alone decides. Once a `resolved_reference` has actually been pinned -- an earlier attach genuinely linked a run here, while it was still live, before it went stale or a replacement candidate showed up -- a sharper question is available and this asks it too: the document this new terminal candidate itself names (`_terminal_candidate_document`: the ledger's own `requirements_path`, the ralplan receipt's own `plan.path`, read straight off the candidate's surviving compact fields, resolved against the flow's own worktree since neither the ledger's `working_directory` nor the receipt's own `working_directory` survives compaction) must resolve to that same stored path. A candidate that shares the worktree but names a different document than the one already on record is refused without the sentence.
    `False` for every read failure, for a candidate that is not actually terminal -- `_candidate_belongs` already accepted a live match, so this is only ever asked about a refusal -- and for a still-live candidate refused for an unrelated reason (a ralplan run begun while its own interview is still active, say, or a stranger from another flow entirely): those candidates were never confirmed as this flow's own, and pointing a lead at "invoke the next stage" over one of them would send them chasing a stage that candidate never actually fed."""
    if stage == "execute":
        try:
            payload = _load(run_path)
        except Exception:
            return False
        if payload.get("lifecycle") != "completed":
            return False
        return _execute_candidate_matches(state, payload)
    if stage == "ralplan":
        try:
            payload = _load(run_path)
        except Exception:
            return False
        if payload.get("lifecycle") != "completed":
            return False
    else:
        try:
            ledger = _parse_ledger(run_path.read_text())
        except (OSError, UnicodeError):
            return False
        if ledger.get("status") != "completed":
            return False
    try:
        flow_root = Path(state["worktree"]).resolve()
    except Exception:
        return False
    try:
        candidate_root, _ = _execute.canonical_worktree(run_path.parent)
    except Exception:
        return False
    if candidate_root != flow_root:
        return False
    stored = state["stages"][stage].get("resolved_reference")
    if not stored:
        return True
    document = _terminal_candidate_document(stage, run_path)
    resolved_document = _resolve_reference_path(document, flow_root)
    resolved_stored = _resolve_reference_path(stored, flow_root)
    if resolved_document is None or resolved_stored is None:
        return False
    return resolved_document == resolved_stored


def _run_started(run_id: str) -> Optional[datetime]:
    """The start a run id's own `YYMMDD-HHMMSS` prefix encodes, naive local time, or `None` when it does not parse; the parse the children's `start` shares (`flow.run_started`)."""
    return _flow.run_started(run_id)


def _completed_candidate_link(state: Dict[str, Any], stage: str, run_path: Path) -> Tuple[bool, Optional[str]]:
    """Whether `attach` may link a completed run the live-only belonging test refuses, and the `resolved_reference` to pin with it.
    The belonging test is live-only because `post-bash` was meant to link every stage run at creation. It did not when a session moved into a worktree after launch, because the hook read the launch checkout's `CLAUDE_PROJECT_DIR` before the worktree it was in (the hook now tries the payload `cwd` first), and a link can still be missed for another reason, such as a start command written in a spelling `post-bash` does not read. An unlinked stage that completes then strands every stage after it, since each reads its expected reference from the one before. So `attach` accepts a completed run on narrower evidence than a live one, and only while the stage has no kept link:
    it is `_candidate_terminal_but_matches` (completed, and its file inside this flow's worktree; for `execute`, its own worktree root and plan reference match this flow's exactly);
    its run directory's own start is no earlier than this fsd run's, which is what keeps an earlier slice's run over the same requirements from linking to a later slice;
    and, for `interview` and `ralplan`, the document it produced resolves to a file that exists inside this worktree, since that path becomes the `resolved_reference` the next stage is matched against. A `ralplan` run over a plan input must also name this flow's own plan.
    A completed `ralplan` receipt keeps no `input`, so for a flow over requirements nothing ties the receipt to them beyond place and time; that residual is the price of not stranding the run."""
    if not _candidate_terminal_but_matches(state, stage, run_path):
        return False, None
    run_start = _run_started(run_path.parent.name)
    flow_start = _run_started(state["run_id"])
    if run_start is None or flow_start is None or run_start < flow_start:
        return False, None
    if stage == "execute":
        return True, None
    if stage == "ralplan" and _expected_ralplan_reference(state) is None:
        # The stage feeding ralplan (interview) is not linked and completed yet, so there is nothing to compare this run against; an unknown expected reference is never a wildcard.
        return False, None
    flow_root = Path(state["worktree"]).resolve()
    document = _resolve_reference_path(_terminal_candidate_document(stage, run_path), flow_root)
    if document is None or not document.is_file():
        return False, None
    try:
        document.resolve().relative_to(flow_root)
    except ValueError:
        return False, None
    if stage == "ralplan" and _expected_ralplan_field(state) == "plan":
        expected = _resolve_reference_path(_expected_ralplan_reference(state), flow_root)
        if expected is None or expected.resolve() != document.resolve():
            return False, None
    return True, str(document)


def _resolved_reference_for_attach(stage: str, run_path: Path) -> Optional[str]:
    """The absolute reference to pin alongside a newly kept link, computed once here -- at the moment a candidate has already passed the stage's own strict belonging test -- from that candidate's own recorded directory while it is still live and readable: interview's own `output_path`, or ralplan's own `plan.path`, each resolved against the literal directory that field was written relative to (`_interview_output_reference`, `_ralplan_resolved_plan_reference`). Stored now so `_expected_ralplan_reference` and `_expected_execute_plan_reference` never again have to re-derive it from a run that may since have compacted to a terminal shape and dropped the very field a relative reference needed to resolve against -- exactly what let a subdirectory-started stage's own chain break one stage later, before this existed. `None` for `execute`, which has no next stage of this flow's own left to compare against, and whenever the candidate's own file cannot actually furnish one -- a read failure, or a field genuinely absent -- in which case the field is committed `null` and a later reader falls back to its own live re-derivation exactly as it did before this existed."""
    if stage == "ralplan":
        try:
            payload = _load(run_path)
        except Exception:
            return None
        resolved = _ralplan_resolved_plan_reference(payload)
        return str(resolved) if resolved is not None else None
    if stage == "interview":
        try:
            ledger = _parse_ledger(run_path.read_text())
        except (OSError, UnicodeError):
            return None
        repository = ledger.get("repository")
        try:
            candidate_root, _ = _execute.canonical_worktree(Path(repository))
        except Exception:
            return None
        resolved = _interview_output_reference(ledger, candidate_root)
        return str(resolved) if resolved is not None else None
    return None


def _execute_occupant(worktree_root: Path) -> Optional[Path]:
    """Whichever nonterminal execute run currently holds this worktree's own per-worktree claim, regardless of which flow started it or whether it belongs to this one. Used only to word the entry-stage gap message when an occupant is in the way of `/kein:execute` (`_execute_occupant_block`, below) -- never to establish or override an association, which `_flow_stage_run` reads from the pin or from the child's own pointer. A read failure reads as no occupant, the same as everywhere else here that treats an unreadable file as no evidence rather than raising."""
    runs_dir = worktree_root / ".agents" / "kein" / "runs"
    try:
        return _execute.find_occupying_run(runs_dir, worktree_root)
    except Exception:
        return None


def _same_path(left: Any, right: Any) -> bool:
    try:
        return Path(left).resolve() == Path(right).resolve()
    except Exception:
        return str(left) == str(right)


def _child_sort_key(run_path: Path) -> Tuple[datetime, str]:
    """Where a run's directory sorts among its siblings: its stamp, then its name, with a name that carries no parseable stamp first."""
    name = run_path.parent.name
    return (_run_started(name) or datetime.min, name)


def _stage_run_root(state_path: Path, stage: str) -> Path:
    """The directory holding this flow's own `stage` run directories: three levels above the fsd state is `<runs>`, the root every state script mints its runs under by default."""
    return Path(os.path.abspath(state_path)).parent.parent.parent / stage


def _read_child(run_path: Path) -> Optional[Dict[str, Any]]:
    try:
        return _load(run_path)
    except (OSError, ValueError, RecursionError):
        return None


def _scan_children(state: Dict[str, Any], stage: str, state_path: Optional[Path]) -> List[Tuple[Path, Dict[str, Any]]]:
    """Every run of `stage` in this flow's own run root whose `flow` pointer names this flow and this stage, oldest first by directory stamp then name, whatever its lifecycle.
    A directory whose stamp does not parse or is earlier than this flow's is not opened. A state that is not a JSON object, has another `workflow`, or carries a `flow` that fails `validate_flow` is not a child. Nothing is scanned without the flow's own path, or when this flow's run id carries no stamp to bound the scan by."""
    flow_start = _run_started(state.get("run_id"))
    if state_path is None or flow_start is None:
        return []
    try:
        candidates = sorted(_stage_run_root(state_path, stage).glob("*/state.json"))
    except OSError:
        return []
    children: List[Tuple[Path, Dict[str, Any]]] = []
    for run_path in candidates:
        started = _run_started(run_path.parent.name)
        if started is None or started < flow_start:
            continue
        payload = _read_child(run_path)
        if payload is None or payload.get("workflow") != stage:
            continue
        pointer = payload.get("flow")
        if _flow.validate_flow(pointer) or pointer["run"] != state.get("run_id") or pointer["stage"] != stage:
            continue
        children.append((run_path, payload))
    children.sort(key=lambda child: _child_sort_key(child[0]))
    return children


def _joined_child(state: Dict[str, Any], stage: str, state_path: Optional[Path]) -> Optional[Tuple[Path, str]]:
    """The one run a reader takes as this flow's `stage` run, with how it was found: `kept` for the pin `stages.<stage>.run` names, `flow` for a child whose own pointer names this flow, or `None`.
    The pin and the scan are read whatever the stage's status, and a `skipped` stage joins nothing. A pin whose referent is live or completed never yields, and neither does one that cannot be read. A pin whose referent is `aborted` yields to the newest child, of any lifecycle, that sorts after the pin's run directory, and stays when there is none.
    With no pin, the newest nonterminal child, else the newest. `None` for the path reads the pin alone."""
    stage_state = state["stages"][stage]
    if stage_state.get("status") == "skipped":
        return None
    pin = stage_state.get("run")
    if pin:
        pin_path = Path(pin)
        if state_path is None:
            return pin_path, "kept"
        payload = _read_child(pin_path)
        if payload is not None and payload.get("lifecycle") == "aborted":
            after = [child for child in _scan_children(state, stage, state_path) if _child_sort_key(child[0]) > _child_sort_key(pin_path)]
            if after:
                return after[-1][0], "flow"
        return pin_path, "kept"
    children = _scan_children(state, stage, state_path)
    if not children:
        return None
    nonterminal_lifecycles = (_execute if stage == "execute" else _ralplan).NONTERMINAL_LIFECYCLES
    nonterminal = [child for child in children if child[1].get("lifecycle") in nonterminal_lifecycles]
    return (nonterminal or children)[-1][0], "flow"


def _flow_stage_run(state: Dict[str, Any], stage: str, state_path: Optional[Path] = None) -> Tuple[Optional[Path], str]:
    """The one resolver every reader of a stage's run goes through: `interview` reads the kept link `stages.interview.run` names, `ralplan` and `execute` read the run `_joined_child` finds.
    Returns `(None, "not applicable")` for `closeout`, `(path, "kept")` for a pin, `(path, "flow")` for a run found by its pointer, `(None, "none")` for an entered stage with nothing joined, and `(None, "not entered")` for a stage that is `pending` or `skipped` with nothing joined. `None` for `state_path` reads the pin alone, the reading every caller had before the pointer."""
    if stage == "closeout":
        return None, "not applicable"
    stage_state = state["stages"][stage]
    if stage == "interview":
        kept = stage_state.get("run")
        if kept:
            return Path(kept), "kept"
    else:
        joined = _joined_child(state, stage, state_path)
        if joined is not None:
            return joined
    if stage_state.get("status") == "entered":
        return None, "none"
    return None, "not entered"


def _resolve_association(state: Dict[str, Any], stage: str, state_path: Optional[Path] = None) -> Optional[Path]:
    path, _ = _flow_stage_run(state, stage, state_path)
    return path


def _unflowed_children(state: Dict[str, Any], stage: str, state_path: Optional[Path]) -> List[Tuple[Path, Dict[str, Any]]]:
    """The runs of `stage` in this flow's own run root that carry no `flow` key, are stamped no earlier than this flow, and that fsd can place in this flow's worktree, oldest first.
    An execute run is placed by its `worktree.root` or `worktree_root`, a nonterminal ralplan run by its `repository` through `canonical_root`, the check `resolve_flow` makes. A terminal ralplan receipt names no worktree, so it is never one of these."""
    flow_start = _run_started(state.get("run_id"))
    if state_path is None or flow_start is None:
        return []
    root = Path(state["worktree"])
    try:
        candidates = sorted(_stage_run_root(state_path, stage).glob("*/state.json"))
    except OSError:
        return []
    found: List[Tuple[Path, Dict[str, Any]]] = []
    for run_path in candidates:
        started = _run_started(run_path.parent.name)
        if started is None or started < flow_start:
            continue
        payload = _read_child(run_path)
        if payload is None or payload.get("workflow") != stage or "flow" in payload:
            continue
        if stage == "execute":
            worktree = payload.get("worktree")
            where = worktree.get("root") if isinstance(worktree, dict) else payload.get("worktree_root")
        elif payload.get("lifecycle") in _ralplan.NONTERMINAL_LIFECYCLES and isinstance(payload.get("repository"), str):
            canonical = _flow.canonical_root(payload["repository"])
            where = str(canonical) if canonical is not None else None
        else:
            where = None
        if _flow.same_worktree(where, root):
            found.append((run_path, payload))
    found.sort(key=lambda child: _child_sort_key(child[0]))
    return found


def _ralplan_output(state: Dict[str, Any], run_path: Path) -> Optional[str]:
    """The plan a ralplan run produced, as an absolute path: the pin's non-null `resolved_reference` when `run_path` is the pin, else the run's own `plan.path`, which `start` stores absolute.
    `None` when the run cannot be read or the value is not absolute: a receipt from before `start` stored `plan.path` absolute names a path relative to a directory it no longer records, and joining it onto this flow's worktree would be a guess."""
    ralplan_stage = state["stages"]["ralplan"]
    stored = ralplan_stage.get("resolved_reference")
    if stored and ralplan_stage.get("run") and _same_path(ralplan_stage["run"], run_path):
        return stored if os.path.isabs(stored) else None
    payload = _read_child(run_path)
    plan = payload.get("plan") if payload is not None else None
    value = plan.get("path") if isinstance(plan, dict) else None
    return value if isinstance(value, str) and os.path.isabs(value) else None


def _plan_of_flow(state: Dict[str, Any], state_path: Optional[Path]) -> Optional[str]:
    """The plan this flow executes: the fsd input's own `reference` when `execute` is the entry stage, else the output of the joined ralplan run once it is `completed`, else `None`."""
    if state["entry"] == "execute":
        return state["input"].get("reference")
    ralplan_run = _resolve_association(state, "ralplan", state_path)
    if ralplan_run is None:
        return None
    payload = _read_child(ralplan_run)
    if payload is None or payload.get("lifecycle") != "completed":
        return None
    return _ralplan_output(state, ralplan_run)


def _stage_input_expected(state: Dict[str, Any], stage: str, state_path: Optional[Path]) -> Tuple[Optional[str], Optional[str]]:
    """What a joined stage run should have started over, as `(expected, None)`, or `(None, reason)` when that is not known, the reason carrying one of the phrases `status` prints.
    For `ralplan`, the completed interview ledger's output when interview led here, and the fsd input's own `reference` when ralplan is the entry over requirements; over a plan there is no requirements document to name. For `execute`, the plan this flow executes."""
    if stage == "ralplan":
        if state["entry"] == "ralplan":
            if state["input"].get("kind") == "requirements":
                return state["input"].get("reference"), None
            return None, "this flow's input is a plan, so there is no requirements document for the pointer to name"
        expected = _expected_ralplan_reference(state)
        if expected is None:
            return None, "interview has not completed, so there is no requirements document to compare against yet"
        return expected, None
    expected = _plan_of_flow(state, state_path)
    if expected is None:
        return None, "ralplan has not completed with a plan path fsd can read, so there is no plan to compare against yet"
    return expected, None


def _seam(state: Dict[str, Any], stage: str, state_path: Optional[Path]) -> Optional[Tuple[Any, Optional[str]]]:
    """Whether the joined run of `stage` started over what the stage before it produced, as `(connected, reason)`: `True` with no reason, `False`, or the string `unverifiable`, the last two with the reason `status` prints. `None` when the stage joins no run.
    A side that is unknown never reads `True`: a run with no pointer, an expected value not known yet, and a run that records no input are each `unverifiable`, and `unverifiable` gates nothing. `False` needs both sides known and their resolved paths different, or a pinned run whose pointer names another fsd run. Observed is the run's own `flow.input`, which the child made absolute."""
    joined = _joined_child(state, stage, state_path)
    if joined is None:
        return None
    run_path = joined[0]
    payload = _read_child(run_path)
    if payload is None:
        return "unverifiable", f"{stage} run {run_path} could not be read, so it records no input fsd can see"
    pointer = payload.get("flow")
    if _flow.validate_flow(pointer):
        return "unverifiable", f"{stage} run {run_path} carries no pointer to a flow, so what it started over is not recorded"
    if pointer["run"] != state["run_id"]:
        return False, f"{stage} run {run_path} belongs to fsd run {pointer['run']}, not to this flow ({state['run_id']})"
    expected, why_unknown = _stage_input_expected(state, stage, state_path)
    if expected is None:
        return "unverifiable", why_unknown
    observed = pointer["input"]
    if observed is None:
        return "unverifiable", f"{stage} run {run_path} records no input, so it cannot be compared with {expected}"
    root = Path(state["worktree"])
    if _resolve_reference_path(expected, root) == _resolve_reference_path(observed, root):
        return True, None
    return False, f"{stage} run {run_path} started over {observed}, but this flow expects {expected}"


def _occupant_is_flows_own(state: Dict[str, Any], occupant: Path) -> bool:
    """Whether `occupant` -- whichever nonterminal execute run holds the worktree's own per-worktree claim -- is this flow's own run: the run `stages.execute.run` pins, or a run whose own `flow` pointer names this flow's run id.
    The pin is trusted outright, by resolved path, with nothing re-read from the run, so a paused-then-resumed flow's own still-live run never reads as a stranger because its file is momentarily unreadable. The pointer is the run's own record, written at its `start`; a `flow` that fails `validate_flow` is not one."""
    kept = state["stages"]["execute"].get("run")
    if kept:
        try:
            if Path(kept).resolve() == occupant.resolve():
                return True
        except Exception:
            pass
    payload = _read_child(occupant)
    pointer = payload.get("flow") if payload is not None else None
    return payload is not None and not _flow.validate_flow(pointer) and pointer["run"] == state.get("run_id")


def _occupant_is_what_enter_once_adopted(state: Dict[str, Any], destination: Path, occupant: Path) -> bool:
    """Whether `occupant` is exactly the run the `enter` of before the pointer would have adopted: nonterminal, started over a plan, that plan the one this flow executes by resolved path, and in this flow's worktree."""
    payload = _read_child(occupant)
    if payload is None or payload.get("lifecycle") not in _execute.NONTERMINAL_LIFECYCLES:
        return False
    input_field = payload.get("input")
    worktree = payload.get("worktree")
    root = worktree.get("root") if isinstance(worktree, dict) else None
    if not isinstance(input_field, dict) or input_field.get("kind") != "plan" or not isinstance(root, str) or not root:
        return False
    flow_root = Path(state["worktree"])
    if not _flow.same_worktree(root, flow_root):
        return False
    expected = _resolve_reference_path(_plan_of_flow(state, destination), flow_root)
    observed = _resolve_reference_path(input_field.get("reference"), Path(root))
    return expected is not None and observed is not None and expected == observed


def _enter_occupant_refusal(state: Dict[str, Any], destination: Path, occupant: Path) -> str:
    message = (
        f"a nonterminal execute run already occupies the worktree at {occupant} and carries no pointer to this flow, so it is not read as this flow's own. "
        f"If it is this flow's own run, pin it with ocs state fsd attach <state> execute {shlex.quote(str(occupant))}; otherwise finish or abort it before entering execute"
    )
    if _occupant_is_what_enter_once_adopted(state, destination, occupant):
        message += ". legacy: enter no longer adopts an occupant run by its plan; a run joins through the pointer its start writes, or through attach"
    return message


def enter(destination: Path, stage: str) -> bool:
    """Marks `stage` entered. Idempotent once entered -- a second call changes nothing -- and it never writes a stage's `run`: a run joins this flow through the pointer its own `start` writes, or through `attach`.
    `execute` alone checks one thing first: whether a nonterminal execute run already occupies the worktree and is not this flow's own (`_occupant_is_flows_own`: the pin, or a run whose pointer names this flow). A stranger occupant refuses the entry, naming the occupant and the `attach` that pins it if it is this flow's own run after all, and leaves `stages.execute.status` at `pending`, which keeps `gap`'s occupant row (`_execute_occupant_block`) reachable: marking execute entered over a stranger would retire that row the moment `post-skill` calls this for a model-invoked `kein:execute`. An occupant that is exactly what this once adopted by its plan gets one more sentence saying so (`_occupant_is_what_enter_once_adopted`). No occupant does not block entry; `ralplan` and `interview` carry no worktree claim and check nothing.
    Returns whether it wrote anything."""
    if stage not in ("interview", "ralplan", "execute"):
        raise ValueError("enter names interview, ralplan, or execute; use `closeout` for the closeout stage")
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    stage_state = state["stages"][stage]
    if stage_state["status"] == "skipped":
        raise ValueError(f"{stage} is skipped for this run")
    if stage_state["status"] == "entered":
        return False
    if stage == "execute":
        occupant = _execute_occupant(Path(state["worktree"]))
        if occupant is not None and not _occupant_is_flows_own(state, occupant):
            raise ValueError(_enter_occupant_refusal(state, destination, occupant))
    candidate = copy.deepcopy(state)
    candidate["stages"][stage]["status"] = "entered"
    _commit(destination, candidate)
    return True


def closeout(destination: Path) -> bool:
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if state["stages"]["closeout"]["status"] == "entered":
        return False
    candidate = copy.deepcopy(state)
    candidate["stages"]["closeout"]["status"] = "entered"
    _commit(destination, candidate)
    return True


def _kept_link_still_live(stage: str, kept_path: Path) -> bool:
    """Whether the run currently sitting behind a stage's own kept link is still live -- nonterminal -- which is what `attach` treats as the one thing worth protecting a kept link against being swapped out from under: a candidate genuinely competing with one this flow is still actively relying on. Read fresh, not from any cached belonging result, since this asks a different question than `_candidate_belongs` does -- not "does this run belong to this flow," which a kept link answers once and for all at the moment it is written, but "is the run this flow already trusts still going," which can only be answered by reading it again. `False` -- meaning nothing left here to protect -- once that run has compacted to a terminal shape (`ralplan`'s and `execute`'s own `lifecycle`, `interview`'s own ledger `status`) or cannot be read at all, the same "absence of evidence is not evidence of a problem" reading every other unreadable-file case here takes; this is what reopens the guard-recovery window (`_guard_action`) to a genuine replacement once the violating run has been aborted, and what lets an unreadable kept association (`GUARD_NO_ASSOCIATION`'s own case) be repaired with a plain `attach` rather than staying stuck forever pointing at a file nothing can read any more."""
    try:
        if stage == "interview":
            return _parse_ledger(kept_path.read_text()).get("status") == "active"
        payload = _load(kept_path)
        nonterminal = _execute.NONTERMINAL_LIFECYCLES if stage == "execute" else _ralplan.NONTERMINAL_LIFECYCLES
        return payload.get("lifecycle") in nonterminal
    except Exception:
        return False


def _attach_refusal_follow_up(state: Dict[str, Any], stage: str, run_path: Path) -> str:
    """The consequence-and-way-forward sentence appended to `attach`'s own refusal, and only when `_candidate_terminal_but_matches` says this candidate is genuinely this flow's own completed `stage` run. Every other refusal -- unreadable, a candidate whose own file lives outside this flow's canonical worktree, an aborted run, or (once a `resolved_reference` is on record) one whose own document does not resolve to it -- keeps the cause-only text: a candidate this flow could never confirm as its own gives a lead nothing to act on.
    `_candidate_terminal_but_matches` can say yes here while `stage` already has a kept `run`, and does so routinely: a `resolved_reference` is never pinned without a kept `run` alongside it, so every candidate that clears the interview/ralplan branch is judged against a stage that is already linked, and the execute branch carries no such gate at all. Saying the stage goes unlinked in that shape is false -- the flow's own rows keep reading the kept link -- so with a kept `run` this says only that the stage stays linked to it and this candidate is not replacing it. Note that the kept run can itself be aborted or unreadable; the sentence then still names it, and closeout stays stranded until it is replaced by a live run.
    With none, the run is refused for missing a condition `_completed_candidate_link` adds beyond being completed and in this worktree -- it started before this fsd run did, its document is gone or outside the worktree, it does not name this flow's own plan, or, for ralplan, interview is not yet linked and completed -- so this names the rule and the way forward without claiming which condition failed."""
    kept = state["stages"][stage].get("run")
    if kept:
        return (
            f" {stage} stays linked to the run already kept at {kept} -- this candidate is not replacing it, and "
            "the rows that read its link keep firing from that kept run, not from this one. If that run is no longer live, "
            "a live run of this stage replaces it; a completed one does not."
        )
    if stage == "ralplan" and _expected_ralplan_reference(state) is None:
        return (
            f" ralplan cannot link, live or completed, until this run's interview is linked and completed, because there is "
            "nothing to match it against yet: attach the interview ledger first, then attach this ralplan run again."
        )
    if stage == "execute":
        condition = "executes this run's own plan"
    elif stage == "ralplan" and _expected_ralplan_field(state) == "plan":
        condition = "names this run's own plan, as a file inside this worktree"
    else:
        condition = "names a document that exists inside this worktree"
    return (
        f" A completed {stage} run links only when it started after this run did ({state['run_id']}) and {condition}; "
        f"this one does not, so {stage} stays unlinked, and the stages after it cannot link either until it is. "
        f"Run {stage} again for this run and attach it while it is live, or attach this run's own completed {stage} run."
    )


def attach(destination: Path, stage: str, run_path: Path) -> None:
    """Pins a stage's run explicitly. `stages.<stage>.run` is written here and by the `post-bash` hook, which still pins a ralplan or execute run it has tested until the hook is trimmed; a ralplan or execute run never writes it for itself, since those join through the `flow` pointer their own `start` writes.
    For `ralplan` and `execute` this is a pin with no belonging test. The state must be nonterminal, the file must exist and load as an object whose `workflow` is the stage (a kind check: a ralplan state is refused under `execute`), and the stage must not be `skipped`; nothing else about the run is asked, whatever its lifecycle, which input it started over or where it lives. The pin is written absolute with `resolved_reference` null, so a pin that replaces an earlier one carries nothing the earlier one resolved, and `pending` moves to `entered`. A call naming the pin's own resolved path writes nothing, live or not, and a different path replaces an existing pin, a live one included: the explicit pin wins. Readers then take a pinned run whatever its lifecycle, except that a pin whose run is `aborted` yields to a newer child that names this flow (`_joined_child`).
    For `interview` it is unchanged: the candidate must be a live ledger passing the interview's own belonging test (`_interview_candidate_belongs`), or this flow's own completed one while the stage has no link (`_completed_candidate_link`); a kept link is never replaced while its own referent is live (`_kept_link_still_live`); and `resolved_reference` is pinned alongside `run` (`_resolved_reference_for_attach`). The refusal names the rule a candidate missed and the way forward (`_attach_refusal_follow_up`)."""
    if stage not in ("interview", "ralplan", "execute"):
        raise ValueError("attach names interview, ralplan, or execute")
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if not run_path.is_file():
        raise ValueError(f"{run_path} does not exist")
    stage_state = state["stages"][stage]
    if stage_state["status"] == "skipped":
        # Checked before any candidate test: a skipped stage never carries a `run` (`validate_state` forbids it), so this cannot pre-empt the same-path no-op below, but it does pre-empt the interview's completed-run route, which reads a completed ledger inside this flow's worktree as a match whatever the stage's own status.
        raise ValueError(f"{stage} is skipped for this run")
    kept = stage_state.get("run")
    if kept:
        try:
            same_path = Path(kept).resolve() == run_path.resolve()
        except Exception:
            same_path = kept == str(run_path)
        if same_path:
            return
    if stage == "interview":
        if _interview_candidate_belongs(state, run_path):
            if kept and _kept_link_still_live(stage, Path(kept)):
                raise ValueError(f"{stage} already has a kept link at {kept}, still live; a kept link is never replaced while it is still live")
            resolved_reference = _resolved_reference_for_attach(stage, run_path)
        else:
            linkable, resolved_reference = (False, None) if kept else _completed_candidate_link(state, stage, run_path)
            if not linkable:
                message = (
                    f"{run_path} does not belong to this flow's {stage} stage: it must be a live run of this flow "
                    "whose own reference matches this flow's by resolved path, in this flow's own canonical worktree, "
                    "or this run's own completed one while the stage has no link."
                )
                if _candidate_terminal_but_matches(state, stage, run_path):
                    message += _attach_refusal_follow_up(state, stage, run_path)
                raise ValueError(message)
        pinned = str(run_path)
    else:
        article = "an" if stage[0] in "aeiou" else "a"
        try:
            payload = _load(run_path)
        except (OSError, UnicodeError, ValueError) as error:
            raise ValueError(f"{run_path} cannot be read as {article} {stage} run: {error}")
        if payload.get("workflow") != stage:
            raise ValueError(f"{run_path} is not {article} {stage} run: its workflow is {payload.get('workflow')!r}")
        resolved_reference = None
        pinned = os.path.abspath(run_path)
    candidate = copy.deepcopy(state)
    candidate_stage = candidate["stages"][stage]
    candidate_stage["run"] = pinned
    candidate_stage["resolved_reference"] = resolved_reference
    if candidate_stage["status"] == "pending":
        candidate_stage["status"] = "entered"
    _commit(destination, candidate)


# ---------------------------------------------------------------------------
# gap


def _question_by_id(state: Dict[str, Any], question_id: Optional[str]) -> Optional[Dict[str, Any]]:
    if not question_id:
        return None
    for item in state.get("questions", []):
        if item.get("id") == question_id:
            return item
    return None


def _parked_question_unanswered(state: Dict[str, Any], task: Dict[str, Any]) -> bool:
    ref = (task.get("parked") or {}).get("decision_ref")
    question = _question_by_id(state, ref)
    return question is not None and question.get("answer") is None


def _execute_occupant_abort_command(occupant: Path) -> str:
    """The single Bash command `_execute_occupant_block` prints for aborting an occupant: `ocs state execute abort <the occupant's own state.json> --reason <text>`, one call with nothing chained to it. `execute abort` builds the aborted receipt from the occupant's saved state alone (always still live here -- `_execute_occupant` only ever returns a nonterminal run) and stamps `aborted_at` itself, so there is no candidate file to produce and nothing here ever calls the Write tool. That is what lets this run as printed while `pre-write` is still denying Write/Edit/MultiEdit/NotebookEdit over this very gap: a separate Write step for a candidate file would be denied by the very row it is meant to clear, and a command that needs no Write step never meets that deadlock.
    `occupant` and the reason are each `shlex.quote`d, so the line still runs as printed when a repository path holds a space or another shell-special character. The reason says what happened: the occupant did not execute this flow's plan, and the flow aborted it so that it could run its own."""
    reason = "occupied the worktree without executing the plan of the fsd flow, so the flow aborted it to run its own plan"
    return f"ocs state execute abort {shlex.quote(str(occupant))} --reason {shlex.quote(reason)}"


def _execute_occupant_run_id(occupant: Path) -> str:
    """The occupant's own run id, read the way `start` itself set it (`run_id = destination.parent.name`, in `execute/scripts/state.py`'s own `start`) rather than from a field inside the file: the run directory's own name. This never needs the file to be readable at all -- there is no read here, only a `Path` attribute -- so it is the one occupant fact `_execute_occupant_facts` can always report, even over a missing, truncated, or otherwise unreadable receipt."""
    return occupant.parent.name


def _execute_occupant_started_at(run_id: str) -> Optional[str]:
    """The start `run_id` itself encodes, parsed back out of its own `YYMMDD-HHMMSS` prefix -- the same encoding `mint_run_dir` writes and every sibling state.py already documents as authoritative ("`run_id` carries the start to the second") -- rather than read from a field no nonterminal execute state actually carries: `NONTERMINAL_FIELDS` has no `started_at` of its own to read. The prefix carries no UTC offset, so this reads back as a naive local wall-clock stamp, exact to the second but not anchored to a zone; that is enough to place one run three days before another without claiming a precision the encoding itself never kept. `None` when the prefix does not parse -- a hand-authored or otherwise malformed run id -- so a guessed start is never printed in its place."""
    match = re.match(r"^(\d{6}-\d{6})-", run_id)
    if match is None:
        return None
    try:
        parsed = datetime.strptime(match.group(1), "%y%m%d-%H%M%S")
    except ValueError:
        return None
    return parsed.isoformat(timespec="seconds")


def _execute_occupant_last_checkpoint(occupant: Path) -> Optional[str]:
    """The time of the occupant's own last write, read off the file's own mtime -- the same fact every sibling state.py already documents as authoritative ("the file's mtime is the last write"), since `checkpoint`'s atomic same-directory replace touches it on every write and a nonterminal state carries no separate `last_checkpoint_at` field of its own. This does not require the file's own JSON to parse, only that it can be stat'd, so a last-checkpoint time can still be reported over a corrupted-but-present receipt even where `_execute_occupant_phase` below cannot read anything out of it. `None` on any stat failure -- a moved, deleted, or permission-denied occupant -- rather than a guessed time."""
    try:
        return datetime.fromtimestamp(occupant.stat().st_mtime).astimezone().isoformat(timespec="seconds")
    except OSError:
        return None


def _execute_occupant_phase(occupant: Path) -> Optional[str]:
    """The occupant's own `phase` -- present on every nonterminal execute state (`NONTERMINAL_FIELDS`) -- read straight off the file. Unlike the other three facts here, this one does need the file to parse as JSON, so it is the fact most likely to go missing over a truncated or mid-write occupant. `None` on any read failure, or when the field is absent or not a non-empty string, rather than a guessed phase."""
    try:
        payload = _load(occupant)
    except Exception:
        return None
    phase = payload.get("phase")
    return phase if isinstance(phase, str) and phase else None


def _execute_occupant_tasks(occupant: Path) -> Optional[str]:
    """The fifth fact `_execute_occupant_block` prints: the occupant's own task ledger, read as an accepted count against its total (`tasks 1/2 accepted`) -- the "task statuses in brief" the plan named alongside phase, and the one fact here that can actually speak to the abort test the block's own message states: a run "whose tasks are accepted, branch pushed, nothing live behind it" may be aborted, and none of run id, start, last checkpoint or phase alone says whether the occupant's tasks were ever accepted. Counted straight off the occupant's own `tasks` list -- present on every nonterminal execute state alongside `phase` -- rather than any derived or cached field, the same way `_execute_occupant_phase` reads `phase` off the same payload. `None` when the file does not parse, or `tasks` is missing, not a list, or empty, exactly as every other fact that needs the file to parse is omitted rather than guessed over the same failures. "Branch pushed" is not a fact any occupant reader can print -- git history, not the occupant's own state, settles that half of the abort test -- and stays the lead's own check, which `decision-policy.md` covers."""
    try:
        payload = _load(occupant)
    except Exception:
        return None
    tasks = payload.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        return None
    accepted = sum(1 for task in tasks if isinstance(task, dict) and task.get("status") == "accepted")
    withdrawn = sum(1 for task in tasks if isinstance(task, dict) and task.get("status") == "withdrawn")
    return f"tasks {accepted}/{len(tasks) - withdrawn} accepted" + (f" ({withdrawn} withdrawn)" if withdrawn else "")


def _execute_occupant_facts(occupant: Path) -> str:
    """The comma-joined facts `_execute_occupant_block` prints before its abort command: run id, start, last checkpoint, phase, and task statuses, in that order, each read by one of the five functions just above. Run id is never missing (it costs no read at all); the other four are each included only when their own reader actually answers, so a fact this function cannot read is left out of the joined text entirely rather than standing in as `unknown` or any other placeholder -- an omission a reader can tell apart from a fact that was read and happened to be short, which a guessed placeholder sitting in the same list could not be told apart from. Start is printed marked as the run id's own local wall clock rather than bare: the run id carries no zone at all, while last checkpoint's own mtime read does, so a reader comparing the two unmarked would be invited to subtract them as though they shared one."""
    run_id = _execute_occupant_run_id(occupant)
    facts = [f"run id {run_id}"]
    started_at = _execute_occupant_started_at(run_id)
    if started_at is not None:
        facts.append(f"started {started_at} (the run id's own local wall clock)")
    last_checkpoint = _execute_occupant_last_checkpoint(occupant)
    if last_checkpoint is not None:
        facts.append(f"last checkpoint {last_checkpoint}")
    phase = _execute_occupant_phase(occupant)
    if phase is not None:
        facts.append(f"phase {phase}")
    tasks = _execute_occupant_tasks(occupant)
    if tasks is not None:
        facts.append(tasks)
    return ", ".join(facts)


def _execute_occupant_block(state: Dict[str, Any]) -> Optional[str]:
    """The reason a `gap` row that would otherwise say `invoke /kein:execute ...` must say instead, when a nonterminal execute run already occupies the worktree and is not this flow's own run: invoking `/kein:execute` again would only be refused a second time by execute's own per-worktree claim, and a binding requirement (`.agents/kein/requirements/260918-unattended-flow.md` Constraints: "A block's reason names an action whose single invocation clears the condition") rules out naming an action whose one invocation cannot clear what is actually blocking. Whether to finish or abort the occupant is the lead's own judgment call, not this flow's own automated one, so this names the facts the lead's occupying-execute-run rule (`decision-policy.md`) judges that call on -- run id, start, last checkpoint, phase, and task statuses (`_execute_occupant_facts`) -- rather than leaving the lead to tell "mine, stale" from "someone else's, live" with nothing but the occupant's path and lifecycle on hand: those two facts alone are exactly what the incident this message exists to fix showed to be not enough, and phase alone still cannot settle the rule's own "tasks accepted" half -- task statuses is the fact that closes that gap. None of the five facts speaks to the rule's other two conjuncts, "branch pushed" and "nothing live behind it": right after the fact list this now says so in as many words -- that these facts identify the run and say how far it got, not whether its work is safe to discard -- and names `git log` and `git status` as where that reads from, the identical pointer `decision-policy.md`'s own occupying-execute-run rule carries; this message is the only text guaranteed in front of the lead at the moment the row fires, so the pointer has to live here too, not only in the reference the lead may or may not have open. Aborting is the one option this names an actual command for, since it is the one that clears this row (it releases the claim `/kein:execute` needs, after which the ordinary row resolves again on its own), and that command is the single Bash call `_execute_occupant_abort_command` builds, runnable as printed even while `pre-write` is denying every Write-tool call over this same row (see that function's own docstring for why a separate Write step would deadlock here) -- it stays last, after every fact, so the facts are read before the command that acts on them. The branch that does not abort names `decision-policy.md`'s own next step, `ocs state fsd closeout <state>`, in full, rather than stopping at the parked question -- stopping there would leave the run active with no closeout, exactly the gap `decision-policy.md`'s own continuation exists to close. `None` when no occupant is in the way, or the occupant is this flow's own (`_occupant_is_flows_own`, the identical test `enter` applies: the pin, or a run whose own pointer names this flow), which is what keeps a resumed, pending, still-live run, and one started from a worktree whose hooks never ran, from reading as a stranger to abort -- the ordinary case, where naming `/kein:execute` is exactly the action that clears the row. An occupant that carries no pointer to this flow but whose run directory is stamped no earlier than this flow's own may be this flow's run started with no pointer, so the block then adds one sentence naming the `attach` that pins it and saying not to abort it. Only `execute` ever needs this: neither `ralplan` nor `interview` refuses to start on an occupied worktree, so their own pending-entry rows never open the gap this closes. This is the one place `_execute_occupant` is read for anything other than association -- purely to word this message, never to attach or substitute a run."""
    occupant = _execute_occupant(Path(state["worktree"]))
    if occupant is None or _occupant_is_flows_own(state, occupant):
        return None
    try:
        lifecycle = _load(occupant).get("lifecycle", "?")
    except Exception:
        lifecycle = "?"
    occupant_started = _run_started(occupant.parent.name)
    flow_started = _run_started(state["run_id"])
    pin_sentence = ""
    if occupant_started is not None and flow_started is not None and occupant_started >= flow_started:
        pin_sentence = (
            "It started after this flow did and carries no pointer to this flow. If it is this flow's own run, run "
            f"ocs state fsd attach <state> execute {shlex.quote(str(occupant))} to pin it, and do not abort it. "
        )
    return (
        f"a nonterminal execute run already occupies the worktree at {occupant} ({lifecycle}), {_execute_occupant_facts(occupant)}; "
        "these facts identify the run and say how far it got -- they do not say whether its work is safe to discard. "
        "Read that from git log and git status: whether what the run produced is committed here, and pushed. It is not "
        "this flow's own run, so invoking /kein:execute would only be refused again by execute's own per-worktree claim. "
        "Judge it on these facts, per this flow's own occupying-execute-run rule: a run whose work this worktree "
        "already holds -- its tasks accepted, its branch pushed, nothing live behind it -- is this worktree's own stale "
        "occupant and may be aborted, with the evidence recorded as an assumption; anything these facts do not settle is "
        "someone's live work, so do not run the abort below -- it destroys work Git does not hold -- and record a question "
        f"with --parks 'whole run', then run ocs state fsd closeout <state>. {pin_sentence}To abort it instead, run this single Bash "
        f"command, which aborts the occupant from its own saved state in one call: {_execute_occupant_abort_command(occupant)}"
    )


def _how_a_run_joins(stage: str) -> str:
    article = "an" if stage[0] in "aeiou" else "a"
    return (
        f"{article} {stage} run joins this flow through the pointer its own start writes: run ocs state {stage} start with this flow's fsd run the only nonterminal one for the worktree and the run directory beside this flow's own, "
        f"or add --flow <fsd state.json> to name it when several runs name the worktree. A run started anywhere else is read only after attach, whatever --flow says, and a run already started without the pointer is pinned by hand: ocs state fsd attach <state> {stage} <path>"
    )


def _unflowed_reason(state: Dict[str, Any], stage: str, run_path: Path, payload: Dict[str, Any], joined: Optional[Path]) -> str:
    """The diagnosis for a run of `stage` that started after this flow in this worktree but carries no pointer to it: its path and lifecycle, that it is not read, and the `attach` that pins it. `joined` is the run this flow reads for the stage instead, or `None` when there is none."""
    lifecycle = payload.get("lifecycle", "?")
    lead = "no run linked yet; " if joined is None else f"{stage} is read from {joined}, but "
    return (
        f"{lead}{run_path} ({lifecycle}) started after this flow in this worktree and carries no pointer to this flow, so it is not read. "
        f"If it is this flow's own {stage} run, pin it: ocs state fsd attach <state> {stage} {shlex.quote(str(run_path))}"
    )


def _false_seam_text(stage: str, reason: str, close_clause: str = "") -> str:
    """The one sentence a false seam is reported in, for `gap`'s diagnosis and for `close`'s refusal: the stage, the reason `_seam` gives, then (after `close_clause`, which only the refusal adds) the `attach` that pins this flow's own run and the `halt` that ends the flow."""
    return (
        f"{stage} is not connected: {reason}. {close_clause}"
        f"If this flow's own {stage} run is a different one, pin it with ocs state fsd attach <state> {stage} <state.json of this flow's own {stage} run>; "
        "to end the flow instead, run ocs state fsd halt <state> --reason <text>"
    )


def _stage_diagnosis(state: Dict[str, Any], stage: str, state_path: Optional[Path]) -> Optional[str]:
    """What `gap` adds for an entered `ralplan` or `execute` stage, or `None` when there is nothing to say. J is the run this flow reads for the stage and U the newest run in its own run root that carries no pointer but started after this flow in this worktree (`_unflowed_children`).
    With no J, the text is `_none_association_reason`: U's path and the `attach` that pins it, else how a run joins. With a J that U sorts after, U's text again, which covers a live run older than U and an aborted pin. Otherwise a J whose seam reads `false` gets its line naming the stage, the expected path and the observed one, with `attach` and `halt` as the two ways out."""
    joined = _joined_child(state, stage, state_path)
    if joined is None:
        return _none_association_reason(state, stage, state_path)
    unflowed = _unflowed_children(state, stage, state_path)
    if unflowed and _child_sort_key(unflowed[-1][0]) > _child_sort_key(joined[0]):
        return _unflowed_reason(state, stage, unflowed[-1][0], unflowed[-1][1], joined[0])
    seam = _seam(state, stage, state_path)
    if seam is not None and seam[0] is False:
        return _false_seam_text(stage, seam[1])
    return None


def _gap_diagnosis(state: Dict[str, Any], state_path: Optional[Path] = None) -> Optional[Dict[str, str]]:
    """What a no-gap `gap()` result adds beside its four existing fields, one text per stage: an entered `interview` whose association reads `none`, and an entered `ralplan` or `execute` for which `_stage_diagnosis` has something to say. `None` when no stage has anything, so a caller can tell "checked, found nothing" from "found one or more" with a single truthiness test.
    `status` carries the same text beside a stage whose association is `none` (`_none_association_reason`), so the two callers cannot drift onto two explanations of one fact. A stage that was never entered contributes nothing, and neither does `closeout`.
    This is called from `gap`'s own `lifecycle != "active"` early return, which reaches it for `paused`, so it has to tolerate a malformed `stages` map: each read is wrapped, and a failure here reads as nothing to report rather than raising out of `gap`. `None` for the path reads pins alone and scans nothing, the reading `gap` has until its caller passes the path."""
    diagnosis: Dict[str, str] = {}
    try:
        for stage in ("interview", "ralplan", "execute"):
            if stage == "interview":
                _, detail = _flow_stage_run(state, stage)
                if detail == "none":
                    diagnosis[stage] = _none_association_reason(state, stage)
            elif state["stages"][stage]["status"] == "entered":
                text = _stage_diagnosis(state, stage, state_path)
                if text is not None:
                    diagnosis[stage] = text
    except Exception:
        return None
    return diagnosis or None


def gap(state: Dict[str, Any], state_path: Optional[Path] = None) -> Dict[str, Any]:
    """`{gap, completed, next, action, diagnosis}` -- a fixed key set on every return this function makes, though `diagnosis` carries content only on the two `gap: False` returns below and is `null` everywhere else. Rows are evaluated in the table's own order and the first satisfied row wins.
    A nonterminal fsd lifecycle is checked before any stage row, so a paused, completed, halted, or aborted run always reports no gap regardless of what the underlying stage evidence would otherwise read. `diagnosis` on that same early return is narrower still: only `paused`, the one nonterminal-but-inactive lifecycle a lead can still act on, ever carries one -- a `completed`, `halted`, or `aborted` run is terminal, and `attach` refuses a terminal state outright before its own belonging test is ever reached, so handing a terminal run's own lead a stage to go remediate would be advice pointed at a door already closed.
    Every row past the first reads a file this script did not just write -- an associated run's state or ledger, or the requirements document it names -- so each row's read is wrapped, and any failure (missing, unreadable, malformed) is treated the same as "an unfinished or unreadable stage gives no row": that row does not fire, and evaluation continues to the next one, rather than the whole check raising.
    Neither row that would otherwise say `invoke /kein:execute ...` -- the entry-stage row and the ralplan-completed row -- fires that action while a nonterminal execute run already occupies the worktree without belonging to this flow: invoking `/kein:execute` again would only be refused by execute's own per-worktree claim, which a single invocation of that action could never clear, so `_execute_occupant_block` names the occupant and the command that does clear it instead (`.agents/kein/requirements/260918-unattended-flow.md` Constraints).
    The execute-derived closeout row fires for a `completed` execute lifecycle, and for a `blocked` one with no task still writing whose parked tasks' questions are all unanswered, or which has no parked task and carries an unanswered whole-run question; it never fires for `aborted`. Leaving `aborted` out is a deliberate narrowing, not an oversight: once `guard`'s own recovery can abort a violating execute run and start its replacement (see `_guard_action`), an aborted receipt with nothing live yet to replace it is inherently ambiguous between "a restart is about to start" and "the lead has given up on execute altogether" -- both leave the exact same tasks-less aborted receipt behind, with nothing left in fsd's own recorded-at-creation state to tell them apart without reintroducing some form of inference. Rather than guess, `gap` simply does not treat an aborted execute, by itself, as evidence of a stage-to-stage gap; this is also what keeps the guard-recovery window (between the abort and the replacement's `start`) from ever producing a false closeout push, since the very same reading covers both cases uniformly. A genuine give-up still reaches a terminal outcome through the ordinary path: the lead (or fsd's own orchestrating skill, watching for it) invokes `ocs state fsd closeout <state>` on its own judgment once it decides execute will not be restarted; `close` then refuses correctly -- `_execute_side_done` requires a `completed` lifecycle, never `aborted` -- naming execute as aborted, not completed, and the lead calls `halt`.
    `diagnosis` (`_gap_diagnosis`) carries content only on the two `gap: False` returns below -- every `gap: True` return commits it as `null` -- and that split is deliberate rather than an oversight. Every `gap: True` row already carries its own actionable `action` naming exactly what to do next; a stage that is merely still running -- the ordinary case behind most of those rows -- has nothing wrong with it for `diagnosis` to report, and adding an unrelated second fact to a row that already has a clear next step would only invite a reader to chase the stage `diagnosis` names instead of the one `action` already points at. `gap` itself stays `False` for the case `diagnosis` exists to surface: a stage that is merely still running must never block a write or a stop through this same path, so an entered-but-unlinked stage is a diagnosis riding along on a no-gap answer, not a new row that would turn "still running" into a gap of its own. A no-gap result has no action of its own to protect from that confusion, and no-gap is exactly the reading issue 1a exposed as silent: `gap` answered "no gap" while `status`, read separately by hand, was the only place that still showed `association: none`. `status` merges this whole dict in (`result.update(gap(state, state_path))`), so `diagnosis` reaches it too, for free and without a second copy of this logic -- deliberate, since a lead reading `status` after a compaction wants the same summary `gap` would have given standing alone, not a narrower one. The key itself is fixed across every return this function makes, `gap: True` or `gap: False` alike, exactly like `completed`, `next`, and `action` already were: a caller can read `result["diagnosis"]` without first checking which row answered, the same convention every other field on this dict already keeps. This is a different fact than `status`'s own per-stage `association_reason`: that field describes the stage row it sits beside, read once per stage regardless of whether anything is wrong; `diagnosis` is advice, offered only for the stage `gap` itself judges worth flagging.
    `state_path` is this fsd state's own path, which the reads of a stage's run need to scan beside it for the children that carry this flow's pointer; with `None` every row reads pins alone, which is what a caller that has no path gets until it passes one. The pointer-less runs and the false seam `diagnosis` names for `ralplan` and `execute` are `_stage_diagnosis`'s."""
    if state["lifecycle"] != "active":
        # `paused` is the only nonterminal-but-inactive lifecycle here; `completed`, `halted`, and `aborted` are all terminal, and `attach` refuses a terminal state outright before its own belonging test is ever reached (see `attach`'s own early return), so a diagnosis handed to a terminal run's lead would name remediation for a door already closed. `status`'s own per-stage `association_reason` is a different fact and is left exactly as it is: it describes the stage row it sits beside, read once per stage regardless of lifecycle, while `diagnosis` here is advice, offered only where the run is still live enough to act on it.
        diagnosis = _gap_diagnosis(state, state_path) if state["lifecycle"] == "paused" else None
        return {"gap": False, "completed": None, "next": None, "action": "no gap", "diagnosis": diagnosis}
    stages = state["stages"]
    entry = state["entry"]
    if stages[entry]["status"] == "pending":
        if entry == "execute":
            blocked = _execute_occupant_block(state)
            if blocked is not None:
                return {"gap": True, "completed": None, "next": entry, "action": blocked, "diagnosis": None}
        target = state["input"].get("reference") or state["input"].get("summary")
        if entry == "ralplan" and "chain" in state:
            # A chained state's ralplan-pending row hands the next ralplan invocation what remains of the requirements and every earlier slice's own receipts, appended after `CHAIN_SUFFIX_SEPARATOR`.
            action = _chain_ralplan_action(Path(target), state)
        else:
            action = f"invoke /kein:{entry} {shlex.quote(target)}"
        return {"gap": True, "completed": None, "next": entry, "action": action, "diagnosis": None}
    if stages["ralplan"]["status"] == "pending":
        try:
            run_path = _resolve_association(state, "interview")
            if run_path is not None:
                payload = _parse_ledger(run_path.read_text())
                if payload.get("status") == "completed":
                    # `stages.interview.resolved_reference`, stored absolute at attach time, takes precedence over a raw re-read of the completed ledger's own `requirements_path` -- possibly relative to a subdirectory `working_directory` the completed shape itself drops -- so a subdirectory-started interview's own row still names a path that actually opens.
                    requirements_reference = stages["interview"].get("resolved_reference") or payload.get("requirements_path")
                    if requirements_reference and _requirements_status(Path(requirements_reference)) == "Approved":
                        return {"gap": True, "completed": "interview", "next": "ralplan",
                                "action": f"invoke /kein:ralplan {shlex.quote(requirements_reference)}", "diagnosis": None}
        except Exception:
            pass
    if stages["execute"]["status"] == "pending":
        try:
            run_path = _resolve_association(state, "ralplan", state_path)
            if run_path is not None:
                payload = _load(run_path)
                if payload.get("lifecycle") == "completed":
                    # The pin's stored `resolved_reference` first, else the receipt's own `plan.path`, which `start` stores absolute; a relative one from before that names no file fsd can place, so the row names nothing (`_ralplan_output`).
                    plan_reference = _ralplan_output(state, run_path)
                    blocked = _execute_occupant_block(state)
                    if blocked is not None:
                        return {"gap": True, "completed": "ralplan", "next": "execute", "action": blocked, "diagnosis": None}
                    if plan_reference is not None:
                        return {"gap": True, "completed": "ralplan", "next": "execute",
                                "action": f"invoke /kein:execute {shlex.quote(plan_reference)}", "diagnosis": None}
        except Exception:
            pass
    if stages["closeout"]["status"] == "pending":
        for stage in ("interview", "ralplan"):
            try:
                run_path = _resolve_association(state, stage, state_path)
                if run_path is None:
                    continue
                payload = _parse_ledger(run_path.read_text()) if stage == "interview" else _load(run_path)
                key = "status" if stage == "interview" else "lifecycle"
                if payload.get(key) == "aborted":
                    return {"gap": True, "completed": stage, "next": "closeout", "action": "run ocs state fsd closeout <state>", "diagnosis": None}
            except Exception:
                continue
        try:
            execute_run = _resolve_association(state, "execute", state_path)
            if execute_run is not None:
                payload = _load(execute_run)
                lifecycle = payload.get("lifecycle")
                if lifecycle == "completed":
                    return {"gap": True, "completed": "execute", "next": "closeout", "action": "run ocs state fsd closeout <state>", "diagnosis": None}
                if lifecycle == "blocked":
                    tasks = payload.get("tasks", [])
                    write_active = any(task.get("status") in _execute.WRITE_ACTIVE_STATUSES for task in tasks)
                    parked = [task for task in tasks if task.get("status") == "parked"]
                    if not write_active and parked and all(_parked_question_unanswered(state, task) for task in parked):
                        return {"gap": True, "completed": "execute", "next": "closeout", "action": "run ocs state fsd closeout <state>", "diagnosis": None}
                    if not write_active and not parked:
                        whole_run = [q for q in state["questions"] if q.get("parks") == "whole run" and q.get("answer") is None]
                        if whole_run:
                            return {"gap": True, "completed": "execute", "next": "closeout", "action": "run ocs state fsd closeout <state>", "diagnosis": None}
        except Exception:
            pass
    return {"gap": False, "completed": None, "next": None, "action": "no gap", "diagnosis": _gap_diagnosis(state, state_path)}


def _none_association_reason(state: Dict[str, Any], stage: str, state_path: Optional[Path] = None) -> str:
    """What `status` reports beside a stage whose association is `"none"`: entered, with no run joined. A stage that is `pending` with nothing joined reads `"not entered"` instead and carries no reason, so a lead sees this text only once the stage has been entered. It is the text `gap` carries as its diagnosis for that stage, so the two cannot drift.
    For `interview` it is the command that links a ledger automatically and the `attach` that pins one. For `ralplan` and `execute` it is the newest run in this flow's own run root that started after this flow in this worktree and carries no pointer, with the `attach` that pins it, and failing that how a run joins: the pointer its own start writes, `--flow` to name the flow, and `attach` for a run that has none."""
    if stage == "interview":
        command = ("ocs validate interview ledger <path>, run against an active ledger whose own "
                   "repository is this flow's canonical worktree and whose output_path resolves inside it")
        return (
            f"no run linked yet; {command} links it automatically. attach links a live run of this flow by the "
            f"identical test, or this run's own completed one that started after it did: ocs state fsd attach <state> {stage} <path>"
        )
    unflowed = _unflowed_children(state, stage, state_path)
    if unflowed:
        return _unflowed_reason(state, stage, unflowed[-1][0], unflowed[-1][1], None)
    return f"no run linked yet; {_how_a_run_joins(stage)}"


def status(state: Dict[str, Any], state_path: Path) -> Dict[str, Any]:
    stage_report = {}
    for stage in STAGES:
        path, detail = _flow_stage_run(state, stage, state_path)
        entry = {"status": state["stages"][stage]["status"], "run": str(path) if path else None, "association": detail}
        if detail == "none":
            entry["association_reason"] = _none_association_reason(state, stage, state_path)
        if path is not None and stage in ("ralplan", "execute"):
            seam = _seam(state, stage, state_path)
            if seam is not None:
                entry["connected"] = seam[0]
                if seam[0] is not True:
                    entry["connected_reason"] = seam[1]
        stage_report[stage] = entry
    result: Dict[str, Any] = {"lifecycle": state["lifecycle"], "entry": state["entry"], "stages": stage_report}
    result.update(gap(state, state_path))
    if "chain" in state:
        result["chain"] = _chain_status(state)
    if "continued" in state:
        # Named unconditionally on `chain`: slice 1 of a chain carries `continued` once it hands off to slice 2, but no `chain` of its own -- the same reason `report`'s own `_continued_lines` does not gate this on `"chain" in state` either.
        result["continued"] = state["continued"]
    return result


# ---------------------------------------------------------------------------
# guard


def _normalize_scope_entry(entry: str, worktree_root: Path) -> str:
    """`execute start` accepts an absolute path or a relative one carrying `..`, as long as it still resolves inside the repository, and the scope it records is exactly whatever text the ledger wrote -- not a canonical form.
    `_scopes_collide` reads scope entries as literal repo-relative text, so an absolute or `..`-bearing entry has to be resolved against the worktree root and re-expressed relative to it before that reading (or `_covers_agents_md`'s own root check) can see what it actually names.
    `state["worktree"]` is itself a resolved path (`canonical_worktree` calls `.resolve()`), but an absolute scope entry the ledger recorded need not be: on macOS a temp directory under `/var/...` is itself a symlink to `/private/var/...`, and `execute start` accepts and stores an absolute scope entry in whichever spelling it was given, unresolved.
    An absolute entry's *parent* is therefore run through `os.path.realpath` -- which does touch the filesystem, unlike the pure `os.path.normpath`/`os.path.relpath` string math that follows -- so it lands in the same resolved form as the worktree root before the two are compared; the entry's own final component is left exactly as named, deliberately not resolved, since `os.path.realpath` on the whole entry would also follow a symlinked leaf: an absolute path to AGENTS.md would resolve to whatever AGENTS.md itself points at if it happens to be a symlink, rather than staying "AGENTS.md" relative to the worktree. A relative entry never introduces a symlink of its own in its directory prefix (the worktree root it is joined to is already resolved) and is left to plain string math."""
    candidate = Path(entry)
    if candidate.is_absolute():
        resolved = Path(os.path.realpath(str(candidate.parent))) / candidate.name
    else:
        resolved = worktree_root / candidate
    normalized = os.path.normpath(str(resolved))
    try:
        return os.path.relpath(normalized, str(worktree_root))
    except ValueError:
        return normalized


def _covers_agents_md(entry: str, worktree_root: Path) -> bool:
    """A root-covers-everything reading this keeps for itself rather than delegating: a scope entry that normalizes to the repository root has no path parts at all, and is treated as covering AGENTS.md unconditionally, before `_scopes_collide` is ever asked about it -- so this does not depend on how `_scopes_collide` happens to read an empty-parts entry on either side of it, only on what `_scope_parts` reports.
    Everything with at least one path part defers to execute's own reading, over the entry normalized relative to the worktree root, folded to lowercase before the comparison: `agents.md`, `Agents.MD`, and every other case variant name the same file AGENTS.md does on the case-insensitive filesystems this repository already has to account for elsewhere (macOS's own `/var` -> `/private/var` symlink, handled just above), so the comparison is case-insensitive unconditionally rather than only where the host filesystem happens to require it."""
    normalized = _normalize_scope_entry(entry, worktree_root)
    if not _execute._scope_parts(normalized):
        return True
    return _execute._scopes_collide(normalized.lower(), "AGENTS.md".lower())


def _guard_action(state: Dict[str, Any], execute_run: Path, state_path: Path) -> str:
    """The recovery `guard` names when it finds a violation in `execute_run`'s own tasks: abort this run and start its replacement, without the offending task, joined into one Bash call with `&&` so no reader ever observes the run aborted with no replacement yet. Chaining the two commands into a single tool call is what actually closes the abort-to-replacement window this action opens: `PostToolUse`/`PreToolUse`/`Stop` fire around whole tool calls, never in the middle of one shell line, so nothing reads fsd's own state between the abort landing and the replacement's start. The replacement joins this flow by the pointer its own `execute start` writes when its run directory sits beside this flow's fsd directory, so no separate `attach` step is named here at all.
    The `--input` names the actual plan this flow is executing (`_plan_of_flow`) rather than a `<plan|brief>` placeholder: this flow always executes a plan, and a `--kind brief` replacement writes no pointer, so it would never join. When the plan cannot be read (should not happen once `guard` has already read a real ledger, but guarded against regardless), a placeholder names what the lead must supply instead of a guess. `--worktree` is likewise the run's own actual worktree rather than a placeholder: `execute start` requires it, so the printed command would fail as given without it. The abort half is `ocs state execute abort <execute_run> --reason <text>`: `execute abort` builds the aborted receipt from the run's saved state alone and stamps `aborted_at` itself, so there is no candidate file and no placeholder for one. Its first argument is `execute_run` itself -- the very state.json `guard` already read to find the violation, and so already knows without asking the lead to name it. The reason says what happened: a task scope meets AGENTS.md, and the run is replaced by one without that task. All four real, substituted values -- `execute_run`, the reason, the plan reference, and the worktree -- are `shlex.quote`d so the line still runs as printed when any of their paths holds a space; the angle-bracket placeholders the lead still has to fill in (`<runs/execute>`, `<s>`, and the rest) are left bare, since they are not values this substitutes at all."""
    plan_reference = _plan_of_flow(state, state_path)
    abort_reason = "a task scope meets AGENTS.md, so this run is aborted and replaced by one without that task"
    plan_argument = shlex.quote(plan_reference) if plan_reference is not None else "<the plan this flow executes>"
    return (
        "if every offending task is still pending or parked, `ocs state execute withdraw "
        f"{shlex.quote(str(execute_run))} <task-id>... --reason <why it will not run>` clears this without restarting: "
        "a withdrawn task never runs, so guard skips it (a task whose own work is in the tree, shown by a park that left diverged paths, cannot be withdrawn, and a task under way is parked first). "
        "Otherwise an existing task's scope cannot change and tasks cannot be removed, and parking the task does "
        "not clear this: its scope is unchanged while parked, so guard keeps failing and close keeps "
        "refusing. The fix is to abort this execute run and start its replacement, without the offending "
        "task, in the same Bash tool call, joined with && so no hook ever observes the run aborted with "
        f"no replacement yet: ocs state execute abort {shlex.quote(str(execute_run))} --reason {shlex.quote(abort_reason)} && "
        "ocs state execute start --run-root <runs/execute> --slug <s> --kind plan --input "
        f"{plan_argument} --worktree {shlex.quote(state['worktree'])} --tasks <replacement-tasks-ledger.json, "
        "without the offending task>. The post-bash hook attaches the replacement automatically once it "
        "strictly belongs -- no attach step is needed. If the run cannot be restarted, close will keep "
        "refusing and the run ends halted"
    )


GUARD_NO_ASSOCIATION = (
    "execute is pinned to {path}, which could not be read; guard cannot check a run it "
    "cannot read, so run `ocs state fsd attach <state.json> execute <path>` with a readable path before "
    "guard can check it"
)


def _guard_failure_message(guard_result: Dict[str, Any]) -> str:
    if "reason" in guard_result:
        return guard_result["reason"]
    names = ", ".join(sorted({violation["task"] for violation in guard_result["violations"]}))
    return f"guard failed: task(s) {names} scope AGENTS.md"


def guard_check(state: Dict[str, Any], state_path: Path) -> Dict[str, Any]:
    """Checks the execute run this flow joins whenever there is one, whatever the stage's own status -- not only while it reads `entered`. A `pending` stage can still have a joined run: `resume` resets a stage to `pending` when its run is still nonterminal, and that run's tasks are exactly what still needs checking across the pause. The run is the one `_flow_stage_run` finds: the pin, else the newest nonterminal child that carries this flow's pointer, else the newest child, so a replacement started after an abort is the one read. Clean whenever there is no run to check at all -- before the stage has any run, entered with none yet (`none`), or a skipped stage (which joins nothing).
    Once a pin exists, a run this cannot actually read is *not* silently clean: it is a check that could not run, and says so, pointing at `attach`, rather than letting the absence of evidence read as the absence of a problem."""
    execute_run, _ = _flow_stage_run(state, "execute", state_path)
    if execute_run is None:
        return {"clean": True, "violations": []}
    try:
        payload = _load(execute_run)
    except Exception:
        return {"clean": False, "violations": [], "reason": GUARD_NO_ASSOCIATION.format(path=execute_run)}
    worktree_root = Path(state["worktree"])
    violations = []
    for task in payload.get("tasks", []):
        if task.get("status") == "withdrawn":
            # A withdrawn task never runs, so its scope writes nothing and cannot be what keeps `close` refusing; it is the way out for a parked task whose scope named AGENTS.md.
            continue
        for entry in task.get("scope") or []:
            if _covers_agents_md(entry, worktree_root):
                violations.append({"task": task.get("id"), "scope_entry": entry})
    result: Dict[str, Any] = {"clean": not violations, "violations": violations}
    if violations:
        result["action"] = _guard_action(state, execute_run, state_path)
    return result


def guard(destination: Path) -> Dict[str, Any]:
    """The CLI's own entry point for `guard`, distinct from `guard_check` (the pure read `close` and `halt` also call internally)."""
    state = _load(destination)
    return guard_check(state, destination)


# ---------------------------------------------------------------------------
# close / halt / resume, and the retrospective's location while execute is still nonterminal.
#
# A retrospective written directly under `ocs state-dir retros/` while execute has not yet reached a completed receipt is an untracked file outside `.agents/kein/runs/`, which is the only prefix execute's own fingerprint excludes -- so it would count as drift on the very next `execute reconcile`.
# `close` refuses a `--retro` outside `.agents/kein/runs/` on the `paused` outcome while execute's own run is still nonterminal (this fsd run's own `runs/fsd/<run>/` directory, itself excluded from every workflow's fingerprint the same way, is the natural place to point it); once execute reaches a terminal lifecycle, or was never started, the check no longer applies.
# `close` only relocates the file, to the durable `retros/<YYMMDD>-<slug>.md` path, on the `completed` outcome; a `paused` outcome or a refusal leaves the file exactly where it was handed to it.


def _run_slug(run_id: str) -> str:
    parts = run_id.split("-", 2)
    return parts[2] if len(parts) == 3 else run_id


def _durable_retro_path(state: Dict[str, Any]) -> Path:
    root = Path(state["worktree"])
    slug = _run_slug(state["run_id"])
    today = datetime.now().astimezone().strftime("%y%m%d")
    return root / ".agents" / "kein" / "retros" / f"{today}-{slug}.md"


def _retro_missing_ids(text: str, state: Dict[str, Any]) -> List[str]:
    """The retrospective is the durable copy of every assumption, question, and lesson this run recorded, so it has to cite all of them, not merely one -- a retro that names only the first of three parked questions would silently drop the other two from the record the next reader inherits.
    Returns the ids it does not cite, in minting order, so a refusal can name exactly what is missing."""
    ids = ([item["id"] for item in state["assumptions"]]
           + [item["id"] for item in state["questions"]]
           + [item["id"] for item in state["lessons"]])
    return [identifier for identifier in ids if not re.search(rf"\b{re.escape(identifier)}\b", text)]


def _execute_stage_reachable(state: Dict[str, Any], state_path: Path) -> bool:
    """False once interview or ralplan has aborted: the flow ends at closeout without execute ever running (gap's own row for it), so there is nothing there for `close` to wait on."""
    for stage in ("interview", "ralplan"):
        try:
            run_path = _resolve_association(state, stage, state_path)
            if run_path is None:
                continue
            payload = _parse_ledger(run_path.read_text()) if stage == "interview" else _load(run_path)
            key = "status" if stage == "interview" else "lifecycle"
            if payload.get(key) == "aborted":
                return False
        except Exception:
            continue
    return True


def _execute_side_done(state: Dict[str, Any], state_path: Path) -> bool:
    """Whether `execute`'s side of the flow is done for `close`'s purposes: either the run this flow joins is a completed receipt, or none joined because interview or ralplan aborted first, so the flow was never going to reach it. An `execute` run that itself aborted, or one that is simply absent while nothing upstream aborted (execute has not been reached yet), is not done."""
    execute_run = _resolve_association(state, "execute", state_path)
    if execute_run is None:
        return not _execute_stage_reachable(state, state_path)
    try:
        payload = _load(execute_run)
    except Exception:
        return False
    return payload.get("lifecycle") == "completed"


def _execute_lifecycle_or_none(state: Dict[str, Any], state_path: Path) -> Optional[str]:
    execute_run = _resolve_association(state, "execute", state_path)
    if execute_run is None:
        return None
    try:
        return _load(execute_run).get("lifecycle")
    except Exception:
        return None


def _execute_not_done_message(state: Dict[str, Any], state_path: Path) -> str:
    """`close`'s and `halt`'s refusal text naming execute's current status, read through `_resolve_association` like every other reader: the run the stage's pin names, or the child whose own pointer names this flow."""
    read_run = _resolve_association(state, "execute", state_path)
    try:
        status = (_load(read_run).get("lifecycle") if read_run is not None else None) or "not started"
    except Exception:
        status = "not started"
    return f"execute is {status}, not completed"


def _seam_blocker(state: Dict[str, Any], state_path: Path) -> Optional[str]:
    """`close`'s refusal when a stage run this flow joins started over something other than what the stage before it produced: the first of `ralplan` then `execute` whose seam reads `False`, worded with the stage, the reason `_seam` gives, the `attach` that pins this flow's own run and the `halt` that ends the flow. `None` when every joined seam reads `True` or `unverifiable`, since a side that is unknown never gates; only `close` is gated, so `halt` and `continue` do not read this."""
    for stage in ("ralplan", "execute"):
        seam = _seam(state, stage, state_path)
        if seam is not None and seam[0] is False:
            return _false_seam_text(stage, seam[1], f"close will not complete a flow whose {stage} run started over something other than what the stage before it produced. ")
    return None


def close(destination: Path, retro_path: Path, next_action: Optional[str]) -> None:
    """Three outcomes, checked in this order.
    `paused`, when some fsd question is unanswered, regardless of execute's own state -- a question can exist with execute already completed or never started at all (before a ralplan/interview abort, or an AGENTS.md story turned into a whole-run question), and a paused run must still be reachable then, not carried past the open question into `completed`.
    Failing that, `completed`, when execute's side of the flow is done -- either a completed receipt, or never reached at all because interview or ralplan aborted first -- and no joined stage reads a false seam (`_seam_blocker`), which refuses before anything moves.
    Failing both, close refuses and names the unfinished stage.
    This ordering is what keeps 'execute completed with a leftover unanswered question' (pauses) distinct from 'execute still has work to do and nothing is unanswered' (refuses, once the only question was answered and nothing else remains but execute itself).

    While execute is still nonterminal (its own run exists and has not reached a terminal lifecycle) and the outcome here is `paused`, the retrospective must live under this worktree's `.agents/kein/runs/` -- the one prefix every workflow's fingerprint excludes -- so it cannot register as drift on `execute reconcile` while execute is still live.
    On `completed`, the file is moved to its durable path before the checkpoint that names that path is committed (unless `--retro` already names the durable path, in which case nothing moves): if the commit is then refused, the move is undone and the run stays `active`, exactly as `close` found it, so the caller can retry; if the move itself fails, its OSError propagates before anything is committed, and the run is likewise untouched."""
    state = _load(destination)
    if state["lifecycle"] != "active":
        raise ValueError(f"close requires an active run; lifecycle is {state['lifecycle']}")
    root = Path(state["worktree"])
    current_hash = _read_agents_md_hash(root)
    if state["agents_md"][-1].get("sha256") != current_hash:
        raise ValueError("AGENTS.md changed since the current span began")
    guard_result = guard_check(state, destination)
    if not guard_result["clean"]:
        raise ValueError(_guard_failure_message(guard_result))
    if not retro_path.is_file():
        raise ValueError(f"{retro_path} does not exist")
    retro_text = retro_path.read_text()
    missing_ids = _retro_missing_ids(retro_text, state)
    if missing_ids:
        raise ValueError(f"retrospective does not cite every assumption, question, and lesson id; missing {', '.join(missing_ids)}")
    unanswered = [item for item in state["questions"] if item.get("answer") is None]
    candidate = copy.deepcopy(state)
    if unanswered:
        execute_lifecycle = _execute_lifecycle_or_none(state, destination)
        if execute_lifecycle is not None and execute_lifecycle not in _execute.TERMINAL_LIFECYCLES:
            runs_prefix = (root / ".agents" / "kein" / "runs").resolve()
            try:
                retro_path.resolve().relative_to(runs_prefix)
            except ValueError:
                raise ValueError(
                    f"while execute is still {execute_lifecycle}, --retro must be a path under {runs_prefix} "
                    f"(this fsd run's own directory is a safe choice), so it cannot register as drift on "
                    f"execute's own worktree fingerprint before execute reaches a terminal receipt; got {retro_path}"
                )
        candidate["lifecycle"] = "paused"
        candidate["retrospective"] = str(retro_path)
        candidate["next_action"] = next_action or ("paused: answer " + ", ".join(item["id"] for item in unanswered) + ", then resume")
        _commit(destination, candidate)
    elif _execute_side_done(state, destination):
        seam_blocker = _seam_blocker(state, destination)
        if seam_blocker is not None:
            raise ValueError(seam_blocker)
        durable = _durable_retro_path(state)
        already_durable = retro_path.resolve() == durable.resolve()
        if not already_durable and durable.exists():
            raise ValueError(f"a retrospective already exists at {durable}; move or rename it before closing")
        candidate["lifecycle"] = "completed"
        candidate["retrospective"] = str(durable)
        candidate["next_action"] = next_action or "completed"
        if not already_durable:
            durable.parent.mkdir(parents=True, exist_ok=True)
            retro_path.replace(durable)
        try:
            _commit(destination, candidate)
        except Exception:
            # The move (if any) already landed, but the checkpoint it was moved for did not: put the file back where `close` found it, so the run -- still `active`, since nothing committed -- can be retried exactly as it stood before this call.
            if not already_durable:
                durable.replace(retro_path)
            raise
    else:
        raise ValueError(_execute_not_done_message(state, destination))


def _structural_close_blocker(state: Dict[str, Any], state_path: Path) -> Optional[str]:
    """The part of `close`'s refusal surface that does not depend on the retrospective file it is handed: AGENTS.md drift, a guard violation, execute genuinely unfinished with nothing left unanswered, or a false seam once execute's side is done.
    The false seam is carried here because `halt` is refused when this returns `None`: without it `halt` would answer "close would succeed" while `close` refuses, and a flow with a false seam could end neither way. When none of these hold, close would succeed given any valid retrospective, so halting would be premature."""
    root = Path(state["worktree"])
    current_hash = _read_agents_md_hash(root)
    if state["agents_md"][-1].get("sha256") != current_hash:
        return "AGENTS.md changed since the current span began"
    guard_result = guard_check(state, state_path)
    if not guard_result["clean"]:
        return _guard_failure_message(guard_result)
    if any(item.get("answer") is None for item in state["questions"]):
        return None
    if _execute_side_done(state, state_path):
        return _seam_blocker(state, state_path)
    return _execute_not_done_message(state, state_path)


def halt(destination: Path, reason: str, next_action: Optional[str]) -> None:
    state = _load(destination)
    if state["lifecycle"] != "active":
        raise ValueError(f"halt requires an active run; lifecycle is {state['lifecycle']}")
    if not reason or not reason.strip():
        raise ValueError("halt needs --reason <text>")
    blocker = _structural_close_blocker(state, destination)
    if blocker is None:
        raise ValueError("halt is refused: close would succeed")
    candidate = copy.deepcopy(state)
    candidate["lifecycle"] = "halted"
    candidate["halt"] = {"reason": reason.strip()}
    candidate["next_action"] = next_action or f"halted: {reason.strip()}"
    _commit(destination, candidate)


def resume(destination: Path, next_action: Optional[str]) -> None:
    """Refuses while any question is unanswered.
    It also refuses, rather than guessing, if execute's associated run exists but cannot actually be read (corrupt or otherwise unparseable): the load is not wrapped, so that error surfaces the same way any other refusal does.
    Otherwise it moves `paused -> active`, opens a new `agents_md` span over AGENTS.md's current bytes (keeping earlier spans), and always resets `closeout` to `pending`.
    Whether it also resets `execute` to `pending` depends on whether the execute run this flow joins is present and nonterminal at that moment -- the one case this resets. It writes no `run`: a run joined by its own pointer is found again by every reader, whatever the stage's status, and a pin the stage already carries is left as it is.
    In every other case, `execute`'s own stage is left exactly as it was, and only `closeout` resets, so the next `gap` decides where the run goes from what it finds rather than from anything `resume` assumed. Four situations route through that one "leave it alone" branch:
    `execute`'s associated run is present and already terminal: a completed receipt, in which case `gap` reports the same execute-derived row again and the next action is `closeout`, or an aborted one, in which case `gap` fires no execute-derived row (see `gap`) and the lead decides between a restart and `closeout`;
    upstream (`interview` or `ralplan`) aborted before `execute` was ever going to run, in which case `gap` reports the same aborted-stage row again and the next action is `closeout`;
    `ralplan` completed but `execute` was never entered (a question paused the run before the lead invoked it), in which case `gap` reports the ralplan-completed row again and the next action is to invoke `execute`;
    or `execute` was entered but joined no run at all, in which case `gap` finds no evidence either way and reports no gap until a run joins through its pointer or `attach` pins one."""
    state = _load(destination)
    if state["lifecycle"] != "paused":
        raise ValueError(f"resume requires a paused run; lifecycle is {state['lifecycle']}")
    unanswered = [item for item in state["questions"] if item.get("answer") is None]
    if unanswered:
        raise ValueError("cannot resume while a question is unanswered: " + ", ".join(item["id"] for item in unanswered))
    candidate = copy.deepcopy(state)
    root = Path(candidate["worktree"])
    execute_run = _resolve_association(state, "execute", destination)
    execute_payload = _load(execute_run) if execute_run is not None else None
    execute_terminal_or_absent = execute_run is None or (execute_payload is not None and execute_payload.get("lifecycle") in _execute.TERMINAL_LIFECYCLES)
    if not execute_terminal_or_absent:
        candidate["stages"]["execute"]["status"] = "pending"
    candidate["stages"]["closeout"] = {"status": "pending", "run": None, "resolved_reference": None}
    candidate["agents_md"] = list(candidate["agents_md"]) + [{"span_started_at": _now(), "sha256": _read_agents_md_hash(root)}]
    candidate["lifecycle"] = "active"
    candidate["next_action"] = next_action or "reassess the current stage's gap"
    _commit(destination, candidate)


def _git_output(root: Path, *args: str) -> Optional[bytes]:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    return result.stdout if result.returncode == 0 else None


def _agents_md_hash_at(root: Path, commit: str) -> Optional[str]:
    """AGENTS.md's hash in `commit`'s tree, or `None` when that tree has no AGENTS.md -- the same `None` `_read_agents_md_hash` gives an absent file."""
    content = _git_output(root, "cat-file", "blob", f"{commit}:AGENTS.md")
    return None if content is None else _sha256_bytes(content)


def respan(destination: Path, from_ref: str, reason: str, next_action: Optional[str]) -> None:
    """Opens a new `agents_md` span on an active run whose AGENTS.md changed because the branch took a commit from elsewhere -- a rebase onto, or a merge of, `from_ref` -- rather than because the run edited it.
    Without it such a run has only `halt`: `close` and `continue` both refuse on the drift before anything else, and `resume`, the other span builder, needs a paused run that `close` can no longer produce.
    Checked against the commit where this branch last shared history with `from_ref` (their merge-base), so `from_ref` moving on after the rebase does not refuse: the worktree's AGENTS.md is exactly HEAD's, no commit between that base and HEAD touched AGENTS.md, and the base's AGENTS.md is those same bytes. An edit, revert, or deletion the run made in an ordinary commit after the base is refused.
    What git cannot show is whether the base itself belongs to someone else: `--from HEAD~1` over the run's own earlier commit passes, and so does a merge whose resolution sets AGENTS.md back to an older base's bytes, since `rev-list`'s history simplification follows the parent that matches. The span records the ref as given, the commit the check used, and the reason, so either choice is on the record."""
    state = _load(destination)
    if state["lifecycle"] != "active":
        raise ValueError(f"respan requires an active run; lifecycle is {state['lifecycle']}")
    if not reason or not reason.strip():
        raise ValueError("respan needs --reason <text>")
    if not from_ref or not from_ref.strip() or from_ref.startswith("-"):
        raise ValueError("respan needs --from <ref>, the branch or commit the AGENTS.md change came from")
    root = Path(state["worktree"])
    current_hash = _read_agents_md_hash(root)
    if state["agents_md"][-1].get("sha256") == current_hash:
        raise ValueError("AGENTS.md has not changed since the current span began; there is nothing to respan")
    head = _git_output(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    ref_commit = _git_output(root, "rev-parse", "--verify", "--quiet", f"{from_ref}^{{commit}}")
    if head is None:
        raise ValueError(f"{root} has no HEAD commit to check AGENTS.md against")
    if ref_commit is None:
        raise ValueError(f"--from {from_ref} does not name a commit in {root}")
    head = head.decode().strip()
    base = _git_output(root, "merge-base", ref_commit.decode().strip(), head)
    if base is None:
        raise ValueError(f"--from {from_ref} shares no history with HEAD")
    base = base.decode().strip()
    if base == head:
        raise ValueError(f"--from {from_ref} already contains HEAD; name the branch or commit this branch took the AGENTS.md change from, such as the one it was rebased onto")
    if _agents_md_hash_at(root, head) != current_hash:
        raise ValueError("AGENTS.md differs from HEAD's; respan accepts only a committed AGENTS.md")
    touched = _git_output(root, "rev-list", f"{base}..{head}", "--", "AGENTS.md")
    if touched is None or touched.strip():
        raise ValueError(f"this branch changed AGENTS.md after it last shared history with {from_ref}; respan accepts only an AGENTS.md this branch took from {from_ref} unchanged")
    if _agents_md_hash_at(root, base) != current_hash:
        raise ValueError(f"AGENTS.md differs from {from_ref}'s; respan accepts only an AGENTS.md this branch took from {from_ref} unchanged")
    candidate = copy.deepcopy(state)
    candidate["agents_md"] = list(candidate["agents_md"]) + [{
        "span_started_at": _now(), "sha256": current_hash,
        "respan": {"from": from_ref, "commit": base, "reason": reason.strip()},
    }]
    if next_action:
        candidate["next_action"] = next_action
    _commit(destination, candidate)


def abort(destination: Path, reason: str, next_action: Optional[str]) -> None:
    state = _load(destination)
    if state["lifecycle"] in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if not reason or not reason.strip():
        raise ValueError("abort needs --reason <text>")
    candidate = copy.deepcopy(state)
    candidate["lifecycle"] = "aborted"
    candidate["next_action"] = next_action or f"aborted: {reason.strip()}"
    _commit(destination, candidate)


# ---------------------------------------------------------------------------
# report


def _chain_slices_lines(state: Dict[str, Any], state_path: Path) -> List[str]:
    """`report`'s own `## Slices` section for a chained state: one line per earlier slice in chain order (its own plan path, ralplan receipt path, execute receipt path, covered ids, and continue reason, the reason collapsed to one line with `_one_line` so a multi-line `--reason` cannot itself start a line that reads as a criterion bullet), then one line for this state itself marked as the current slice (its own plan, ralplan receipt, and execute receipt, each or `none linked`), never its covered ids or reason since this state has not necessarily continued as of this report. A predecessor `_chain_status` could not read reports as one list line naming that instead of the earlier-slice walk -- the current slice's own line depends on nothing upstream, so it still prints."""
    chain_view = _chain_status(state)
    lines = ["## Slices", ""]
    if "error" in chain_view:
        lines.append(f"- {chain_view['error']}")
    else:
        for earlier in chain_view["earlier_slices"]:
            lines.append(
                f"- slice {earlier['slice']}: plan {earlier['plan'] or 'none linked'}, "
                f"ralplan receipt {earlier['ralplan'] or 'none linked'}, "
                f"execute receipt {earlier['execute'] or 'none linked'}, "
                f"covered {', '.join(earlier['covered'])}, continued because: {_one_line(earlier['reason'])}"
            )
    lines.append(
        f"- slice {chain_view['slice']} (this state): plan {_slice_plan_path(state, state_path) or 'none linked'}, "
        f"ralplan receipt {_chain_receipt_path(state, 'ralplan', state_path) or 'none linked'}, "
        f"execute receipt {_chain_receipt_path(state, 'execute', state_path) or 'none linked'}"
    )
    lines.append("")
    return lines


def _continued_lines(state: Dict[str, Any]) -> List[str]:
    """`report`'s own `## Continued` section, present on any state carrying `continued` -- a slice `continue` has already closed, whether or not that same state also carries `chain`: slice 1 of a chain carries `continued` once it hands off to slice 2, but no `chain` of its own, so `_chain_slices_lines`'s own current-slice line, gated on `"chain" in state`, never runs for it and never names a successor either. This is the one place a state's own successor is named unconditionally on `chain`, rather than folded into `_chain_slices_lines`'s own current-slice line, which deliberately withholds covered ids and reason for a state that has not necessarily continued as of that report -- once it has, this section names them instead, the reason collapsed to one line with `_one_line` for the identical reason `_chain_slices_lines` already collapses one. Empty on a state carrying no `continued` at all, so a caller can simply extend `lines` with this unconditionally."""
    continued = state.get("continued")
    if continued is None:
        return []
    return ["## Continued", "",
            f"successor {continued['next']}, covering {', '.join(continued['covered'])}, because: {_one_line(continued['reason'])}",
            ""]


def report(state: Dict[str, Any], state_path: Path) -> str:
    lines: List[str] = []
    if state["lifecycle"] == "halted":
        lines += ["## Halted", "", (state.get("halt") or {}).get("reason", ""), ""]
    if "chain" in state:
        lines += _chain_slices_lines(state, state_path)
    lines += _continued_lines(state)
    lines += ["## Assumptions", ""]
    if state["assumptions"]:
        for item in state["assumptions"]:
            lines.append(f"- {item['id']} ({item['stage']}): {item['decision']} -- chose {item['chosen']}; "
                         f"reversal cost: {item['reversal_cost']} ({item['where']})")
    else:
        lines.append("None.")
    lines += ["", "## Parked questions", ""]
    if state["questions"]:
        # `answer()` refuses every terminal lifecycle (`TERMINAL_LIFECYCLES`), so an unanswered question on a
        # terminal run -- most concretely one `halt` recorded after a structural refusal ended a pause attempt --
        # cannot actually be answered by re-invoking /kein:fsd; the invitation below is withheld precisely where
        # `answer()` itself would refuse, rather than only for `halted` by name.
        terminal = state["lifecycle"] in TERMINAL_LIFECYCLES
        for item in state["questions"]:
            unanswered = not item.get("answer")
            state_word = f"answered: {item['answer']}" if item.get("answer") else "unanswered"
            line = f"- {item['id']} ({item['stage']}): {item['question']} -- {state_word}; parks {item['parks']}."
            if unanswered and not terminal:
                line += " Answer by re-invoking /kein:fsd with the answers."
            lines.append(line)
    else:
        lines.append("None.")
    lines += ["", "## Lesson proposals", ""]
    if state["lessons"]:
        for index, lesson_item in enumerate(state["lessons"], start=1):
            lines.append(f"{index}. {lesson_item['id']}: {lesson_item['line']} -- {lesson_item['why']} (vetoable)")
    else:
        lines.append("None.")
    lines += ["", "## Retrospective", ""]
    lines.append(state.get("retrospective") or "None.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# assume / question / answer / lesson


def assume(destination: Path, stage: str, decision: str, chosen: str, alternatives: List[str],
           reversal_cost: str, where: str, next_action: Optional[str]) -> str:
    state = _load(destination)
    if state["lifecycle"] in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    candidate = copy.deepcopy(state)
    new_id = _mint_id([item["id"] for item in candidate["assumptions"]], "A")
    candidate["assumptions"].append({
        "id": new_id, "stage": stage, "decision": decision, "chosen": chosen,
        "alternatives": alternatives, "reversal_cost": reversal_cost, "where": where,
    })
    if next_action:
        candidate["next_action"] = next_action
    _commit(destination, candidate)
    return new_id


def question(destination: Path, stage: str, question_text: str, options: List[str], recommended: str,
             why_irreversible: str, parks: str, next_action: Optional[str]) -> str:
    state = _load(destination)
    if state["lifecycle"] in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    candidate = copy.deepcopy(state)
    new_id = _mint_id([item["id"] for item in candidate["questions"]], "Q")
    candidate["questions"].append({
        "id": new_id, "stage": stage, "question": question_text, "options": options,
        "recommended": recommended, "why_irreversible": why_irreversible, "parks": parks, "answer": None,
    })
    if next_action:
        candidate["next_action"] = next_action
    _commit(destination, candidate)
    return new_id


def answer(destination: Path, question_id: str, text: str, next_action: Optional[str]) -> None:
    state = _load(destination)
    if state["lifecycle"] in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if not text or not text.strip():
        raise ValueError("answer needs --text <text>")
    candidate = copy.deepcopy(state)
    target = next((item for item in candidate["questions"] if item["id"] == question_id), None)
    if target is None:
        raise ValueError(f"no such question: {question_id}")
    if target.get("answer") is not None:
        raise ValueError(f"{question_id} is already answered")
    target["answer"] = text.strip()
    if next_action:
        candidate["next_action"] = next_action
    _commit(destination, candidate)


def lesson(destination: Path, line: str, why: str, next_action: Optional[str]) -> str:
    state = _load(destination)
    if state["lifecycle"] in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    candidate = copy.deepcopy(state)
    new_id = _mint_id([item["id"] for item in candidate["lessons"]], "L")
    candidate["lessons"].append({"id": new_id, "line": line, "why": why})
    if next_action:
        candidate["next_action"] = next_action
    _commit(destination, candidate)
    return new_id


# ---------------------------------------------------------------------------
# start


def _find_nonterminal_fsd_run(run_root: Path, worktree_root: Path, exclude: Optional[Path] = None) -> Optional[Path]:
    if not run_root.exists():
        return None
    excluded = exclude.resolve() if exclude is not None else None
    for state_path in sorted(run_root.glob("*/state.json")):
        if excluded is not None and state_path.resolve() == excluded:
            continue
        try:
            payload = _load(state_path)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
            continue
        if payload.get("lifecycle") in NONTERMINAL_LIFECYCLES and Path(payload.get("worktree", "")).resolve() == worktree_root.resolve():
            return state_path
    return None


def start(destination: Path, input_text: str, worktree_path: Path, next_action: Optional[str]) -> None:
    if destination.exists():
        raise ValueError(f"{destination} already exists; a run is started once")
    root, _ = _execute.canonical_worktree(worktree_path)
    run_root = destination.parent.parent
    occupant = _find_nonterminal_fsd_run(run_root, root, exclude=destination)
    if occupant is not None:
        payload = _load(occupant)
        raise ValueError(f"a nonterminal fsd run already exists for this worktree: {occupant} ({payload.get('lifecycle')})")
    classification = classify_input(input_text, root)
    entry = classification["entry"]
    order = ("interview", "ralplan", "execute")
    entry_index = order.index(entry)
    stages = {stage: {"status": "skipped" if index < entry_index else "pending", "run": None, "resolved_reference": None}
              for index, stage in enumerate(order)}
    stages["closeout"] = {"status": "pending", "run": None, "resolved_reference": None}
    span = {"span_started_at": _now(), "sha256": _read_agents_md_hash(root)}
    target = classification["reference"] or classification["summary"]
    candidate = {
        "schema_version": SCHEMA_VERSION, "workflow": "fsd", "run_id": destination.parent.name,
        "lifecycle": "active", "worktree": str(root), "entry": entry,
        "input": {"kind": classification["kind"], "reference": classification["reference"], "summary": classification["summary"]},
        "agents_md": [span], "halt": None, "stages": stages,
        "assumptions": [], "questions": [], "lessons": [],
        "retrospective": None,
        "next_action": next_action or f"invoke /kein:{entry} {target}",
    }
    _commit(destination, candidate)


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
    return _execute.mint_run_dir(args.run_root, args.slug) / "state.json"


# ---------------------------------------------------------------------------
# continue: ends slice k and starts slice k+1 across two commits in one call. Between those two commits both states are briefly nonterminal at once; if the second commit then fails, the rollback below removes what the first one wrote, so a failed call never leaves the next slice orphaned behind a slice k that itself never closed.
#
# Refuses before writing anything: every check below reads only the file(s) already on disk and raises without touching either state, so a failure part-way through validation leaves slice k exactly as it was found. Once every check has passed, both candidates are built in memory and each is checked against `validate_transition` before either is committed, so a candidate that would fail its own transition check is never the reason a write is left half-done.


def _acceptance_criteria(path: Path) -> List[Tuple[str, str]]:
    """The requirements document's own `- [ ]` / `- [x]` lines under `## Acceptance criteria`, in document order, numbered AC1, AC2, ... -- the only identity this document already carries for its own criteria, since neither the template nor this reader assigns one otherwise. Read with `_interview_validate._section_body`, which stops at the next `#`/`##`/`###` heading, so a checkbox that sits under a later heading such as `## Deferred items` is never counted. An empty list when the section is missing, or carries no line `CHECKBOX_PATTERN` actually matches -- a checkbox with nothing after it on its own line is skipped rather than counted with empty text, so numbering can shift past a blank one instead of ever mixing its own text with a neighboring line's."""
    text = Path(path).read_text()
    body = _interview_validate._section_body(text, "## Acceptance criteria")
    if not body:
        return []
    return [(f"AC{index}", match.group(1).strip()) for index, match in enumerate(CHECKBOX_PATTERN.finditer(body), start=1)]


def _chain_requirements_path(state: Dict[str, Any]) -> Optional[Path]:
    """The requirements document a chained state's `continue` reads criteria from, and stores as its successor's own `input.reference`: decided on this state's own `entry`, the same way `_expected_ralplan_reference` decides which reference `ralplan` has to match -- never on `input.kind` first. At entry `interview`, `stages.interview.resolved_reference` or the completed ledger's own `requirements_path` -- the identical reading `gap`'s own interview row already uses, gated the same way on the kept ledger's current `status` reading `completed` before the stored value is ever trusted -- whatever `input.kind` this run started with: a still-Draft requirements document classifies to `interview` too (`classify_input`), and its own `input.reference` names that Draft, never the Approved document the interview goes on to produce, so checking `input.kind` first would read the Draft's own path back as though it were already the interview's output. At entry `ralplan` over a requirements input, this state's own `input.reference` directly -- the only entry that can name a requirements document itself, with no interview between it and this run's own start. `None` for an execute-entry run, or a ralplan-entry run over a plan document -- neither ever names a requirements document to continue from. Always an absolute path: a relative value is joined onto `state["worktree"]` with the same plain join `classify_input` applies, with no further `.resolve()`."""
    if state["entry"] == "interview":
        run_path = _resolve_association(state, "interview")
        if run_path is None:
            return None
        try:
            ledger = _parse_ledger(run_path.read_text())
        except (OSError, UnicodeError):
            return None
        if ledger.get("status") != "completed":
            return None
        raw = state["stages"]["interview"].get("resolved_reference") or ledger.get("requirements_path")
    elif state["entry"] == "ralplan" and state["input"].get("kind") == "requirements":
        raw = state["input"].get("reference")
    else:
        return None
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = Path(state["worktree"]) / path
    return path


def _chain_predecessors(state: Dict[str, Any], override: Optional[Dict[Path, Dict[str, Any]]] = None) -> List[Tuple[Path, Dict[str, Any]]]:
    """Every earlier slice of this state's own chain, walked back through `chain.previous` from slice k-1 to slice 1 and returned in slice order (slice 1 first). Raises `ValueError` the moment a predecessor cannot be trusted: unreadable, invalid against `validate_state`, missing its own `continued` (a slice `continue` never actually closed), a slice number that does not step down by exactly one, or a path already walked -- a cycle a corrupted `chain.previous` could otherwise loop on forever. An empty list when this state carries no `chain` at all, i.e. it is slice 1 itself.
    `override` maps a predecessor's own resolved path to the payload this walk should read for it instead of loading it from disk: `continue_chain` passes the closed candidate it is about to commit for the slice it is ending, keyed by that slice's own resolved path, so the walk from its own successor -- built before either of `continue_chain`'s two writes -- reads that slice's own `continued` from memory rather than from a file that does not carry it yet. Every other predecessor is still read from disk, exactly as without an override; `None` (every caller but `continue_chain`'s own action builder) reads every predecessor from disk, unchanged."""
    chain = state.get("chain")
    if chain is None:
        return []
    collected: List[Tuple[Path, Dict[str, Any]]] = []
    seen_paths: set = set()
    current_path = chain["previous"]
    expected_slice = chain["slice"] - 1
    while True:
        path = Path(current_path)
        try:
            resolved = path.resolve()
        except Exception:
            resolved = path
        if resolved in seen_paths:
            raise ValueError(f"earlier slice could not be read: {path} repeats a path this chain already walked")
        seen_paths.add(resolved)
        payload = override.get(resolved) if override else None
        if payload is None:
            try:
                payload = _load(path)
            except Exception:
                raise ValueError(f"earlier slice could not be read: {path}")
        if validate_state(payload):
            raise ValueError(f"earlier slice could not be read: {path} is not a valid fsd state")
        if "continued" not in payload:
            raise ValueError(f"earlier slice could not be read: {path} carries no continued")
        predecessor_chain = payload.get("chain")
        actual_slice = predecessor_chain["slice"] if predecessor_chain else 1
        if actual_slice != expected_slice:
            raise ValueError(f"earlier slice could not be read: {path} does not step down by one slice")
        collected.append((path, payload))
        if predecessor_chain is None:
            break
        current_path = predecessor_chain["previous"]
        expected_slice = predecessor_chain["slice"] - 1
    collected.reverse()
    return collected


def _one_line(text: str) -> str:
    """`text` collapsed onto a single line: every run of whitespace, embedded newlines included, becomes one space. A `--reason` a lead wrote across more than one line would otherwise break the one-line-per-slice shape of `gap`'s own chain suffix and `report`'s own `## Slices` section, and a line born partway through such a reason could itself start with `- AC<n>:`, indistinguishable from a genuine remaining-criterion bullet. `status`'s own `chain` key never calls this: it keeps a reason exactly as recorded."""
    return " ".join(text.split())


def _chain_receipt_path(payload: Dict[str, Any], stage: str, state_path: Path) -> Optional[str]:
    """The absolute path of the `stage` run a slice joined, read the way every reader reads it: through `_resolve_association` over the slice's own payload and its own `state_path`, so a slice that closed with no pin still names the child its own run id and pointer find. Each earlier slice passes its own path, never this state's. `None` when that slice joined no run for the stage."""
    run_path = _resolve_association(payload, stage, state_path)
    return str(run_path) if run_path is not None else None


def _slice_plan_path(payload: Dict[str, Any], state_path: Path) -> Optional[str]:
    """The plan a slice's own `ralplan` stage produced, by the precedence `gap`'s own ralplan-completed row gives this question (`_ralplan_output`): the pin's `resolved_reference` when the joined run is the pin, else the joined run's own `plan.path`, which `start` stores absolute. `None` when the slice joined no ralplan run or the receipt names no absolute plan path."""
    run_path = _resolve_association(payload, "ralplan", state_path)
    if run_path is None:
        return None
    return _ralplan_output(payload, run_path)


def _chain_status(state: Dict[str, Any], override: Optional[Dict[Path, Dict[str, Any]]] = None) -> Dict[str, Any]:
    """The one read `status`, `report`, `gap`'s own entry row, and `continue_chain`'s own next-slice action all share for a chained state -- exactly the `status` `chain` key's own shape, so `status` can assign this return value to that key with nothing further to build: `slice` and `previous`, straight from this state's own `chain`, are always present; `requirements`, `covered_by_earlier_slices`, `remaining`, and `earlier_slices` are present together once the read succeeds, or missing in favor of a single `error` key worded `could not be read` either way: `earlier slice could not be read: <path>` from `_chain_predecessors`, or `requirements document could not be read: <path>` when the linked path itself no longer opens. A caller tests `"error" in result` rather than catching anything of its own.
    `covered_by_earlier_slices` is the union of every earlier slice's own `continued.covered`, de-duplicated and sorted by criterion number -- "covered by earlier slices" is a fact about the whole chain behind this state, not only its immediate predecessor. `remaining` is every criterion the requirements document holds, in document order, that is not in that union, each carrying its own text. `earlier_slices` walks the same predecessors in slice order, each entry naming its own state path, plan path, ralplan and execute receipt paths, covered ids, and continue reason.
    `override` is passed straight through to `_chain_predecessors`; see that function's own docstring for what it is for."""
    chain = state["chain"]
    result: Dict[str, Any] = {"slice": chain["slice"], "previous": chain["previous"]}
    try:
        predecessors = _chain_predecessors(state, override)
        requirements_path = _chain_requirements_path(state)
        if requirements_path is None:
            raise ValueError("no approved requirements document is linked to this run to continue from")
        try:
            criteria = _acceptance_criteria(requirements_path)
        except Exception as exc:
            raise ValueError(f"requirements document could not be read: {requirements_path}") from exc
        covered_by_earlier_slices: List[str] = []
        for _, payload in predecessors:
            for criterion_id in payload["continued"]["covered"]:
                if criterion_id not in covered_by_earlier_slices:
                    covered_by_earlier_slices.append(criterion_id)
        covered_by_earlier_slices.sort(key=lambda criterion_id: int(criterion_id[2:]))
        remaining = [{"id": criterion_id, "text": text} for criterion_id, text in criteria
                     if criterion_id not in covered_by_earlier_slices]
        earlier_slices = []
        for path, payload in predecessors:
            predecessor_chain = payload.get("chain")
            continued = payload["continued"]
            earlier_slices.append({
                "slice": predecessor_chain["slice"] if predecessor_chain else 1,
                "state": str(path),
                "plan": _slice_plan_path(payload, path),
                "ralplan": _chain_receipt_path(payload, "ralplan", path),
                "execute": _chain_receipt_path(payload, "execute", path),
                "covered": continued["covered"],
                "reason": continued["reason"],
            })
        result["requirements"] = str(requirements_path)
        result["covered_by_earlier_slices"] = covered_by_earlier_slices
        result["remaining"] = remaining
        result["earlier_slices"] = earlier_slices
    except Exception as exc:
        result["error"] = str(exc)
    return result


def _chain_ralplan_action(requirements_path: Path, state: Dict[str, Any], override: Optional[Dict[Path, Dict[str, Any]]] = None) -> str:
    """The action for a chained state whose `ralplan` is pending: the ordinary `invoke /kein:ralplan <requirements path>` gap already prints for any ralplan-pending row, then `CHAIN_SUFFIX_SEPARATOR`, then one suffix naming this slice's own number, each remaining acceptance criterion as `AC<n>` with its own text, the instruction to give this slice's own plan a path of its own, and, for every earlier slice, its own plan path, ralplan receipt path, execute receipt path, and continue reason (`_one_line`d, so a multi-line `--reason` stays on the one line its own slice occupies) -- covered criteria are never named here, only what remains is this slice's own planner's business. When the chain's own history cannot be read, `_chain_status`'s own error message (already worded `could not be read`) follows the same head instead, so the row still fires with something actionable.
    `override` is passed straight through to `_chain_status`, for `continue_chain`'s own call computing the next slice's own action before either of its two writes, reading the slice it is ending from the closed candidate it is about to commit rather than from the file that does not carry `continued` yet."""
    head = f"invoke /kein:ralplan {shlex.quote(str(requirements_path))}"
    chain_view = _chain_status(state, override)
    if "error" in chain_view:
        return head + CHAIN_SUFFIX_SEPARATOR + chain_view["error"]
    lines = [f"slice {chain_view['slice']} of a chain.",
             "remaining acceptance criteria for this slice's own ralplan to plan for:"]
    for item in chain_view["remaining"]:
        lines.append(f"- {item['id']}: {item['text']}")
    lines.append("give this slice's own plan a path of its own, not a path an earlier slice's own plan already used.")
    lines.append("earlier slices:")
    for earlier in chain_view["earlier_slices"]:
        lines.append(
            f"- slice {earlier['slice']}: plan {earlier['plan'] or 'none linked'}, "
            f"ralplan receipt {earlier['ralplan'] or 'none linked'}, "
            f"execute receipt {earlier['execute'] or 'none linked'}, "
            f"continued because: {_one_line(earlier['reason'])}"
        )
    return head + CHAIN_SUFFIX_SEPARATOR + "\n".join(lines)


def _ralplan_entry_stages() -> Dict[str, Dict[str, Any]]:
    """The `stages` shape `start` already builds for an approved-requirements input -- interview skipped, ralplan pending, execute pending, closeout pending -- factored out here so the next slice `continue` mints carries the identical shape `chain`'s own cross-field rule requires, without re-deriving it from `start`'s own entry-classification logic, which this call already knows does not apply here."""
    order = ("interview", "ralplan", "execute")
    entry_index = order.index("ralplan")
    stages = {stage: {"status": "skipped" if index < entry_index else "pending", "run": None, "resolved_reference": None}
              for index, stage in enumerate(order)}
    stages["closeout"] = {"status": "pending", "run": None, "resolved_reference": None}
    return stages


def _mint_stamp() -> str:
    return f"{_execute.datetime.now().astimezone():%y%m%d-%H%M%S}"


def _mint_chain_destination(run_root: Path, slug: str) -> Path:
    """The next slice's own state.json, minted with `_execute.mint_run_dir` over the same run root and slug slice 1 already used, so every slice shares one slug and one run root. Because the slug is shared, a mint in the same wall-clock second as slice k's own directory would name that same directory -- a directory `mint_run_dir` never checks for existence on its own -- so this checks first, and when it collides, waits for the clock `mint_run_dir` itself reads (the `datetime` in `_execute`'s own module namespace) to move to the next second before minting once more. Only a second collision, after that wait, is ever refused: two mints a full second apart landing on the same name would mean the clock itself is not advancing, not an ordinary race."""
    first = _execute.mint_run_dir(run_root, slug)
    if not first.exists():
        return (first / "state.json").resolve()
    stamp_parts = first.name.split("-", 2)
    first_stamp = f"{stamp_parts[0]}-{stamp_parts[1]}"
    while _mint_stamp() == first_stamp:
        time.sleep(0.02)
    second = _execute.mint_run_dir(run_root, slug)
    if second.exists():
        raise ValueError(f"{second} already exists; continue could not mint a fresh run directory for the next slice, even after waiting a second")
    return (second / "state.json").resolve()


def continue_chain(destination: Path, covered: List[str], reason: str) -> Path:
    """Ends the slice at `destination` and starts its successor in one call, refusing in the order below and leaving `destination`'s bytes and the run root's own listing untouched on every refusal; only once every check has passed does this mint the next slice's own directory and commit its opening checkpoint, then commit `destination` as `completed` with `continued` recording what it handed off. If minting that opening checkpoint itself raises -- its own directory created but nothing written into it -- the empty directory is removed before the error is re-raised; if the second commit raises instead, the next slice's file and its directory are both removed before the error is re-raised. Either way, a failed call leaves only `destination` on record, still active, never a stray empty run directory alongside it."""
    destination = Path(destination).resolve()
    state = _load(destination)
    if state.get("lifecycle") != "active":
        raise ValueError(f"continue requires an active run; lifecycle is {state.get('lifecycle')}")
    if not reason or not reason.strip():
        raise ValueError("continue needs --reason <text>")
    requirements_path = _chain_requirements_path(state)
    if requirements_path is None:
        raise ValueError("no approved requirements document is linked to this run to continue from")
    try:
        requirements_approved = _requirements_status(requirements_path) == "Approved"
    except (OSError, UnicodeError):
        # A path this state already carries can still go missing or unreadable between when it was recorded and now; that reads the same as no approved document at all, not as an error this call lets escape uncaught.
        requirements_approved = False
    if not requirements_approved:
        raise ValueError("no approved requirements document is linked to this run to continue from")
    unanswered = [item for item in state["questions"] if item.get("answer") is None]
    if unanswered:
        raise ValueError("cannot continue while a question is unanswered: " + ", ".join(item["id"] for item in unanswered))
    if _execute_lifecycle_or_none(state, destination) != "completed":
        raise ValueError(_execute_not_done_message(state, destination))
    root = Path(state["worktree"])
    current_hash = _read_agents_md_hash(root)
    if state["agents_md"][-1].get("sha256") != current_hash:
        raise ValueError("AGENTS.md changed since the current span began")
    predecessors = _chain_predecessors(state)

    seen_ids: List[str] = []
    for item in covered:
        if item not in seen_ids:
            seen_ids.append(item)
    if not seen_ids:
        raise ValueError("--covered names no acceptance criterion")

    criteria = _acceptance_criteria(requirements_path)
    criteria_ids = {criterion_id for criterion_id, _ in criteria}
    for criterion_id in seen_ids:
        if criterion_id not in criteria_ids:
            raise ValueError(f"--covered names no such acceptance criterion: {criterion_id}")

    already_covered: set = set()
    for _, payload in predecessors:
        already_covered.update(payload["continued"]["covered"])
    if all(criterion_id in already_covered for criterion_id in seen_ids):
        raise ValueError("--covered adds no acceptance criterion not already covered")

    covered_sorted = sorted(seen_ids, key=lambda criterion_id: int(criterion_id[2:]))
    remaining = [criterion_id for criterion_id, _ in criteria
                 if criterion_id not in already_covered and criterion_id not in seen_ids]
    if not remaining:
        raise ValueError("no acceptance criterion would remain for the next slice")

    run_root = destination.parent.parent
    occupant = _find_nonterminal_fsd_run(run_root, root, exclude=destination)
    if occupant is not None:
        occupant_payload = _load(occupant)
        raise ValueError(f"a nonterminal fsd run already exists for this worktree: {occupant} ({occupant_payload.get('lifecycle')})")

    slug = _run_slug(state["run_id"])
    next_destination = _mint_chain_destination(run_root, slug)

    next_slice = (state.get("chain") or {}).get("slice", 1) + 1
    next_candidate = {
        "schema_version": SCHEMA_VERSION, "workflow": "fsd", "run_id": next_destination.parent.name,
        "lifecycle": "active", "worktree": state["worktree"], "entry": "ralplan",
        "input": {"kind": "requirements", "reference": str(requirements_path), "summary": state["input"]["summary"]},
        "agents_md": [{"span_started_at": _now(), "sha256": current_hash}],
        "halt": None, "stages": _ralplan_entry_stages(),
        "assumptions": copy.deepcopy(state["assumptions"]),
        "questions": copy.deepcopy(state["questions"]),
        "lessons": copy.deepcopy(state["lessons"]),
        "retrospective": None,
        "next_action": "",
        "chain": {"previous": str(destination), "slice": next_slice},
    }
    closed_candidate = copy.deepcopy(state)
    closed_candidate["lifecycle"] = "completed"
    closed_candidate["retrospective"] = None
    closed_candidate["continued"] = {"covered": covered_sorted, "reason": reason.strip(), "next": str(next_destination)}
    closed_candidate["next_action"] = f"continued in {next_destination}"

    # The next slice's own action is computed here, before either write, with the slice this call is ending read from `closed_candidate` -- the one place its own `continued` already exists -- rather than from `destination`'s own file, which does not carry it until the second commit below lands.
    next_candidate["next_action"] = _chain_ralplan_action(requirements_path, next_candidate, {destination: closed_candidate})

    next_errors = validate_transition(None, next_candidate)
    if next_errors:
        raise ValueError("; ".join(next_errors))
    closed_errors = validate_transition(state, closed_candidate)
    if closed_errors:
        raise ValueError("; ".join(closed_errors))

    try:
        _commit(next_destination, next_candidate)
    except Exception:
        try:
            next_destination.parent.rmdir()
        except OSError:
            pass
        raise
    try:
        _commit(destination, closed_candidate)
    except Exception:
        try:
            next_destination.unlink()
        except OSError:
            pass
        try:
            next_destination.parent.rmdir()
        except OSError:
            pass
        raise
    return next_destination


# ---------------------------------------------------------------------------
# CLI


def _split_csv(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)

    validate_parser = commands.add_parser("validate")
    validate_parser.add_argument("state", type=Path)

    checkpoint_parser = commands.add_parser("checkpoint", help="promote a hand-authored candidate; the escape hatch for a state no transition names")
    checkpoint_parser.add_argument("destination", type=Path)
    checkpoint_parser.add_argument("candidate", type=Path)

    start_parser = commands.add_parser("start", help="classify the input mechanically and open the first checkpoint")
    start_parser.add_argument("destination", type=Path, nargs="?",
                              help="state.json path; omit and pass --run-root with --slug to have one named for you")
    start_parser.add_argument("--run-root", type=Path, default=None, help="mint <run-root>/<YYMMDD-HHMMSS>-<slug>/state.json instead of naming it")
    start_parser.add_argument("--slug", default=None, help="run slug, used with --run-root")
    start_parser.add_argument("--input", required=True, dest="input_text", help="a path to requirements or a plan, or free idea text")
    start_parser.add_argument("--worktree", type=Path, default=None, help="any path inside the canonical worktree; defaults to cwd")
    start_parser.add_argument("--next", dest="next_action", default=None)

    enter_parser = commands.add_parser("enter", help="mark a stage entered; idempotent, leaves any existing association untouched")
    enter_parser.add_argument("state", type=Path)
    enter_parser.add_argument("stage", choices=("interview", "ralplan", "execute"))

    attach_parser = commands.add_parser("attach", help="pin a stage's run explicitly")
    attach_parser.add_argument("state", type=Path)
    attach_parser.add_argument("stage", choices=("interview", "ralplan", "execute"))
    attach_parser.add_argument("path", type=Path)

    gap_parser = commands.add_parser("gap", help="print {gap, completed, next, action, diagnosis}")
    gap_parser.add_argument("state", type=Path)

    status_parser = commands.add_parser("status", help="lifecycle, per-stage association (kept, flow, none or not entered) and whether it connects to the stage before, and gap")
    status_parser.add_argument("state", type=Path)

    assume_parser = commands.add_parser("assume", help="record a reversible decision taken on its recommended option")
    assume_parser.add_argument("state", type=Path)
    assume_parser.add_argument("--stage", required=True)
    assume_parser.add_argument("--decision", required=True)
    assume_parser.add_argument("--chosen", required=True)
    assume_parser.add_argument("--alternatives", default="", help="comma-separated")
    assume_parser.add_argument("--reversal-cost", required=True, dest="reversal_cost")
    assume_parser.add_argument("--where", required=True)
    assume_parser.add_argument("--next", dest="next_action", default=None)

    question_parser = commands.add_parser("question", help="record an irreversible decision that parks the tasks or stories depending on it")
    question_parser.add_argument("state", type=Path)
    question_parser.add_argument("--stage", required=True)
    question_parser.add_argument("--question", required=True, dest="question_text")
    question_parser.add_argument("--options", default="", help="comma-separated")
    question_parser.add_argument("--recommended", required=True)
    question_parser.add_argument("--why-irreversible", required=True, dest="why_irreversible")
    question_parser.add_argument("--parks", required=True, help="task or story ids this question parks, or 'whole run'")
    question_parser.add_argument("--next", dest="next_action", default=None)

    answer_parser = commands.add_parser("answer", help="fill a question's answer once, from unanswered to answered")
    answer_parser.add_argument("state", type=Path)
    answer_parser.add_argument("question_id")
    answer_parser.add_argument("--text", required=True)
    answer_parser.add_argument("--next", dest="next_action", default=None)

    lesson_parser = commands.add_parser("lesson", help="propose an AGENTS.md line, never applying it")
    lesson_parser.add_argument("state", type=Path)
    lesson_parser.add_argument("--line", required=True)
    lesson_parser.add_argument("--why", required=True)
    lesson_parser.add_argument("--next", dest="next_action", default=None)

    guard_parser = commands.add_parser("guard", help="list every execute task whose scope meets AGENTS.md; exits nonzero if any do")
    guard_parser.add_argument("state", type=Path)

    closeout_parser = commands.add_parser("closeout", help="enter the closeout stage")
    closeout_parser.add_argument("state", type=Path)

    close_parser = commands.add_parser("close", help="paused when a question is unanswered; else completed when execute is a completed receipt; else refuses")
    close_parser.add_argument("state", type=Path)
    close_parser.add_argument("--retro", required=True, type=Path, dest="retro_path")
    close_parser.add_argument("--next", dest="next_action", default=None)

    continue_parser = commands.add_parser("continue", help="end this slice and start the next, chained to it")
    continue_parser.add_argument("state", type=Path)
    continue_parser.add_argument("--covered", required=True, help="comma-separated acceptance criterion ids, e.g. AC1,AC3")
    continue_parser.add_argument("--reason", required=True, help="what the next slice needs that this one could not take")

    halt_parser = commands.add_parser("halt", help="the end state for a run close refused; refused when close would succeed")
    halt_parser.add_argument("state", type=Path)
    halt_parser.add_argument("--reason", required=True)
    halt_parser.add_argument("--next", dest="next_action", default=None)

    report_parser = commands.add_parser("report", help="the final report, in every lifecycle")
    report_parser.add_argument("state", type=Path)

    resume_parser = commands.add_parser("resume", help="paused -> active; refuses while a question is unanswered")
    resume_parser.add_argument("state", type=Path)
    resume_parser.add_argument("--next", dest="next_action", default=None)

    respan_parser = commands.add_parser("respan", help="open a new AGENTS.md span on an active run whose AGENTS.md came, unchanged, from --from's history")
    respan_parser.add_argument("state", type=Path)
    respan_parser.add_argument("--from", required=True, dest="from_ref", help="the branch or commit this branch took the AGENTS.md change from")
    respan_parser.add_argument("--reason", required=True)
    respan_parser.add_argument("--next", dest="next_action", default=None)

    abort_parser = commands.add_parser("abort", help="set the terminal aborted lifecycle")
    abort_parser.add_argument("state", type=Path)
    abort_parser.add_argument("--reason", required=True)
    abort_parser.add_argument("--next", dest="next_action", default=None)

    args = parser.parse_args()
    try:
        if args.command == "validate":
            errors = validate_state(_load(args.state))
            if errors:
                for error in errors:
                    print(error, file=sys.stderr)
                return 1
            return 0
        if args.command == "checkpoint":
            checkpoint(args.destination, args.candidate)
            print(args.destination)
            return 0
        if args.command == "start":
            destination = _resolve_start_destination(args)
            worktree = args.worktree or Path.cwd()
            start(destination, args.input_text, worktree, args.next_action)
            print(destination)
            return 0
        if args.command == "enter":
            enter(args.state, args.stage)
            print(args.state)
            return 0
        if args.command == "attach":
            attach(args.state, args.stage, args.path)
            print(args.state)
            return 0
        if args.command == "gap":
            print(json.dumps(gap(_load(args.state), args.state), indent=2, sort_keys=True))
            return 0
        if args.command == "status":
            print(json.dumps(status(_load(args.state), args.state), indent=2, sort_keys=True))
            return 0
        if args.command == "assume":
            new_id = assume(args.state, args.stage, args.decision, args.chosen, _split_csv(args.alternatives),
                            args.reversal_cost, args.where, args.next_action)
            print(new_id)
            return 0
        if args.command == "question":
            new_id = question(args.state, args.stage, args.question_text, _split_csv(args.options),
                              args.recommended, args.why_irreversible, args.parks, args.next_action)
            print(new_id)
            return 0
        if args.command == "answer":
            answer(args.state, args.question_id, args.text, args.next_action)
            print(args.state)
            return 0
        if args.command == "lesson":
            new_id = lesson(args.state, args.line, args.why, args.next_action)
            print(new_id)
            return 0
        if args.command == "guard":
            result = guard(args.state)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0 if result["clean"] else 1
        if args.command == "closeout":
            closeout(args.state)
            print(args.state)
            return 0
        if args.command == "close":
            close(args.state, args.retro_path, args.next_action)
            print(args.state)
            return 0
        if args.command == "continue":
            next_path = continue_chain(args.state, _split_csv(args.covered), args.reason)
            print(next_path)
            return 0
        if args.command == "halt":
            halt(args.state, args.reason, args.next_action)
            print(args.state)
            return 0
        if args.command == "report":
            print(report(_load(args.state), args.state), end="")
            return 0
        if args.command == "resume":
            resume(args.state, args.next_action)
            print(args.state)
            return 0
        if args.command == "respan":
            respan(args.state, args.from_ref, args.reason, args.next_action)
            print(args.state)
            return 0
        if args.command == "abort":
            abort(args.state, args.reason, args.next_action)
            print(args.state)
            return 0
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
