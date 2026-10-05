"""The pointer a ralplan or execute run keeps to the fsd run it belongs to, and the helpers that write and check it.

A child's `start` calls `resolve_flow` before it writes its first state, and stores what comes back under the `flow` key; fsd reads children by that key and never has to guess which run belongs to it.
Every function here only reads: the fsd state is never written, and a child that finds no run to join writes the state it always wrote.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

FLOW_FIELDS = frozenset({"run", "stage", "input"})
# The fsd lifecycles a child may join: a terminal run takes no more stages.
_NONTERMINAL_FSD = frozenset({"active", "paused"})


def validate_flow(value: Any) -> List[str]:
    """The reasons `value` is not a flow pointer, empty when it is one: exactly the keys in `FLOW_FIELDS`, `run` and `stage` non-empty strings, `input` null or an absolute path string. `stage` is not restricted to known names."""
    if not isinstance(value, dict):
        return ["flow must be an object"]
    errors: List[str] = []
    missing = sorted(FLOW_FIELDS - set(value))
    extra = sorted(str(key) for key in set(value) - FLOW_FIELDS)
    if missing:
        errors.append(f"flow is missing {', '.join(missing)}")
    if extra:
        errors.append(f"flow has unknown keys {', '.join(extra)}")
    for key in ("run", "stage"):
        if key in value and not (isinstance(value[key], str) and value[key]):
            errors.append(f"flow.{key} must be a non-empty string")
    if value.get("input") is not None and not (isinstance(value.get("input"), str) and os.path.isabs(value["input"])):
        errors.append("flow.input must be null or an absolute path")
    return errors


def canonical_root(path: Any) -> Optional[Path]:
    """The root of the git worktree `path` is inside, symlinks resolved, or `None` when git cannot say. A linked worktree answers with its own root, not the main checkout's."""
    try:
        result = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(path), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except (OSError, ValueError):
        return None
    if result.returncode != 0:
        return None
    text = os.fsdecode(result.stdout).rstrip("\n")
    if not text:
        return None
    try:
        return Path(text).resolve()
    except (OSError, RuntimeError):
        return None


def run_started(run_id: Any) -> Optional[datetime]:
    """The start a run id's own `YYMMDD-HHMMSS` prefix encodes, naive local time, or `None` when it does not parse."""
    if not isinstance(run_id, str):
        return None
    match = re.match(r"^(\d{6}-\d{6})-", run_id)
    if match is None:
        return None
    try:
        return datetime.strptime(match.group(1), "%y%m%d-%H%M%S")
    except ValueError:
        return None


def same_worktree(candidate: Any, root: Path) -> bool:
    """Whether the path `candidate` names the same directory as `root` once both are resolved. `False` for a value that is not a string, for a path that is empty or not absolute (it would resolve against the working directory), and for a path that cannot be resolved."""
    if not isinstance(candidate, str) or not os.path.isabs(candidate):
        return False
    try:
        return Path(candidate).resolve() == Path(root).resolve()
    except (OSError, RuntimeError, ValueError):
        return False


def _read_object(path: Path) -> Dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as error:
        raise ValueError(f"cannot read {path}: {error}")
    if not isinstance(payload, dict):
        raise ValueError(f"{path} is not a JSON object")
    return payload


def _nonterminal(state: Dict[str, Any]) -> bool:
    lifecycle = state.get("lifecycle")
    return isinstance(lifecycle, str) and lifecycle in _NONTERMINAL_FSD


def _counts_for(state: Dict[str, Any], root: Path) -> bool:
    """Whether an fsd state is a run a child started in the worktree `root` may join. An id with no parseable stamp never counts, since fsd's scan could not bound by it."""
    return (
        state.get("workflow") == "fsd"
        and run_started(state.get("run_id")) is not None
        and _nonterminal(state)
        and same_worktree(state.get("worktree"), root)
    )


def resolve_flow(destination: Path, workflow: str, root: Optional[Path], explicit: Optional[str], suppress: bool, auto: bool, input_path: Optional[str]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """The pointer a child about to write `destination` should store, and the line to print on stderr, either of them `None`. Reads the fsd state and never writes it.
    `suppress` returns nothing. `explicit` is the `--flow` path: it must name a nonterminal fsd state or this raises `ValueError`, and it wins over the destination's place and the worktree; only a destination whose run directory has no stamp gets no pointer.
    Without it, `auto` false returns nothing, and otherwise the destination must be `<runs>/<workflow>/<id>/state.json` with a stamped `<id>`, `<runs>/fsd` must be a directory and `root` the worktree's root. One nonterminal fsd run for that worktree is joined unless the destination's stamp is earlier than that run's, which fsd's scan would not read, so that writes no pointer and says the run can only be pinned with `attach`; none is silent; several write no pointer and say so.
    `root` is what `canonical_root` returned for the child's worktree and `input_path` the child's own input, already absolute, or `None`."""
    if suppress:
        return None, None
    destination = Path(os.path.abspath(destination))
    run_name = destination.parent.name
    if explicit is not None:
        state = _read_object(Path(explicit))
        run_id = state.get("run_id")
        if state.get("workflow") != "fsd":
            raise ValueError(f"{explicit} is not an fsd state")
        if not _nonterminal(state):
            raise ValueError(f"{explicit} is not a nonterminal fsd run ({state.get('lifecycle')})")
        if not (isinstance(run_id, str) and run_id):
            raise ValueError(f"{explicit} has no run_id")
        if run_started(run_name) is None:
            return None, f"ocs: no flow pointer written: {run_name} carries no YYMMDD-HHMMSS stamp"
        return {"run": run_id, "stage": workflow, "input": input_path}, f"ocs: joined fsd run {run_id} as {workflow}"
    if not auto:
        return None, None
    if destination.parent.parent.name != workflow or run_started(run_name) is None or root is None:
        return None, None
    fsd_dir = destination.parent.parent.parent / "fsd"
    if not fsd_dir.is_dir():
        return None, None
    counting: List[str] = []
    for state_path in sorted(fsd_dir.glob("*/state.json")):
        try:
            state = _read_object(state_path)
        except ValueError:
            continue
        if _counts_for(state, root):
            counting.append(state["run_id"])
    if not counting:
        return None, None
    if len(counting) > 1:
        return None, f"ocs: {len(counting)} nonterminal fsd runs name this worktree, so no flow pointer was written; name one with --flow <fsd state.json>"
    # Both stamps are naive local times, compared inclusively as fsd's scan does: a child stamped the same second as the flow still joins.
    if run_started(run_name) < run_started(counting[0]):
        return None, f"ocs: no flow pointer written: {run_name} is stamped before fsd run {counting[0]}, so fsd would not read it and a pointer cannot be added to a run that exists; pin it with ocs state fsd attach <state> <stage> <path>, which leaves its seam unverifiable"
    return {"run": counting[0], "stage": workflow, "input": input_path}, f"ocs: joined fsd run {counting[0]} as {workflow}"
