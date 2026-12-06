#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import copy
from datetime import datetime
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION = 1
LIFECYCLES = frozenset({"active", "closed"})
BOARD_FIELDS = frozenset({
    "schema_version",
    "workflow",
    "run_id",
    "lifecycle",
    "worktree",
    "execute_flags",
    "slots",
    "questions",
})
# `closed_at` is present exactly when the board is closed.
BOARD_OPTIONAL = frozenset({"closed_at"})
# A slot holds membership and what no ralplan state holds: the Planner handle, the toss and merge records, a drop.
# It has no phase, round, verdict or approval, because every one of those is read from the ralplan states each time the board is shown.
SLOT_FIELDS = frozenset({"slug", "plan", "input", "planner", "toss", "merged", "dropped"})
INPUT_FIELDS = frozenset({"reference", "summary"})
PLANNER_FIELDS = frozenset({"kind", "handle"})
PLANNER_KINDS = frozenset({"agent", "codex", "lead"})
TOSS_FIELDS = frozenset({"worktree", "branch", "base_commit", "handle", "review_sha256", "scopes", "owner_ruling", "tossed_at"})
MERGED_FIELDS = frozenset({"commit", "at"})
DROPPED_FIELDS = frozenset({"reason", "at"})
QUESTION_FIELDS = frozenset({"id", "slug", "text", "asked_at", "answer", "answered_at", "delivered_at"})
SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
RUN_ID_PATTERN = re.compile(r"\d{6}-\d{6}-[a-z0-9]+(?:-[a-z0-9]+)*")
QUESTION_ID_PATTERN = re.compile(r"Q[1-9][0-9]*")
HEX_64 = re.compile(r"[0-9a-f]{64}")
COMMIT_PATTERN = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
NONTERMINAL_FSD = frozenset({"active", "paused"})

_SKILLS_ROOT = Path(__file__).resolve().parents[2]
_LIBEXEC = Path(__file__).resolve().parents[3] / "libexec"
STATE_DIR_SCRIPT = _LIBEXEC / "ocs-state-dir"


def _import_path(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ralplan's own scan answers every question about a plan's runs, so the board imports it by path and stores nothing of what it returns.
_ralplan = _import_path(_SKILLS_ROOT / "ralplan" / "scripts" / "state.py", "_kein_paralplan_ralplan_state")
_lane_reports = _import_path(_LIBEXEC / "lib" / "lane_reports.py", "_kein_paralplan_lane_reports")
_flow = _import_path(_LIBEXEC / "lib" / "flow.py", "_kein_paralplan_flow")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        return datetime.fromisoformat(value).tzinfo is not None
    except ValueError:
        return False


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _exact_keys(label: str, value: Any, required: frozenset, optional: frozenset = frozenset()) -> List[str]:
    if not isinstance(value, dict):
        return [f"{label} must be an object"]
    errors: List[str] = []
    missing = sorted(required - set(value))
    unknown = sorted(set(value) - required - optional)
    if missing:
        errors.append(f"{label} is missing {', '.join(missing)}")
    if unknown:
        errors.append(f"{label} has unknown keys {', '.join(unknown)}")
    return errors


def _validate_planner(label: str, value: Any) -> List[str]:
    if value is None:
        return []
    errors = _exact_keys(label, value, PLANNER_FIELDS)
    if errors:
        return errors
    if value["kind"] not in PLANNER_KINDS:
        return [f"{label} kind must be one of {', '.join(sorted(PLANNER_KINDS))}"]
    if value["kind"] == "lead":
        return [] if value["handle"] is None else [f"{label} handle must be null for a lead Planner"]
    return [] if _text(value["handle"]) else [f"{label} handle must be a non-empty string"]


def _validate_toss(label: str, value: Any) -> List[str]:
    if value is None:
        return []
    errors = _exact_keys(label, value, TOSS_FIELDS)
    if errors:
        return errors
    for key in ("worktree", "branch", "handle"):
        if not _text(value[key]):
            errors.append(f"{label} {key} must be a non-empty string")
    if _text(value["worktree"]) and not os.path.isabs(value["worktree"]):
        errors.append(f"{label} worktree must be an absolute path")
    if not isinstance(value["base_commit"], str) or COMMIT_PATTERN.fullmatch(value["base_commit"]) is None:
        errors.append(f"{label} base_commit must be a full commit id")
    if not isinstance(value["review_sha256"], str) or HEX_64.fullmatch(value["review_sha256"]) is None:
        errors.append(f"{label} review_sha256 must be 64 lowercase hex characters")
    scopes = value["scopes"]
    if not isinstance(scopes, list) or not all(_text(item) for item in scopes):
        errors.append(f"{label} scopes must be a list of non-empty strings")
    if value["owner_ruling"] is not None and not _text(value["owner_ruling"]):
        errors.append(f"{label} owner_ruling must be null or the owner's words")
    if not _valid_timestamp(value["tossed_at"]):
        errors.append(f"{label} tossed_at must be a timezone-aware timestamp")
    return errors


def _validate_merged(label: str, value: Any) -> List[str]:
    if value is None:
        return []
    errors = _exact_keys(label, value, MERGED_FIELDS)
    if errors:
        return errors
    if not isinstance(value["commit"], str) or COMMIT_PATTERN.fullmatch(value["commit"]) is None:
        errors.append(f"{label} commit must be a full commit id")
    if not _valid_timestamp(value["at"]):
        errors.append(f"{label} at must be a timezone-aware timestamp")
    return errors


def _validate_dropped(label: str, value: Any) -> List[str]:
    if value is None:
        return []
    errors = _exact_keys(label, value, DROPPED_FIELDS)
    if errors:
        return errors
    if not _text(value["reason"]):
        errors.append(f"{label} reason must be non-empty")
    if not _valid_timestamp(value["at"]):
        errors.append(f"{label} at must be a timezone-aware timestamp")
    return errors


def _validate_slot(index: int, slot: Any) -> List[str]:
    label = f"slot {index}"
    if isinstance(slot, dict) and isinstance(slot.get("slug"), str):
        label = f"slot {slot['slug']}"
    errors = _exact_keys(label, slot, SLOT_FIELDS)
    if errors:
        return errors
    if not isinstance(slot["slug"], str) or SLUG_PATTERN.fullmatch(slot["slug"]) is None:
        errors.append(f"{label} slug must be lowercase kebab words")
    if not isinstance(slot["plan"], str) or not os.path.isabs(slot["plan"]):
        errors.append(f"{label} plan must be an absolute path")
    source = slot["input"]
    source_errors = _exact_keys(f"{label} input", source, INPUT_FIELDS)
    if source_errors:
        errors.extend(source_errors)
    else:
        reference, summary = source["reference"], source["summary"]
        if (reference is None) == (summary is None):
            errors.append(f"{label} input must hold exactly one of reference and summary")
        elif reference is not None and not (isinstance(reference, str) and os.path.isabs(reference)):
            errors.append(f"{label} input reference must be an absolute path")
        elif summary is not None and not _text(summary):
            errors.append(f"{label} input summary must be non-empty")
    errors.extend(_validate_planner(f"{label} planner", slot["planner"]))
    errors.extend(_validate_toss(f"{label} toss", slot["toss"]))
    errors.extend(_validate_merged(f"{label} merged", slot["merged"]))
    errors.extend(_validate_dropped(f"{label} dropped", slot["dropped"]))
    if slot["merged"] is not None and slot["toss"] is None:
        errors.append(f"{label} is merged without a toss")
    if slot["merged"] is not None and slot["dropped"] is not None:
        errors.append(f"{label} is both merged and dropped")
    return errors


def _validate_question(index: int, question: Any, slugs: frozenset) -> List[str]:
    label = f"question {index}"
    if isinstance(question, dict) and isinstance(question.get("id"), str):
        label = f"question {question['id']}"
    errors = _exact_keys(label, question, QUESTION_FIELDS)
    if errors:
        return errors
    if not isinstance(question["id"], str) or QUESTION_ID_PATTERN.fullmatch(question["id"]) is None:
        errors.append(f"{label} id must read Q<n>")
    if question["slug"] not in slugs:
        errors.append(f"{label} names the unknown slug {question['slug']!r}")
    if not _text(question["text"]):
        errors.append(f"{label} text must be non-empty")
    if not _valid_timestamp(question["asked_at"]):
        errors.append(f"{label} asked_at must be a timezone-aware timestamp")
    answer, answered_at, delivered_at = question["answer"], question["answered_at"], question["delivered_at"]
    if answer is not None and not _text(answer):
        errors.append(f"{label} answer must be null or non-empty")
    if (answer is None) != (answered_at is None):
        errors.append(f"{label} answer and answered_at are set together")
    if delivered_at is not None and answer is None:
        errors.append(f"{label} is delivered without an answer")
    for key in ("answered_at", "delivered_at"):
        if question[key] is not None and not _valid_timestamp(question[key]):
            errors.append(f"{label} {key} must be null or a timezone-aware timestamp")
    if not errors:
        stamps = [question["asked_at"]] + [value for value in (answered_at, delivered_at) if value is not None]
        times = [datetime.fromisoformat(stamp) for stamp in stamps]
        if times != sorted(times):
            errors.append(f"{label} is out of order: asked, then answered, then delivered")
    return errors


def validate_state(payload: Any) -> List[str]:
    if not isinstance(payload, dict):
        return ["Board must be a JSON object"]
    errors = _exact_keys("Board", payload, BOARD_FIELDS, BOARD_OPTIONAL)
    if errors:
        return errors
    if payload["schema_version"] != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if payload["workflow"] != "paralplan":
        errors.append("workflow must be paralplan")
    if not isinstance(payload["run_id"], str) or RUN_ID_PATTERN.fullmatch(payload["run_id"]) is None:
        errors.append("run_id must read <YYMMDD-HHMMSS>-<slug>")
    if payload["lifecycle"] not in LIFECYCLES:
        errors.append(f"lifecycle must be one of {', '.join(sorted(LIFECYCLES))}")
    closed = payload["lifecycle"] == "closed"
    if closed != ("closed_at" in payload):
        errors.append("closed_at is present exactly when the board is closed")
    elif closed and not _valid_timestamp(payload["closed_at"]):
        errors.append("closed_at must be a timezone-aware timestamp")
    if not isinstance(payload["worktree"], str) or not os.path.isabs(payload["worktree"]):
        errors.append("worktree must be an absolute path")
    if payload["execute_flags"] is not None and not _text(payload["execute_flags"]):
        errors.append("execute_flags must be null or non-empty")
    slots, questions = payload["slots"], payload["questions"]
    if not isinstance(slots, list):
        errors.append("slots must be a list")
        slots = []
    if not isinstance(questions, list):
        errors.append("questions must be a list")
        questions = []
    seen_slugs: List[str] = []
    seen_plans: Dict[str, str] = {}
    for index, slot in enumerate(slots):
        errors.extend(_validate_slot(index, slot))
        if not isinstance(slot, dict):
            continue
        slug = slot.get("slug")
        if isinstance(slug, str):
            if slug in seen_slugs:
                errors.append(f"slug {slug} appears on more than one slot")
            seen_slugs.append(slug)
        plan = slot.get("plan")
        if isinstance(plan, str):
            wanted = os.path.realpath(plan)
            if wanted in seen_plans:
                errors.append(f"slots {seen_plans[wanted]} and {slug} name the same plan")
            seen_plans.setdefault(wanted, str(slug))
    seen_ids: List[str] = []
    for index, question in enumerate(questions):
        errors.extend(_validate_question(index, question, frozenset(seen_slugs)))
        if isinstance(question, dict) and isinstance(question.get("id"), str):
            if question["id"] in seen_ids:
                errors.append(f"question id {question['id']} appears more than once")
            seen_ids.append(question["id"])
    if closed:
        for slot in slots:
            if isinstance(slot, dict) and slot.get("merged") is None and slot.get("dropped") is None:
                errors.append(f"the board is closed while slot {slot.get('slug')} is neither merged nor dropped")
    return errors


def validate_transition(previous: Optional[Dict[str, Any]], candidate: Dict[str, Any]) -> List[str]:
    if previous is None:
        errors = validate_state(candidate)
        if not errors and (candidate["lifecycle"] != "active" or candidate["slots"] or candidate["questions"]):
            errors.append("A board starts active and empty")
        return errors
    if previous.get("lifecycle") == "closed":
        return ["The board is closed and takes no write"]
    saved = validate_state(previous)
    if saved:
        return [f"The saved board is invalid: {saved[0]}"]
    errors = validate_state(candidate)
    if errors:
        return errors
    for key in ("schema_version", "workflow", "run_id", "worktree", "execute_flags"):
        if previous[key] != candidate[key]:
            errors.append(f"{key} does not change")
    old_slots, new_slots = previous["slots"], candidate["slots"]
    if [slot["slug"] for slot in new_slots[:len(old_slots)]] != [slot["slug"] for slot in old_slots]:
        errors.append("A slot is never removed or reordered")
    for old, new in zip(old_slots, new_slots):
        for key in ("plan", "input"):
            if old[key] != new[key]:
                errors.append(f"slot {old['slug']} {key} does not change")
        for key in ("toss", "merged", "dropped"):
            if old[key] is not None and old[key] != new[key]:
                errors.append(f"slot {old['slug']} {key} is written once")
    old_questions, new_questions = previous["questions"], candidate["questions"]
    if len(new_questions) < len(old_questions):
        errors.append("A question is never removed")
    for old, new in zip(old_questions, new_questions):
        for key in ("id", "slug", "text", "asked_at"):
            if old[key] != new[key]:
                errors.append(f"question {old['id']} {key} does not change")
        for key in ("answer", "answered_at", "delivered_at"):
            if old[key] is not None and old[key] != new[key]:
                errors.append(f"question {old['id']} {key} is written once")
    return errors


def _load(path: Path) -> Dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as error:
        raise ValueError(f"{path} cannot be read as a board: {error}")
    if not isinstance(payload, dict):
        raise ValueError(f"{path} is not a JSON object")
    return payload


def _load_board(path: Path) -> Dict[str, Any]:
    payload = _load(path)
    errors = validate_state(payload)
    if errors:
        raise ValueError(f"{path} is not a valid board: {'; '.join(errors[:3])}")
    return payload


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


def _mutate(board: Path, mutate) -> Any:
    state = _load_board(board)
    if state["lifecycle"] == "closed":
        raise ValueError(f"{board} is closed and takes no write")
    candidate = copy.deepcopy(state)
    result = mutate(candidate)
    _commit(board, candidate)
    return result


# ---------------------------------------------------------------------------
# Finding the board: one nonterminal board per checkout.


def _checkout() -> Path:
    root = _flow.canonical_root(Path.cwd())
    if root is None:
        raise ValueError("this directory is not inside a git checkout")
    return root


def _default_run_root() -> Path:
    result = subprocess.run(["sh", str(STATE_DIR_SCRIPT), "runs/paralplan"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
    answer = result.stdout.strip()
    if result.returncode != 0 or not answer:
        raise ValueError(f"could not resolve the run root from {STATE_DIR_SCRIPT}: {result.stderr.strip() or 'no answer'}")
    return Path(answer)


def _notice(message: str) -> None:
    print(message, file=sys.stderr)


def _live_boards(run_root: Path, checkout: Path) -> List[Path]:
    """The nonterminal boards under `run_root` that name `checkout`. A state that cannot be read is skipped with a notice on stderr."""
    found: List[Path] = []
    try:
        entries = sorted(Path(run_root).iterdir()) if Path(run_root).exists() else []
    except OSError as error:
        raise ValueError(f"{run_root} cannot be read ({error.strerror or error})")
    for entry in entries:
        state_path = entry / "state.json"
        if not state_path.is_file():
            continue
        try:
            payload = _load(state_path)
        except ValueError as error:
            _notice(f"{error}; skipped")
            continue
        if payload.get("workflow") == "paralplan" and payload.get("lifecycle") == "active" and _flow.same_worktree(payload.get("worktree"), checkout):
            found.append(state_path)
    return found


def _fsd_runs(run_root: Path, checkout: Path) -> List[str]:
    """The run ids of the nonterminal fsd runs of `checkout`, read from the `fsd` directory beside the run root; an fsd state that cannot be read is not one."""
    fsd_dir = Path(run_root).parent / "fsd"
    runs: List[str] = []
    if not fsd_dir.is_dir():
        return runs
    for state_path in sorted(fsd_dir.glob("*/state.json")):
        try:
            payload = _load(state_path)
        except ValueError:
            continue
        if payload.get("workflow") == "fsd" and payload.get("lifecycle") in NONTERMINAL_FSD and _flow.same_worktree(payload.get("worktree"), checkout):
            runs.append(str(payload.get("run_id") or state_path.parent.name))
    return runs


def _split_operands(operands: List[str], required: int, usage: str) -> Tuple[Optional[Path], List[str]]:
    if len(operands) == required:
        return None, list(operands)
    if len(operands) == required + 1:
        return Path(operands[0]), list(operands[1:])
    raise ValueError(f"usage: {usage}")


def _resolve_board(given: Optional[Path]) -> Path:
    if given is not None:
        path = Path(os.path.abspath(given))
        if path.is_dir():
            path = path / "state.json"
        if not path.is_file():
            raise ValueError(f"{path} is not a board state.json")
        return path
    boards = _live_boards(_default_run_root(), _checkout())
    if not boards:
        raise ValueError("no live paralplan board names this checkout; start one with `ocs state paralplan start --slug <slug>`")
    if len(boards) > 1:
        raise ValueError("several live paralplan boards name this checkout: " + ", ".join(str(path) for path in boards))
    return boards[0]


# ---------------------------------------------------------------------------
# The commands that write.


def start(run_root: Path, checkout: Path, slug: str, execute_flags: Optional[str]) -> Path:
    if SLUG_PATTERN.fullmatch(slug) is None:
        raise ValueError("slug must be lowercase kebab words")
    if execute_flags is not None and not execute_flags.strip():
        raise ValueError("--execute-flags is empty")
    live = _live_boards(run_root, checkout)
    if live:
        raise ValueError(f"{live[0]} is already this checkout's live paralplan board; use it, or close it first")
    fsd = _fsd_runs(run_root, checkout)
    if fsd:
        raise ValueError(f"fsd run {fsd[0]} is nonterminal in this checkout; fsd owns its worktree and asks nothing, so no board starts beside it")
    run_id = f"{datetime.now().astimezone():%y%m%d-%H%M%S}-{slug}"
    destination = Path(run_root) / run_id / "state.json"
    if destination.exists():
        raise ValueError(f"{destination} already exists")
    _commit(destination, {
        "schema_version": SCHEMA_VERSION,
        "workflow": "paralplan",
        "run_id": run_id,
        "lifecycle": "active",
        "worktree": str(checkout),
        "execute_flags": execute_flags,
        "slots": [],
        "questions": [],
    })
    return destination


def _slot(state: Dict[str, Any], slug: str) -> Dict[str, Any]:
    for slot in state["slots"]:
        if slot["slug"] == slug:
            return slot
    raise ValueError(f"no slot {slug} on the board; slots: {', '.join(slot['slug'] for slot in state['slots']) or 'none'}")


def _settled(slot: Dict[str, Any]) -> bool:
    return slot["merged"] is not None or slot["dropped"] is not None


def add(board: Path, slug: str, plan: Path, reference: Optional[Path], summary: Optional[str]) -> str:
    if reference is not None and not Path(reference).is_file():
        raise ValueError(f"{reference} is not a file")
    plan_path = os.path.abspath(plan)

    def mutate(candidate: Dict[str, Any]) -> str:
        candidate["slots"].append({
            "slug": slug,
            "plan": plan_path,
            "input": {"reference": os.path.abspath(reference) if reference is not None else None, "summary": summary},
            "planner": None,
            "toss": None,
            "merged": None,
            "dropped": None,
        })
        return plan_path

    return _mutate(board, mutate)


def set_planner(board: Path, slug: str, kind: str, handle: Optional[str]) -> str:
    def mutate(candidate: Dict[str, Any]) -> str:
        _slot(candidate, slug)["planner"] = {"kind": kind, "handle": handle}
        return f"{slug} planner={kind}"

    return _mutate(board, mutate)


def ask(board: Path, slug: str, text: str) -> str:
    def mutate(candidate: Dict[str, Any]) -> str:
        slot = _slot(candidate, slug)
        if _settled(slot):
            raise ValueError(f"slot {slug} is {'merged' if slot['merged'] is not None else 'dropped'} and takes no question")
        numbers = [int(question["id"][1:]) for question in candidate["questions"]]
        identifier = f"Q{max(numbers) + 1 if numbers else 1}"
        candidate["questions"].append({"id": identifier, "slug": slug, "text": text, "asked_at": _now(), "answer": None, "answered_at": None, "delivered_at": None})
        return identifier

    return _mutate(board, mutate)


def answer(board: Path, identifier: str, text: str) -> str:
    def mutate(candidate: Dict[str, Any]) -> str:
        for question in candidate["questions"]:
            if question["id"] == identifier:
                if question["answer"] is not None:
                    raise ValueError(f"{identifier} is already answered; an answer is recorded once")
                question["answer"] = text
                question["answered_at"] = _now()
                return identifier
        raise ValueError(f"no question {identifier} on the board")

    return _mutate(board, mutate)


def deliver(board: Path, slug: str) -> str:
    def mutate(candidate: Dict[str, Any]) -> str:
        _slot(candidate, slug)
        pending = [question for question in candidate["questions"] if question["slug"] == slug and question["answer"] is not None and question["delivered_at"] is None]
        if not pending:
            raise ValueError(f"slot {slug} has no answered question left to deliver")
        stamp = _now()
        for question in pending:
            question["delivered_at"] = stamp
        return " ".join(question["id"] for question in pending)

    return _mutate(board, mutate)


def drop(board: Path, slug: str, reason: str) -> str:
    def mutate(candidate: Dict[str, Any]) -> str:
        slot = _slot(candidate, slug)
        if slot["merged"] is not None:
            raise ValueError(f"slot {slug} is merged and cannot be dropped")
        if slot["dropped"] is not None:
            raise ValueError(f"slot {slug} is already dropped")
        slot["dropped"] = {"reason": reason, "at": _now()}
        return f"{slug} dropped"

    return _mutate(board, mutate)


def close(board: Path) -> str:
    def mutate(candidate: Dict[str, Any]) -> str:
        open_slots = [slot["slug"] for slot in candidate["slots"] if not _settled(slot)]
        if open_slots:
            raise ValueError(f"cannot close while a slot is neither merged nor dropped: {', '.join(open_slots)}")
        candidate["lifecycle"] = "closed"
        candidate["closed_at"] = _now()
        return str(board)

    return _mutate(board, mutate)


# ---------------------------------------------------------------------------
# The commands that read. Every ralplan fact is derived here from the ralplan states and stored nowhere.


def _numeric(identifier: str) -> int:
    return int(identifier[1:])


def _counting_questions(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The questions whose slot is still in play: a dropped or merged slot waits on nobody."""
    settled = {slot["slug"] for slot in state["slots"] if _settled(slot)}
    return [question for question in state["questions"] if question["slug"] not in settled]


def _open_questions(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [question for question in _counting_questions(state) if question["answer"] is None]


def _undelivered_questions(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [question for question in _counting_questions(state) if question["answer"] is not None and question["delivered_at"] is None]


def questions_report(state: Dict[str, Any]) -> List[str]:
    lines: List[str] = []
    for title, group in (("open", _open_questions(state)), ("answered, not delivered", _undelivered_questions(state))):
        if not group:
            continue
        lines.append(title)
        for slot in state["slots"]:
            mine = [question for question in group if question["slug"] == slot["slug"]]
            if not mine:
                continue
            lines.append(slot["slug"])
            for question in mine:
                tail = f" => {_one_line(question['answer'])}" if question["answer"] is not None else ""
                lines.append(f"  {question['id']} {_one_line(question['text'])}{tail}")
    return lines or ["no open or undelivered questions"]


def _latest_terminal(matches: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The latest receipt among `matches` by its own stamp, an aborted one winning a tie, as `approved` reads them."""
    terminal = []
    for item in matches:
        stamp = item.get("completed_at") if item.get("lifecycle") == "completed" else item.get("aborted_at")
        if item.get("lifecycle") in _ralplan.TERMINAL_LIFECYCLES and _valid_timestamp(stamp):
            terminal.append((datetime.fromisoformat(stamp), item.get("lifecycle") == "aborted", item))
    return max(terminal, key=lambda entry: entry[:2])[2] if terminal else None


def _ralplan_view(slot: Dict[str, Any], ralplan_root: Path, checkout: Path) -> Tuple[str, str, Optional[str], List[str]]:
    """The slot's ralplan stage, its detail, the state path (relative to the checkout) of the run that decided it, and notices."""
    plan = Path(slot["plan"])
    matches, refusal, notices = _ralplan.plan_runs(plan, ralplan_root)
    if refusal is not None:
        return "unreadable", _one_line(refusal), None, notices
    if not matches:
        return "drafting", "", None, notices

    def where(item: Dict[str, Any]) -> str:
        path = Path(ralplan_root) / str(item.get("run_id")) / "state.json"
        return os.path.relpath(path.resolve(), checkout) if path.is_file() else str(item.get("run_id"))

    live = [item for item in matches if item.get("lifecycle") in _ralplan.NONTERMINAL_LIFECYCLES]
    if live:
        item = live[-1]
        number, phase = item.get("round"), item.get("phase")
        if item.get("lifecycle") in ("blocked", "interrupted") or phase in ("blocked", "interrupted"):
            detail = f"r{number}" + (" interrupted" if "interrupted" in (item.get("lifecycle"), phase) else "")
            return "blocked", detail, where(item), notices
        if phase == "reviewing":
            run_dir = Path(ralplan_root) / str(item.get("run_id"))
            filed = len(_lane_reports.current_reports(_lane_reports.reports_dir(run_dir) / f"round-{number}"))
            return "reviewing", f"r{number} filed {filed}/{len(item.get('verdicts') or {})}", where(item), notices
        if phase == "revising":
            return "revising", f"r{number}", where(item), notices
        return "drafting", "" if phase == "drafting" else str(phase), where(item), notices
    latest = _latest_terminal(matches)
    if latest is None:
        return "drafting", "", None, notices
    if latest["lifecycle"] == "aborted":
        return "aborted", "", where(latest), notices
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            stale = _ralplan.approved(plan, ralplan_root)
    except (OSError, UnicodeError) as error:
        return "unreadable", _one_line(f"{plan} cannot be read ({error})"), where(latest), notices
    return ("stale-approval" if stale is not None else "approved"), "", where(latest), notices


def status_report(board: Path, state: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """The board's lines for the lead, and the notices to put on stderr."""
    checkout = Path(state["worktree"])
    ralplan_root = Path(os.path.abspath(board)).parents[2] / "ralplan"
    notices: List[str] = []
    lines: List[str] = []
    open_questions, undelivered = _open_questions(state), _undelivered_questions(state)
    to_toss: List[str] = []
    for slot in state["slots"]:
        stage, detail, run, found = _ralplan_view(slot, ralplan_root, checkout)
        unreadable_run = stage == "unreadable"
        notices.extend(note for note in found if note not in notices)
        slug = slot["slug"]
        mine_open = [question["id"] for question in open_questions if question["slug"] == slug]
        mine_answered = [question["id"] for question in undelivered if question["slug"] == slug]
        tossed = slot["toss"]
        route = f" tossed handle={tossed['handle']}" if tossed is not None else ""
        if slot["dropped"] is not None:
            stage, detail = "dropped", ""
        elif slot["merged"] is not None:
            stage, detail = "merged", ""
        elif mine_open:
            stage, detail = "question", " ".join(mine_open) + route
        elif mine_answered:
            stage, detail = "answered", " ".join(mine_answered) + route
        elif tossed is not None:
            stage, detail = "tossed", f"handle={tossed['handle']}"
        elif stage == "approved":
            to_toss.append(slug)
        # A slot whose stage the board decided still says when its ralplan states could not be read, since `run=none` would claim there is no run.
        shown = run if run is not None else ("unreadable" if unreadable_run and stage != "unreadable" else "none")
        lines.append(f"{slug} {stage}" + (f" {detail}" if detail else "") + f" run={shown}")
    if not state["slots"]:
        lines.append("no slots")
    known = {os.path.realpath(slot["plan"]) for slot in state["slots"]}
    for item in _unattached(ralplan_root, checkout, known):
        lines.append(item)
    waiting = []
    if open_questions:
        waiting.append(" ".join(question["id"] for question in sorted(open_questions, key=lambda question: _numeric(question["id"]))))
    if to_toss:
        waiting.append(f"toss: {' '.join(to_toss)}")
    if waiting:
        lines.append("owner: " + " | ".join(waiting))
    if undelivered:
        slots = {slot["slug"]: slot for slot in state["slots"]}
        parts = []
        for question in sorted(undelivered, key=lambda question: _numeric(question["id"])):
            where = question["slug"] + (", tossed" if slots[question["slug"]]["toss"] is not None else "")
            parts.append(f"{question['id']} ({where})")
        lines.append("lead: " + " ".join(parts))
    return lines, notices


def _unattached(ralplan_root: Path, checkout: Path, known_plans: set) -> List[str]:
    """One line per live ralplan run of this checkout whose plan no slot names."""
    lines: List[str] = []
    try:
        entries = sorted(Path(ralplan_root).iterdir()) if Path(ralplan_root).exists() else []
    except OSError:
        return lines
    for entry in entries:
        try:
            payload = json.loads((entry / "state.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            continue
        if not isinstance(payload, dict) or payload.get("workflow") != "ralplan" or payload.get("lifecycle") not in _ralplan.NONTERMINAL_LIFECYCLES:
            continue
        plan, directory = payload.get("plan"), payload.get("working_directory")
        named = plan.get("path") if isinstance(plan, dict) else None
        if not isinstance(named, str) or not isinstance(directory, str) or os.path.realpath(named) in known_plans:
            continue
        if _flow.canonical_root(Path(directory)) == checkout:
            lines.append(f"unattached: {payload.get('run_id')} {named}")
    return lines


# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ocs state paralplan")
    commands = parser.add_subparsers(dest="command", required=True)

    def operands(sub, usage: str) -> None:
        sub.add_argument("operands", nargs="+", metavar="operand", help=usage)

    start_parser = commands.add_parser("start", help="open this checkout's board; prints its path")
    start_parser.add_argument("--slug", required=True, help="board slug, lowercase kebab words")
    start_parser.add_argument("--execute-flags", default=None, dest="execute_flags", help="the flags every toss passes to execute, as one string; write --execute-flags=<text> when it starts with --")

    add_parser = commands.add_parser("add", help="put a plan on the board; prints its absolute path")
    operands(add_parser, "[board] <slug>")
    add_parser.add_argument("--plan", type=Path, required=True)
    source = add_parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, default=None, dest="reference", help="the requirements document the run reviews against")
    source.add_argument("--summary", default=None, help="a task summary, when no requirements document exists")

    planner_parser = commands.add_parser("planner", help="record the slot's Planner handle, replacing an earlier one")
    operands(planner_parser, "[board] <slug>")
    who = planner_parser.add_mutually_exclusive_group(required=True)
    who.add_argument("--agent", default=None, help="the Planner subagent's id or name")
    who.add_argument("--codex", default=None, help="the codex Planner's run directory")
    who.add_argument("--lead", action="store_true", help="the lead writes the plan itself")

    ask_parser = commands.add_parser("ask", help="record a question for the owner; prints its id")
    operands(ask_parser, "[board] <slug>")
    ask_parser.add_argument("--text", required=True)

    answer_parser = commands.add_parser("answer", help="record the owner's answer to a question verbatim")
    operands(answer_parser, "[board] <Q<n>>")
    answer_parser.add_argument("--text", required=True)

    deliver_parser = commands.add_parser("deliver", help="mark a slot's answered questions delivered")
    operands(deliver_parser, "[board] <slug>")

    questions_parser = commands.add_parser("questions", help="open questions, then answered ones not yet delivered, grouped by slug")
    questions_parser.add_argument("board", nargs="?", type=Path, default=None)

    status_parser = commands.add_parser("status", help="one line per slot, unattached runs, and what waits on the owner and on the lead")
    status_parser.add_argument("board", nargs="?", type=Path, default=None)

    drop_parser = commands.add_parser("drop", help="take a slot off the board, tossed or not, unless it merged")
    operands(drop_parser, "[board] <slug>")
    drop_parser.add_argument("--reason", required=True)

    close_parser = commands.add_parser("close", help="close the board once every slot is merged or dropped")
    close_parser.add_argument("board", nargs="?", type=Path, default=None)
    return parser


def _run(args: argparse.Namespace) -> int:
    command = args.command
    if command == "start":
        destination = start(_default_run_root(), _checkout(), args.slug, args.execute_flags)
        print(destination)
        return 0
    if command in ("questions", "status", "close"):
        board = _resolve_board(args.board)
        if command == "close":
            print(close(board))
            return 0
        state = _load_board(board)
        if command == "questions":
            print("\n".join(questions_report(state)))
            return 0
        lines, notices = status_report(board, state)
        for notice in notices:
            _notice(notice)
        print("\n".join(lines))
        return 0
    given, (target,) = _split_operands(args.operands, 1, f"ocs state paralplan {command} [board] <{'Q<n>' if command == 'answer' else 'slug'}> ...")
    if command == "answer":
        if QUESTION_ID_PATTERN.fullmatch(target) is None:
            raise ValueError(f"{target} is not a question id; ids read Q<n>")
    elif SLUG_PATTERN.fullmatch(target) is None:
        raise ValueError(f"{target} is not a slug; slugs are lowercase kebab words")
    board = _resolve_board(given)
    if command == "add":
        print(add(board, target, args.plan, args.reference, args.summary))
    elif command == "planner":
        if args.lead:
            kind, handle = "lead", None
        elif args.agent is not None:
            kind, handle = "agent", args.agent
        else:
            kind, handle = "codex", os.path.abspath(args.codex)
        print(set_planner(board, target, kind, handle))
    elif command == "ask":
        print(ask(board, target, args.text))
    elif command == "answer":
        print(answer(board, target, args.text))
    elif command == "deliver":
        print(deliver(board, target))
    else:
        print(drop(board, target, args.reason))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _run(args)
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
