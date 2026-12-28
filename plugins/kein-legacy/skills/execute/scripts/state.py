#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
from contextlib import contextmanager
from datetime import datetime, timedelta
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import tempfile
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple


def _load_flow():
    path = Path(__file__).resolve().parents[3] / "libexec" / "lib" / "flow.py"
    spec = importlib.util.spec_from_file_location("_kein_execute_flow", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_flow = _load_flow()


def _load_lane_reports():
    path = Path(__file__).resolve().parents[3] / "libexec" / "lib" / "lane_reports.py"
    spec = importlib.util.spec_from_file_location("_kein_execute_lane_reports", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_lane_reports = _load_lane_reports()


def _load_refusal():
    path = Path(__file__).resolve().parents[3] / "libexec" / "lib" / "refusal.py"
    spec = importlib.util.spec_from_file_location("_kein_execute_refusal", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_refusal = _load_refusal()
_collapsed = _refusal.collapsed
_refusal_text = _refusal.refusal_text

SCHEMA_VERSION = 1
TASK_STATUSES = frozenset({"pending", "implementing", "verifying", "reviewing", "correcting", "accepted", "parked", "withdrawn"})
WRITE_ACTIVE_STATUSES = frozenset({"implementing", "verifying", "reviewing", "correcting"})
NONTERMINAL_LIFECYCLES = frozenset({"active", "blocked", "interrupted"})
TERMINAL_LIFECYCLES = frozenset({"completed", "aborted"})
PHASES = frozenset({"initializing", "task", "simplifying", "regression_verifying", "final_audit", "blocked", "interrupted"})
PHASE_TRANSITIONS = {
    "initializing": frozenset({"initializing", "task", "blocked", "interrupted"}),
    "task": frozenset({"task", "simplifying", "final_audit", "blocked", "interrupted"}),
    "simplifying": frozenset({"simplifying", "regression_verifying", "final_audit", "blocked", "interrupted"}),
    "regression_verifying": frozenset({"regression_verifying", "final_audit", "blocked", "interrupted"}),
    "final_audit": frozenset({"final_audit", "task", "regression_verifying", "blocked", "interrupted"}),
    "blocked": frozenset({"blocked", "task", "interrupted"}),
    "interrupted": frozenset({"interrupted", "task", "blocked"}),
}
# A parked task holds no writes: `pending` and a restored `implementing`/`correcting` may park, `verifying` and `reviewing` may not (their tree is between gates, not at a checked-in rest point), and `parked` only ever returns to `pending`, where the ordinary dispatch cycle picks it up again.
TASK_TRANSITIONS = {
    "pending": frozenset({"pending", "implementing", "parked", "withdrawn"}),
    "implementing": frozenset({"implementing", "verifying", "parked"}),
    "verifying": frozenset({"verifying", "reviewing", "correcting"}),
    "reviewing": frozenset({"reviewing", "correcting", "accepted"}),
    "correcting": frozenset({"correcting", "verifying", "parked"}),
    "accepted": frozenset({"accepted", "correcting"}),
    "parked": frozenset({"parked", "pending", "withdrawn"}),
    # Terminal. A task that will never run leaves the ledger's plan order by ending here rather than by being removed, which the ledger never allows.
    "withdrawn": frozenset({"withdrawn"}),
}
HEX_64 = "0123456789abcdef"

# No `created_at` or `updated_at`.
# `reconcile` is the only authority on continuation and it reads no time, so a nonterminal timestamp had no consumer.
# `revision` already orders checkpoints, `run_id` carries the start to the second, and the file's mtime is the last write.
NONTERMINAL_FIELDS = frozenset({
    "schema_version", "revision", "workflow", "run_id", "lifecycle",
    "input", "worktree", "phase", "tasks", "current_task_id", "current_round",
    "latest_verification", "unresolved_findings", "final_audit", "next_action",
})
# Present only when the run uses them, so a run that does not is shaped exactly as before.
# `primed` and `max_rounds` are the invocation's flags, fixed at `start` and unchanged for the rest of the run -- there is no dedicated round-opening command here to raise `max_rounds` against, the way `ralplan open --max-rounds` can, and `amend` moves only the input, so a run that needs a higher bound is aborted and a new run started.
# `executor` is the run-level permission `start --executor lead` records, fixed for the run like `primed` and carried into the receipt; its one value is `lead`, and `dispatch --lead` refuses on a run without it.
# `review` is the run's review mode, `final` or `task`, written by `start` on every new run, held across every transition and carried into the completed and aborted receipts; a state without it reads as `task` (`_review_mode`), which is what every run before the key existed did.
# `flow` is the pointer to the fsd run this run joined, written once at `start` and carried unchanged into every receipt.
# `final_audit_history` is the record of final-audit passes the run did not end on: a list of `{at, round, worktree_fingerprint, outcome, verdicts, findings}`, appended by `audit` and only ever grown, and carried into the receipt. `blocked` is a pass whose lanes returned `BLOCK` or a blocking finding, which `final_audit` cannot hold; `voided` is the standing audit a later `audit --verification` reopened on a new tree. A run whose audit was never blocked or reopened has no such key.
# `audit_by` is the one value `parent`, written by `start` only for a worktree lane's plan (`final-audit: parent` above the plan's first `## ` heading, a live `report-to:` line, and a path under another run's `lanes/` directory), fixed for the run and carried into the completed receipt: the run's final audit is its parent's, so `audit --lanes` is refused, `close` skips the final-audit verdict rule, and the run never pushes or merges its branch. `abort` copies the input's reference into the aborted receipt as `input_reference`, so the parent can still tell which run a lane was.
NONTERMINAL_OPTIONAL = frozenset({"primed", "max_rounds", "executor", "review", "audit_by", "flow", "final_audit_history"})
AUDIT_BY_VALUES = ("parent",)
AUDIT_MARKER_KEY = "final-audit"
REVIEW_MODES = ("final", "task")
FINAL_AUDIT_HISTORY_FIELDS = frozenset({"at", "round", "worktree_fingerprint", "outcome", "verdicts", "findings"})
FINAL_AUDIT_HISTORY_OUTCOMES = frozenset({"blocked", "voided"})
# `audit_waiver` is written only by `close --waive-audit <reason>`: `{"reason": <non-empty text>, "waived": [<the final-audit rules that would have refused>]}`, and it is what lets a receipt carry an empty `final_audit`.
COMPLETED_OPTIONAL = frozenset({"primed", "max_rounds", "executor", "review", "audit_by", "withdrawn_tasks", "flow", "audit_waiver", "final_audit_history"})
COMPLETED_FIELDS = frozenset({
    "schema_version", "revision", "workflow", "run_id", "lifecycle", "completed_at", "input",
    "worktree", "accepted_tasks", "final_verification", "final_audit", "carried_findings",
})
ABORTED_FIELDS = frozenset({
    "schema_version", "revision", "workflow", "run_id", "lifecycle", "aborted_at", "worktree_root", "reason",
})
ABORTED_OPTIONAL = frozenset({"review", "flow", "input_reference", "lanes"})
INPUT_FIELDS = frozenset({"kind", "reference", "summary", "sha256", "declared_status"})
INPUT_OPTIONAL = frozenset({"amendments"})
AMENDMENT_FIELDS = frozenset({"at", "reason", "from", "to"})
WORKTREE_FIELDS = frozenset({"root", "git_common_dir", "baseline", "observed"})
FINGERPRINT_FIELDS = frozenset({"head", "index_sha256", "tracked_diff_sha256", "untracked_sha256", "fingerprint"})
TASK_FIELDS = frozenset({
    "id", "title", "scope", "completion_condition", "verification_path", "rationale",
    "status", "round", "latest_verification", "unresolved_findings", "acceptance",
})
# The fingerprint of the task's own scope on the observed tree, filled by `checkpoint` for every task not yet accepted and sealed on acceptance.
# A task's verification, verdicts and acceptance bind to this rather than to the whole tree, which is what lets two tasks with disjoint scopes be written at once: one's writes do not move the other's fingerprint. Optional so a state written before it existed still validates.
#
# `dispatch_scope_fingerprint` is a different shape, not this one: a map from a scope-relative path to the sha256 of that path's own content, read straight off the index and the worktree with no HEAD in it anywhere (`_scope_content_digest`). It is sealed once by `dispatch` on the `pending -> implementing` checkpoint that dispatches the task, before its executor is told to start, and never changed after that checkpoint while the task stays write-active.
# A task without it, or with one written in the pre-correction `worktree_fingerprint` shape (`_is_legacy_dispatch_seal`), cannot park from a write-active status.
# `parked` carries `question`, `from`, `decision_ref`, `at`: required exactly when `status` is `parked`, refused otherwise. Both optional so a state written before either existed still validates.
# `route` and `diverged_paths` are a further, optional pair on top of that: they exist only for a park that left `implementing` or `correcting` by the second route into a park -- one or more paths in the scope no longer hash to their `dispatch_scope_fingerprint` entry, but every path that does not is clean against HEAD, carrying no staged or unstaged modification and nothing visibly untracked, so `checkpoint` parks it anyway and the record says which route it took and which paths still differ from the seal. A park whose scope matched its seal outright never diverged from anything to report, and a park `from` `pending` never held a seal to diverge from in the first place, so neither field appears on those; both are optional together, never one without the other, and a state written before this pair existed still validates.
# The normalized `reviewer_role`s that blocked when the current correction round opened -- filled by `_autofill` from the candidate's own `unresolved_findings` at that transition, so it needs no lead bookkeeping, and carried unchanged through the round until acceptance.
# `--primed` reads it to bind a non-fresh verdict to the role that actually raised the round's `BLOCK`, rather than admitting any role at all; a task with none recorded -- one never blocked, or a state predating this field -- closes primed for no role and takes a fresh lane.
# `lead_citations` records that the lead implemented the task itself: the files it cited at `dispatch`, each a key of the task's `dispatch_scope_fingerprint` or a file git tracks in the worktree outside the scope, with an optional `:line` suffix. It follows the seal's lifecycle (set on `pending -> implementing`, dropped where the seal is dropped), so its absence means the task was delegated, unless `delegated_because` says so.
# `delegated_because` is the reason a task of a run started with `--executor lead` was delegated and not implemented by the lead, written by `dispatch --delegated-because` and following the seal the same way; it is never on a task that also holds `lead_citations`.
# `worktree_lane` is the record of a task the lead handed to a child session in a worktree of its own (`lanes.md`): `{plan, plan_sha256}` from `dispatch --lane-plan`, then `{worktree, branch, base_commit, handle, tossed_at}` from `lane --toss-output`, all or none, then `stopped` from `lane --stopped`. It follows the seal like `delegated_because`, which a task holding it always also holds, and every other checkpoint leaves it as it was.
TASK_OPTIONAL = frozenset({"scope_fingerprint", "dispatch_scope_fingerprint", "parked", "blocking_roles", "withdrawn", "diverged_paths", "lead_citations", "delegated_because", "worktree_lane"})
LANE_PLAN_FIELDS = frozenset({"plan", "plan_sha256"})
LANE_LAUNCH_FIELDS = frozenset({"worktree", "branch", "base_commit", "handle", "tossed_at"})
LANE_STOPPED_FIELDS = frozenset({"at", "reason", "child_lifecycle", "branch_tip"})
LANE_STOPPED_OPTIONAL = frozenset({"discard"})
# The child's lifecycle when its lane is stopped: a child still `active` or not yet `unstarted` has to be waited on, or aborted, first.
LANE_STOPPED_LIFECYCLES = frozenset({"blocked", "interrupted", "completed", "aborted", "missing"})
LANE_ABORTED_FIELDS = frozenset({"task_id", "worktree", "branch", "handle"})
LANE_ABORTED_OPTIONAL = frozenset({"stopped"})
PARKED_FIELDS = frozenset({"question", "from", "decision_ref", "at"})
# `withdrawn` carries `reason`, `from`, `at`: required exactly when `status` is `withdrawn`, refused otherwise. A task is withdrawn only from `pending` or `parked` -- states in which it holds no writes of its own, except a park that carries `route` -- so withdrawing one cannot strand partial work. That holds for a park whose scope still matches the seal taken at dispatch, and for a pending task; a park that left a path diverged from the seal (`parked.route`, which reads clean against HEAD because the task's own write was committed) holds the task's work in the tree, and such a task is not withdrawn. It occupies no scope and counts as done for completion, and the completed receipt names it with its reason, so a task that left the plan is a recorded decision.
# `diverged_paths` on a task is what `unpark` keeps of a park that took the second route: the paths whose own write was committed, so that they read clean against HEAD while still holding the task's unaccepted work. A park record is dropped when the task is unparked, and nothing else remembered that work was in the tree, which let `unpark` then `withdraw` get around the refusal. The field only grows -- `unpark` is the one writer, adding to what it already holds -- and a task that carries it is not withdrawn; it is finished, or the run is aborted.
WITHDRAWN_FIELDS = frozenset({"reason", "from", "at"})
WITHDRAWN_FROM_VALUES = frozenset({"pending", "parked"})
WITHDRAWN_TASK_FIELDS = frozenset({"id", "title", "reason", "from"})
PARKED_OPTIONAL = frozenset({"route", "diverged_paths"})
PARKED_FROM_VALUES = frozenset({"pending", "implementing", "correcting"})
# The one route this field ever names. A scope that matches its dispatch seal outright parks without this field at all, so `route` being present is itself the record that the seal comparison failed somewhere and the second question -- are the paths that failed it clean against HEAD right now -- was asked of those paths and answered yes.
PARKED_ROUTE_VALUES = frozenset({"clean_against_head"})
VERIFICATION_FIELDS = frozenset({"command", "exit_code", "observed_at", "round", "worktree_fingerprint"})
VERDICT_FIELDS = frozenset({
    "reviewer_role", "verdict", "task_id", "round", "worktree_fingerprint",
    "reviewed_at", "fresh", "independent",
})
# `severity` is the reviewer role's own calibration (`agents/code-reviewer.md`, `agents/critic.md`), self-audited against inflation and minimisation there, and `confidence` is the rung `references/review-contract.md` defines; this workflow once read neither: acceptance keyed on the verdict word alone, so a `minor` blocked exactly as a `critical` did. The phase-47 run's ten blind lanes returned some twenty findings that were real and not blocking, fourteen of them inside a `PASS`, and the state recorded none of them.
# `blocks` is the workflow's own question and is separate from severity on purpose: whether THIS task is done. It cites the clause of the task's completion condition the finding defeats, verbatim, or names a regression or a repository instruction with a prefix -- so a finding that cannot point at the condition is, by construction, not about whether this task is done, and goes to a new task or to the receipt instead of blocking this one.
VERDICT_VALUES = frozenset({"PASS", "REVISE", "BLOCK"})
FINDING_FIELDS = frozenset({
    "reviewer_role", "claim", "evidence", "impact", "required_correction", "severity", "confidence", "blocks",
})
# `confidence` is the furthest step the lane took its claim, a rung from 1 to 5 (`references/review-contract.md`). The three words it replaced still validate on a finding already stored, because a run started before the rung re-validates its accepted tasks and its receipt on every later checkpoint; `review`, where a lane's findings enter, takes only the rung.
CONFIDENCE_RUNGS = frozenset({1, 2, 3, 4, 5})
LEGACY_CONFIDENCE = frozenset({"high", "medium", "low"})
# A `critical` that stays carried instead of becoming a task owes the receipt the reason, so a promotion that did not happen is a written decision rather than a silence.
FINDING_OPTIONAL = frozenset({"carried_because"})
BLOCKS_PREFIXES = ("regression: ", "instruction: ")
# `instruction: <file>: <quote>` cites an instruction file the way a clause cites the condition: `<file>` is the repository's `AGENTS.md` or `CLAUDE.md` at any depth or a `.md` under a `.claude/rules/` directory, at any depth below it, repository-relative and resolved against the run's worktree, or `~/.claude/CLAUDE.md` or a `.md` under `~/.claude/rules/` with a leading `~/`, and `<quote>` is in that file with whitespace and case folded. Plan files, review briefs and the lead and worker prompts are left out on purpose, so a brief's ask blocks only once it is written into the task's `completion_condition`, and a plan row blocks through the `completion_condition` clause that names its plan section (`references/review-contract.md`). A file that is absent, the user-level ones included, is refused rather than waved through. The check runs where a lane's findings enter, a `review` or `reconfirm` lanes file, and not on validation, because a stored finding written before it may read `instruction: <anything>` and a run started before this re-validates its accepted tasks on every later checkpoint. A final-audit finding enters through a hand-written `checkpoint`, so nothing here checks its citation yet; it is the lead's to check.
INSTRUCTION_PREFIX = "instruction: "
INSTRUCTION_FILES = "a repository AGENTS.md or CLAUDE.md at any depth or a .md under a .claude/rules/ directory, written repository-relative, or ~/.claude/CLAUDE.md or a .md under ~/.claude/rules/, written with a leading ~/"
# `input_sha256` is the input hash current when the task accepted -- the plan revision its acceptance
# stands over. `amend` moves the run's input under a live ledger without touching this, so a task
# accepted before the move still reads its own, now-superseded, hash until a re-confirmation lane
# carries it forward; completion reads this against the run's current hash to find the ones that
# never did. Optional, like `fixed`, so an acceptance written before this field existed still
# validates -- `_acceptance_input_hash` says what an absent one reads as.
ACCEPTANCE_FIELDS = frozenset({"round", "worktree_fingerprint", "reviewers"})
ACCEPTANCE_OPTIONAL = frozenset({"fixed", "input_sha256", "skipped", "reconfirmed"})
COMPLETED_INPUT_FIELDS = frozenset({"reference", "sha256"})
COMPLETED_WORKTREE_FIELDS = frozenset({"root", "final_fingerprint"})
ACCEPTED_TASK_FIELDS = frozenset({"id", "title", "completion_condition", "carried_findings"})
ACCEPTED_TASK_OPTIONAL = frozenset({"fixed_findings", "lead_citations", "delegated_because", "skipped", "worktree_lane"})
# The refusal a completed receipt gets when the tree no longer matches the fingerprint the final audit saw; `close` matches on this text to add its hint.
FINGERPRINT_MISMATCH = "Completed fingerprint does not match the worktree"
# The two completion refusals that mean the final audit is not checkpointed; `close` matches on their text to say whether only a checkpoint is missing.
FINAL_AUDIT_PHASE_REFUSAL = "Completion requires a checkpointed final_audit phase"
FINAL_AUDIT_VERDICT_REFUSAL = "Completion requires checkpointed final audit PASS or coherent REVISE"
# The names `audit_waiver.waived` may hold, in this order, each standing for the refusal beside it.
AUDIT_WAIVER_RULES = (("final_audit_phase", FINAL_AUDIT_PHASE_REFUSAL), ("final_audit_verdict", FINAL_AUDIT_VERDICT_REFUSAL))
AUDIT_WAIVER_FIELDS = frozenset({"reason", "waived"})
# The waiver relaxes the final-audit rules and nothing about where the run stands: a blocked or interrupted run, or one that has not begun its tasks, is refused with or without it.
AUDIT_WAIVER_PHASES = frozenset({"task", "simplifying", "regression_verifying", "final_audit"})
# `observed_at` and `reviewed_at` are captured by whichever step ran before the checkpoint that
# records them, so they should never read later than that checkpoint's own clock. A few seconds
# of slack absorbs ordinary drift between the process that captured the evidence and the one now
# checkpointing it, and the truncation to whole seconds every stamp in this file already writes
# with, without opening a window wide enough to admit a fabricated future timestamp.
FUTURE_TOLERANCE = timedelta(seconds=5)


def _normalize_role(role: Any) -> str:
    """`kein-legacy:<role>` and `<role>` name the same reviewer -- the prefix is how a lane was dispatched, not a second identity. Every place this file compares one role to another for coherence reads it through here first, so `kein-legacy:critic` and `critic` agree with each other, and `critic@claude` and `critic@codex` -- two vendor lanes of the same role, `lanes.md`'s `<role>@<vendor>` recording -- still disagree, each blocking independently as the distinct lane it is."""
    if not isinstance(role, str):
        return ""
    return role[len("kein-legacy:"):] if role.startswith("kein-legacy:") else role


def _role_base(role: Any) -> str:
    """The role's base identity: `_normalize_role`, with a cross-vendor `@<vendor>[:suffix]` tail also stripped. Used only to check membership in `plugins/kein-legacy/agents.json`, which lists roles, not vendor lanes of them -- `critic@codex` and `critic` must resolve to the one entry there even though `_normalize_role` keeps them apart for coherence."""
    return _normalize_role(role).split("@", 1)[0]


_KNOWN_ROLES: Optional[frozenset] = None


def _known_roles() -> frozenset:
    """The rendered role manifest beside this script under the plugin root, resolved from this file's own location rather than the working directory: `plugins/kein-legacy/skills/execute/scripts/state.py` -> `plugins/kein-legacy/agents.json`. Cached for the process, since it does not change while one command runs. `lead` is not in it -- the lead is not a dispatched-agent role and never authors an accepting verdict -- so a `lead` (or `lead@<vendor>`) role newly written this checkpoint is refused. A role already on the predecessor is grandfathered: on a finding by its string, on a verdict only as the whole unchanged record, the way `_existing_stamps` grandfathers an old timestamp."""
    global _KNOWN_ROLES
    if _KNOWN_ROLES is None:
        manifest_path = Path(__file__).resolve().parents[3] / "agents.json"
        try:
            payload = json.loads(manifest_path.read_text())
        except (OSError, UnicodeError, json.JSONDecodeError):
            payload = {}
        _KNOWN_ROLES = frozenset(payload) if isinstance(payload, dict) else frozenset()
    return _KNOWN_ROLES


def _git_bytes(path: Path, args: List[str]) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=str(path), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise ValueError(message or f"git {' '.join(args)} failed")
    return result.stdout


def _hash_parts(parts: List[Tuple[bytes, bytes]]) -> str:
    digest = hashlib.sha256()
    for name, value in parts:
        digest.update(len(name).to_bytes(8, "big"))
        digest.update(name)
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    return digest.hexdigest()


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical_worktree(path: Path) -> Tuple[Path, Path]:
    root_text = _git_bytes(path, ["rev-parse", "--show-toplevel"]).decode().strip()
    root = Path(root_text).resolve()
    common_text = _git_bytes(root, ["rev-parse", "--git-common-dir"]).decode().strip()
    common = Path(common_text)
    if not common.is_absolute():
        common = root / common
    return root, common.resolve()


# The run ledger is the harness's own live scratch, and it changes on every checkpoint by definition:
# `ocs state-dir` resolves inside the worktree, so writing `state.json` alters the very untracked set
# the fingerprint just recorded. Left in, the first `reconcile` after a clean checkpoint reports drift
# with no work done at all, and a gate that is always RED buys what a gate that is always GREEN buys.
#
# This repository hides the bug from itself. Its own `.gitignore` carries exactly this path with the
# note "Transient run state. Deliverables under `.agents/kein/` are tracked." -- so the exclusion is a
# decision already made here by hand, and the only thing wrong was that it lived in one repository's
# ignore file instead of in the code, leaving the behaviour to depend on whether a target repository
# happened to repeat it. Measured 2026-08-20: identical checkpoints reconcile clean under the ignore
# and dirty without it.
#
# Only `runs/`. Plans and other deliverables under `.agents/kein/` stay in the fingerprint, because a
# plan changing under an executing round is drift that matters -- and is the case `input.sha256`
# answers for the current input but not for anything else in the tree.
LEDGER_PREFIX = ".agents/kein/runs/"


def worktree_fingerprint(path: Path, scope: Optional[List[str]] = None) -> Dict[str, str]:
    """The tree's fingerprint, or with `scope` the fingerprint of those paths alone.

    A scoped fingerprint reads the same four components over the scope's pathspec: HEAD, the staged and unstaged diffs limited to the scope, and the untracked files under it. `:(literal)` keeps the pathspec from globbing, so a scope entry means exactly the path it names and, for a directory, everything under it -- the same reading `_scopes_collide` gives it.
    """
    root, _ = canonical_worktree(path)
    head = _git_bytes(root, ["rev-parse", "HEAD"]).strip()
    pathspec = ["--"] + [f":(literal){entry}" for entry in scope] if scope else []
    index = _git_bytes(root, ["diff", "--cached", "--binary", "--no-ext-diff", *pathspec])
    tracked = _git_bytes(root, ["diff", "--binary", "--no-ext-diff", *pathspec])
    untracked_paths = [item for item in _git_bytes(root, ["ls-files", "--others", "--exclude-standard", "-z"]).split(b"\0") if item]
    untracked_parts: List[Tuple[bytes, bytes]] = []
    for relative_bytes in sorted(untracked_paths):
        relative = relative_bytes.decode("utf-8", "surrogateescape")
        if relative.startswith(LEDGER_PREFIX):
            continue
        if scope is not None and not any(_scopes_collide(entry, relative) for entry in scope):
            continue
        candidate = root / relative
        if candidate.is_symlink():
            value = b"symlink\0" + os.fsencode(os.readlink(candidate))
        elif candidate.is_file():
            value = b"file\0" + candidate.read_bytes()
        else:
            value = b"other\0"
        untracked_parts.append((relative_bytes, value))
    untracked_hash = _hash_parts(untracked_parts)
    components = {
        "head": head.decode("ascii"),
        "index_sha256": _sha256_bytes(index),
        "tracked_diff_sha256": _sha256_bytes(tracked),
        "untracked_sha256": untracked_hash,
    }
    components["fingerprint"] = _hash_parts([
        (key.encode(), value.encode()) for key, value in sorted(components.items())
    ])
    return components


def _scope_pathspec(scope: List[str]) -> List[str]:
    """The `git` pathspec argument list for a scope, matched the same way `worktree_fingerprint` matches its own scoped calls.

    A scope entry with no path parts -- `.`, `./`, `""` -- names the whole tree and needs no restriction to say so: an unscoped call already reads as "no restriction" elsewhere in this file, and `_scopes_collide` reads the same entries as meeting every other scope, so this keeps that same reading rather than routing it through a pathspec that would say the same thing more roundabout. Every other scope is restricted to its own `:(literal)` entries as before.
    """
    if any(not _scope_parts(entry) for entry in scope):
        return []
    return ["--"] + [f":(literal){entry}" for entry in scope]


_CHUNK_SIZE = 1 << 20


def _hash_scope_path(candidate: Path) -> Optional[str]:
    """A symlink's target, or a regular file's bytes read in chunks rather than loaded whole, so a large file under a scope does not have to fit in memory at once; `None` for a path that is neither -- deleted, or never a regular file to begin with."""
    if candidate.is_symlink():
        return _sha256_bytes(b"symlink\0" + os.fsencode(os.readlink(candidate)))
    if not candidate.is_file():
        return None
    digest = hashlib.sha256()
    digest.update(b"file\0")
    with candidate.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _scope_content_digest(path: Path, scope: List[str]) -> Dict[str, str]:
    """The scope's actual content right now, one hash per path, read from the index and the worktree with no reference to HEAD at all.

    This is not `worktree_fingerprint`: that reads `git diff` output, which is a delta against HEAD, so it moves whenever HEAD moves even where the bytes a task actually wrote have not changed -- a commit elsewhere sweeps a task's own draft into HEAD and the diff goes quiet over it, and a commit of an earlier, overlapping task's already-accepted work moves the index's blob id for paths this task never touched. Content this function reads is the current tracked-or-visibly-untracked path list under the scope's own `git` pathspec (`git ls-files` and `git ls-files --others --exclude-standard`, restricted the way `_scope_pathspec` builds it, ignored paths and the run ledger excluded exactly as `worktree_fingerprint` excludes them) and, per path, the literal bytes on disk right now -- a symlink's target, a regular file's content, nothing else. No blob id from the index is read: a path's index entry can change across an `add`+`commit` even while its worktree bytes do not move, and that would make a genuinely restored path fail this comparison for a reason that has nothing to do with restoration. A path absent from the returned map does not currently exist under the scope, whether it never did or was deleted; that absence is itself part of what two digests are compared for.
    """
    root, _ = canonical_worktree(path)
    pathspec = _scope_pathspec(scope)
    tracked_paths = [item for item in _git_bytes(root, ["ls-files", "-z", *pathspec]).split(b"\0") if item]
    untracked_paths = [item for item in _git_bytes(root, ["ls-files", "--others", "--exclude-standard", "-z", *pathspec]).split(b"\0") if item]
    digest: Dict[str, str] = {}
    for relative_bytes in sorted(set(tracked_paths) | set(untracked_paths)):
        relative = relative_bytes.decode("utf-8", "surrogateescape")
        if relative.startswith(LEDGER_PREFIX):
            continue
        value_hash = _hash_scope_path(root / relative)
        if value_hash is None:
            continue
        digest[relative] = value_hash
    return digest


def _scope_digest_diff(current: Dict[str, str], dispatched: Dict[str, str]) -> List[str]:
    """The scope paths whose content differs between two digests, sorted; empty when they agree everywhere `_scope_content_digest` could report a difference (a changed path, an added one, or a removed one). Both arguments are always dicts at the one call site (`_scope_content_digest`'s own return shape, and a `dispatch_scope_fingerprint` already checked `isinstance(..., dict)` before this is called), so there is no other shape to fall back on here."""
    return sorted(path for path in set(current) | set(dispatched) if current.get(path) != dispatched.get(path))


def _scope_head_status(root: Path, scope: List[str]) -> Tuple[List[str], List[str]]:
    """The scope's paths that are not clean against HEAD right now, split into what carries a staged or unstaged modification (`modified`) and what is visibly untracked under it (`untracked`) -- a plain `git diff` stays silent over the second kind, which is exactly what makes a bare "not clean against HEAD" refusal unhelpful without naming it. Both lists exclude the run ledger under `.agents/kein/runs/`, the same as `_scope_content_digest` excludes it -- belt and braces since the caller's intersection already rules a ledger path out, because `_scope_content_digest` excludes it from the seal comparison too and so it can never be among the paths this is narrowed to; the exclusion stays here so the answer means the same thing at any later call site, not because this one needs it, and both are read with `-z` and split on the null byte, the way `_scope_content_digest` and `worktree_fingerprint` read every other git path list here -- `ls-files` beside these `diff` calls already did -- so a path holding a newline is not misread as two.

    This is what `checkpoint` reads to decide the second route a write-active task's park may take once one or more of its scope's paths no longer hash to their entry in `dispatch_scope_fingerprint`, and to say what is blocking when neither route holds. The seal exists to answer one question -- does this task still hold writes nobody has accepted -- by comparing the scope's content now against its content at dispatch, and a rebase moves that content for reasons that have nothing to do with unfinished writes: a `correcting` task split off after a rebase landed could never satisfy the seal at all, and its run stayed active with no route out. A path answers the very same question directly, without needing the seal, once it is clean against HEAD: there is nothing left there that HEAD does not already hold, so there is no unaccepted write sitting there either, seal or no seal. That is why this is a second sound route to the same answer rather than an exemption from it -- and why `park` still records the paths that diverged from the seal even when it takes this route, since "clean against HEAD" and "matches what was dispatched" are two different facts about the same path. The caller reads this over the whole scope and then keeps only the paths this also names as differing from the seal: a path this call reports dirty but the seal comparison still matches is answering a question the park was never asking about that path, which is exactly what let a scope's own untracked-but-unchanged file, or its own run ledger under a whole-tree scope, block a park that had nothing to do with either.

    A visibly untracked file under the scope counts as unclean here, for the same reason `_scope_content_digest` folds it into the content it hashes rather than skipping it: a file nobody has committed is exactly the unaccepted write this question is asking about, whether `git` is tracking it yet or not.

    This is a read of `git diff` and `git ls-files`, not of the index entries themselves, so it shares `git diff`'s own blind spot: a path an operator has marked with `git update-index --assume-unchanged` or `--skip-worktree` reads clean here even while its worktree bytes have moved, because both flags exist to make `git diff` stop looking at that path. Nothing in this harness sets either flag, so the gap is not one a normal dispatch, write, or park can open on its own, and `worktree_fingerprint` is blind the same way for the same reason. Closing it would mean reading `git ls-files -v` for the flagged state directly; this function does not, so the gap stands as a documented limit rather than a silent one.
    """
    pathspec = _scope_pathspec(scope)

    def _paths(args: List[str]) -> List[str]:
        result = []
        for relative_bytes in _git_bytes(root, args).split(b"\0"):
            if not relative_bytes:
                continue
            relative = relative_bytes.decode("utf-8", "surrogateescape")
            if not relative.startswith(LEDGER_PREFIX):
                result.append(relative)
        return result

    modified = sorted(set(
        _paths(["diff", "--cached", "--name-only", "--no-ext-diff", "-z", *pathspec])
        + _paths(["diff", "--name-only", "--no-ext-diff", "-z", *pathspec])
    ))
    untracked = sorted(_paths(["ls-files", "--others", "--exclude-standard", "-z", *pathspec]))
    return modified, untracked


def _scope_parts(entry: str) -> Tuple[str, ...]:
    return tuple(part for part in entry.strip().replace("\\", "/").split("/") if part not in ("", "."))


def _scope_entry_problem(entry: str) -> Optional[str]:
    """Why a scope entry is not a literal path or directory, or `None` when it is one.

    `worktree_fingerprint` reads every entry through a `:(literal)` pathspec, so an entry that is a glob or a sentence about a path matches nothing: the scope fingerprint stays at the hash of empty input and a later `review` cannot see any change. `.` and `./` are literal and mean the whole tree.
    """
    if any(character in entry for character in "*?"):
        return "has glob characters"
    if " (" in entry or ";" in entry or ", " in entry or any(character in entry for character in "\t\r\n"):
        return "reads as prose rather than a path"
    return None


def _refuse_unreadable_scope(tasks: List[Any]) -> None:
    """Refuse a task whose scope names something the scope fingerprint cannot read."""
    for task in tasks:
        scope = task.get("scope") if isinstance(task, dict) else None
        if not isinstance(scope, list):
            continue
        for entry in scope:
            problem = _scope_entry_problem(entry) if isinstance(entry, str) else None
            if problem:
                raise ValueError(f"{task.get('id', '?')} scope entry {entry!r} {problem}; a scope entry is a literal path or a directory and everything under it, such as `src/app.py` or `src/components/`, and `.` for the whole tree")


def _scopes_collide(left: str, right: str) -> bool:
    """Two scope entries name the same place when one is the other or contains it.

    Scope is a list of paths a task may write, and a task that names a directory names everything under it, so `src/b/` and `src/b/x.py` collide while `src/b/` and `src/bx.py` do not. An entry with no path parts -- `.`, `./`, an empty string -- names the whole tree rather than nothing, the same reading `_scope_pathspec` gives it for a content digest, so it collides with every other entry, including another one shaped the same way: a root-scoped task must not dispatch alongside a write-active sibling, must wait behind an earlier pending or parked one, and must hold a later one back exactly as any other scope does. Nothing here reads the filesystem: this measures what the ledger says, which is what the lead wrote and can be held to.
    """
    a, b = _scope_parts(left), _scope_parts(right)
    if not a or not b:
        return True
    shorter, longer = (a, b) if len(a) <= len(b) else (b, a)
    return longer[:len(shorter)] == shorter


def _scope_collisions(tasks: List[Dict[str, Any]], candidates: List[str]) -> List[Dict[str, Any]]:
    """Where the named tasks would write over each other, over a task already being written, or over an earlier task not yet done.

    Scope is what the ledger says a task may write, a directory naming everything under it. Two tasks may be written at once only when their scopes do not meet; a task may not start ahead of an earlier task whose scope meets its own, because the ledger's order is the plan's dependency order and an overlap is where that order is load-bearing. Accepted tasks are already in the tree and do not count. A parked task collides exactly as a pending one does: it occupies its scope only against tasks listed after it, so an earlier independent task is never starved by a question that parked something later. Nothing here reads the filesystem.
    """
    by_id = {task["id"]: task for task in tasks if isinstance(task, dict) and "id" in task}
    order = [task["id"] for task in tasks if isinstance(task, dict) and "id" in task]
    def shared(left_id: str, right_id: str) -> List[str]:
        return sorted({" ~ ".join(sorted((l, r))) if l != r else l
                       for l in by_id[left_id].get("scope", []) for r in by_id[right_id].get("scope", [])
                       if isinstance(l, str) and isinstance(r, str) and _scopes_collide(l, r)})
    collisions: List[Dict[str, Any]] = []
    seen = set()
    for index, left_id in enumerate(candidates):
        others = list(candidates[index + 1:])
        others += [task_id for task_id in order if task_id not in candidates and by_id[task_id].get("status") in WRITE_ACTIVE_STATUSES]
        others += [task_id for task_id in order[:order.index(left_id)] if task_id not in candidates and by_id[task_id].get("status") in {"pending", "parked"}]
        for right_id in others:
            pair = tuple(sorted((left_id, right_id)))
            if pair in seen:
                continue
            seen.add(pair)
            paths = shared(left_id, right_id)
            if paths:
                collisions.append({"tasks": [left_id, right_id], "paths": paths})
    return collisions


def _valid_hash(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(character in HEX_64 for character in value)


def _valid_oid(value: Any) -> bool:
    return isinstance(value, str) and len(value) in {40, 64} and all(character in HEX_64 for character in value)


def _valid_time(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        return datetime.fromisoformat(value).tzinfo is not None
    except ValueError:
        return False


def _validate_fingerprint(value: Any, label: str) -> List[str]:
    if not isinstance(value, dict) or set(value) != FINGERPRINT_FIELDS:
        return [f"{label} must use the exact fingerprint field set"]
    errors = [f"{label} requires a valid head"] if not _valid_oid(value.get("head")) else []
    errors.extend(
        f"{label} requires a valid {key}"
        for key in FINGERPRINT_FIELDS - {"head"}
        if not _valid_hash(value.get(key))
    )
    if not errors:
        expected = _hash_parts([
            (key.encode(), value[key].encode())
            for key in sorted(FINGERPRINT_FIELDS - {"fingerprint"})
        ])
        if value["fingerprint"] != expected:
            errors.append(f"{label} combined fingerprint is inconsistent")
    return errors


def _validate_verification(value: Any, expected_round: Optional[int] = None, expected_fingerprint: Optional[str] = None,
                            now: Optional[datetime] = None, existing_stamps: frozenset = frozenset()) -> List[str]:
    if not isinstance(value, dict) or set(value) != VERIFICATION_FIELDS:
        return ["Verification must use the exact field set"]
    errors: List[str] = []
    if not isinstance(value.get("command"), str) or not value["command"]:
        errors.append("Verification requires a command")
    if type(value.get("exit_code")) is not int:
        errors.append("Verification requires an integer exit_code")
    if not _valid_time(value.get("observed_at")):
        errors.append("Verification requires a timezone-aware observed_at")
    elif now is not None and _canonical(value) not in existing_stamps and datetime.fromisoformat(value["observed_at"]) > now + FUTURE_TOLERANCE:
        errors.append("Verification observed_at is later than this checkpoint's own clock read")
    if type(value.get("round")) is not int or value["round"] < 0:
        errors.append("Verification round must be non-negative")
    if not _valid_hash(value.get("worktree_fingerprint")):
        errors.append("Verification requires a worktree fingerprint")
    if expected_round is not None and value.get("round") != expected_round:
        errors.append("Verification does not match the current round")
    if expected_fingerprint is not None and value.get("worktree_fingerprint") != expected_fingerprint:
        errors.append("Verification does not match the current worktree fingerprint")
    return errors


def _validate_verdict(value: Any, task_id: str, round_number: int, fingerprint: str,
                       now: Optional[datetime] = None, existing_stamps: frozenset = frozenset(),
                       existing_roles: frozenset = frozenset()) -> List[str]:
    if not isinstance(value, dict) or set(value) != VERDICT_FIELDS:
        return ["Review verdict must use the exact field set"]
    errors: List[str] = []
    if not isinstance(value.get("reviewer_role"), str) or not value["reviewer_role"]:
        errors.append("Review verdict requires a reviewer_role")
    # A verdict is grandfathered by record, not by its role string: a finding's off-manifest role already on the predecessor must not license a new accepting verdict under the same name.
    elif _canonical(value) not in existing_stamps and _role_base(value["reviewer_role"]) not in _known_roles():
        errors.append(f"Review verdict reviewer_role {value['reviewer_role']!r} is not in plugins/kein-legacy/agents.json")
    if value.get("verdict") not in VERDICT_VALUES:
        errors.append(f"Review verdict must be one of {', '.join(sorted(VERDICT_VALUES))}")
    if value.get("task_id") != task_id:
        errors.append("Review verdict task_id does not match")
    if value.get("round") != round_number:
        errors.append("Review verdict round does not match")
    if value.get("worktree_fingerprint") != fingerprint:
        errors.append("Review verdict fingerprint does not match")
    if not _valid_time(value.get("reviewed_at")):
        errors.append("Review verdict requires a timezone-aware reviewed_at")
    elif now is not None and _canonical(value) not in existing_stamps and datetime.fromisoformat(value["reviewed_at"]) > now + FUTURE_TOLERANCE:
        errors.append("Review verdict reviewed_at is later than this checkpoint's own clock read")
    if type(value.get("fresh")) is not bool or type(value.get("independent")) is not bool:
        errors.append("Review verdict freshness and independence must be booleans")
    return errors


def _normalized(text: Any) -> str:
    return " ".join(str(text).split()).lower()


def _canonical(finding: Any) -> str:
    return json.dumps(finding, sort_keys=True, ensure_ascii=False)


def _legacy_findings(payload: Any) -> frozenset:
    """The findings a state recorded before `blocks` existed.

    The field landed while a run was live, and that run's predecessor is validated on every checkpoint; refusing it would wedge the run over a shape it had no way to write. So a finding in the older shape stands where it stood, unchanged, until something is accepted over it -- acceptance, the final audit and the receipt still require the field, because that is where it decides -- and anything written new must carry it.
    """
    legacy = set()
    lists: List[Any] = []
    if isinstance(payload, dict):
        tasks = payload.get("tasks")
        for task in tasks if isinstance(tasks, list) else []:
            if isinstance(task, dict):
                lists.append(task.get("unresolved_findings"))
        lists.append(payload.get("unresolved_findings"))
    for findings in lists:
        for finding in findings if isinstance(findings, list) else []:
            if isinstance(finding, dict) and set(finding) == FINDING_FIELDS - {"blocks"}:
                legacy.add(_canonical(finding))
    return frozenset(legacy)


def _existing_stamps(payload: Any) -> frozenset:
    """Canonical JSON of every verification and verdict record already on record in a state, matched by
    shape (`VERIFICATION_FIELDS` or `VERDICT_FIELDS`) rather than by which container happens to hold it,
    since either can turn up inside a task's own `latest_verification`, the run-level one, an acceptance's
    `reviewers`, or `final_audit`.

    A checkpoint's future-time check exists to catch a record newly authored this checkpoint that reads
    later than this checkpoint's own clock -- not to re-litigate one the predecessor already carried,
    which was checked, if at all, against an earlier clock than this one and stands regardless of what
    it now reads against. The whole record is what is matched here, not only its stamp: exempting by
    stamp value alone would let a genuinely new record reuse an old stamp string borrowed from some
    unrelated record still sitting on the predecessor.
    """
    records: set = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if set(node) == VERIFICATION_FIELDS or set(node) == VERDICT_FIELDS:
                records.add(_canonical(node))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    return frozenset(records)


def _existing_roles(payload: Any) -> frozenset:
    """Every `reviewer_role` value already on record in a state, used to grandfather findings only.

    The `plugins/kein-legacy/agents.json` membership check exists to catch a role newly written this checkpoint that names nothing real -- not to re-litigate one the predecessor already carried. A finding approves nothing, so a new one may reuse a role string already on record; a verdict does approve, so `_validate_verdict` grandfathers a verdict only as the whole unchanged record (`_existing_stamps`), never by its role string.
    """
    roles: set = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "reviewer_role" and isinstance(value, str):
                    roles.add(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    return frozenset(roles)


def _validate_findings(value: Any, completion_condition: Optional[str] = None, inherited: frozenset = frozenset(),
                        existing_roles: frozenset = frozenset()) -> List[str]:
    if not isinstance(value, list):
        return ["Findings must be a list"]
    errors: List[str] = []
    for index, finding in enumerate(value):
        if not isinstance(finding, dict):
            errors.append(f"Finding {index} must be an object")
            continue
        if _canonical(finding) in inherited:
            continue
        if set(finding) - FINDING_OPTIONAL != FINDING_FIELDS:
            errors.append(_field_set_error(f"Finding {index} must use the exact field set", finding, FINDING_FIELDS, FINDING_OPTIONAL))
            continue
        for key in FINDING_FIELDS - {"blocks", "confidence"}:
            if not isinstance(finding.get(key), str) or not finding[key].strip():
                errors.append(f"Finding {index} requires non-empty {key}")
        role = finding.get("reviewer_role")
        if isinstance(role, str) and role.strip() and role not in existing_roles and _role_base(role) not in _known_roles():
            errors.append(f"Finding {index} reviewer_role {role!r} is not in plugins/kein-legacy/agents.json")
        if finding.get("severity") not in {"critical", "important", "minor"}:
            errors.append(f"Finding {index} severity is invalid")
        if not _is_rung(finding.get("confidence")) and not (isinstance(finding.get("confidence"), str) and finding["confidence"] in LEGACY_CONFIDENCE):
            errors.append(f"Finding {index} confidence is invalid: a rung from 1 to 5")
        errors.extend(_validate_blocks(finding.get("blocks"), completion_condition, index))
        reason = finding.get("carried_because")
        if reason is not None and (not isinstance(reason, str) or not reason.strip()):
            errors.append(f"Finding {index} carried_because must be non-empty text when present")
        if reason is not None and finding.get("blocks") is not None:
            errors.append(f"Finding {index} cannot be carried and blocking at once")
    return errors


def _is_rung(value: Any) -> bool:
    return type(value) is int and value in CONFIDENCE_RUNGS


def _validate_blocks(value: Any, completion_condition: Optional[str], index: int) -> List[str]:
    """`blocks` is a citation, not a word: the clause has to be in the condition the lane was handed.

    Whitespace and case are the author's; the check folds both. A finding about a regression or a repository instruction has no clause to cite and says which with a prefix instead.
    """
    if value is None:
        return []
    if not isinstance(value, str) or not value.strip():
        return [f"Finding {index} blocks must be null or non-empty text"]
    if value.startswith(BLOCKS_PREFIXES):
        if not value.split(":", 1)[1].strip():
            return [f"Finding {index} blocks names a prefix and nothing after it"]
        return []
    if completion_condition is not None and _normalized(value) not in _normalized(completion_condition):
        return [f"Finding {index} blocks cites a clause that is not in this task's completion condition"]
    return []


def _rules_file_at(parts: Tuple[str, ...], start: int) -> bool:
    """Whether `parts[start:]` is a `.md` file under a `.claude/rules/` directory, at any depth below it: Claude Code discovers rules recursively (code.claude.com/docs/en/memory, "Organize rules with .claude/rules/")."""
    return parts[start:start + 2] == (".claude", "rules") and len(parts) > start + 2 and parts[-1].endswith(".md") and parts[-1] != ".md"


def _instruction_file(name: str, root: Path) -> Optional[Path]:
    """The path an `instruction:` citation's `<file>` names, or None when the name is not one of `INSTRUCTION_FILES`. No `..`, no absolute path, no `~user/`, and under `~/` nothing but `.claude/CLAUDE.md` and the rules."""
    if "\\" in name:
        return None
    if name.startswith("~/"):
        parts = PurePosixPath(name[2:]).parts
        if ".." in parts or PurePosixPath(name[2:]).is_absolute():
            return None
        if parts == (".claude", "CLAUDE.md") or _rules_file_at(parts, 0):
            return Path.home().joinpath(*parts)
        return None
    path = PurePosixPath(name)
    parts = path.parts
    if not parts or path.is_absolute() or name.startswith("~") or ".." in parts:
        return None
    if parts[-1] in {"AGENTS.md", "CLAUDE.md"} or any(_rules_file_at(parts, start) for start in range(len(parts))):
        return root.joinpath(*parts)
    return None


def _instruction_citation_error(value: Any, root: Path) -> Optional[str]:
    """Why an `instruction:` `blocks` value does not cite an instruction file, or None when it does or carries another prefix or none. The format is `instruction: <file>: <quote>`; see `INSTRUCTION_PREFIX`."""
    if not isinstance(value, str) or not value.startswith(INSTRUCTION_PREFIX):
        return None
    rest = value[len(INSTRUCTION_PREFIX):]
    if ": " not in rest:
        return f"cites no file: write `instruction: <file>: <quote>`, where <file> is {INSTRUCTION_FILES}"
    name, quote = (part.strip() for part in rest.split(": ", 1))
    path = _instruction_file(name, root)
    if path is None:
        return f"cites {name!r}, which is not an instruction file: <file> is {INSTRUCTION_FILES}; a brief's ask blocks only once it is in the task's completion_condition, and a plan row blocks through the completion_condition clause that names its plan section; cite that clause"
    if not quote:
        return f"cites {name!r} and quotes nothing from it"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return f"cites {name!r}, which could not be read at {path}: <file> must exist on this machine and be {INSTRUCTION_FILES}"
    if _normalized(quote) not in _normalized(text):
        return f"quotes text that is not in {name!r} ({path}), whitespace and case folded"
    return None


def _new_instruction_citation_errors(previous: Optional[Dict[str, Any]], candidate: Dict[str, Any], root: Path) -> List[str]:
    """`_instruction_citation_error` over the findings a hand-written checkpoint newly writes, in a task's `unresolved_findings` or the run-level one (where a final audit's findings sit).

    A lanes file is checked when `review` or `reconfirm` reads it; a final-audit finding never passes through one, so this is its check. A finding whose canonical form is already anywhere on the predecessor stands as stored, the way `_legacy_findings` and `_existing_stamps` leave an older shape or stamp alone, so a stored legacy citation keeps validating and a finding carried unchanged is not re-litigated. Needs the run's worktree to read the cited file, so `_promote` calls it with the live root and `validate_transition`, a pure function over two payloads, does not."""
    def lists(payload: Any) -> List[Tuple[str, Any]]:
        found: List[Tuple[str, Any]] = []
        if isinstance(payload, dict):
            for task in payload.get("tasks") if isinstance(payload.get("tasks"), list) else []:
                if isinstance(task, dict):
                    found.append((f"{task.get('id', '?')} unresolved_findings", task.get("unresolved_findings")))
            found.append(("unresolved_findings", payload.get("unresolved_findings")))
        return found

    existing = {_canonical(f) for _, findings in lists(previous) for f in (findings if isinstance(findings, list) else []) if isinstance(f, dict)}
    errors: List[str] = []
    for where, findings in lists(candidate):
        for index, finding in enumerate(findings if isinstance(findings, list) else []):
            if not isinstance(finding, dict) or _canonical(finding) in existing:
                continue
            citation = _instruction_citation_error(finding.get("blocks"), root)
            if citation is not None:
                errors.append(f"{where} finding {index} blocks {citation} (references/review-contract.md)")
    return errors


def _blocking(findings: Any) -> bool:
    return isinstance(findings, list) and any(
        isinstance(finding, dict) and finding.get("blocks") is not None for finding in findings
    )


def _uncaptioned_carry(findings: Any) -> bool:
    """An `important` or `critical` finding kept rather than fixed, promoted to a task, or shown to be blocking, with no reason recorded for keeping it.

    Carrying is the disposition that costs the least now and the most later, so it is the one that owes a reason once the finding is above minor -- the same rule `_validate_task` already applies to a task's own findings at acceptance. This is written once and reused everywhere a list of findings is what gets carried forward past a gate rather than copied at each site: a task's `unresolved_findings` at acceptance, the run-level `unresolved_findings` at completion, and a completed receipt's own `carried_findings`.
    """
    return isinstance(findings, list) and any(
        isinstance(f, dict) and f.get("severity") in {"critical", "important"} and f.get("blocks") is None
        and not f.get("carried_because")
        for f in findings
    )


def _conflicting_claims(findings: List[Any]) -> str:
    """The claims of the findings a verdict conflicts with, each cut to about 80 characters, at most three, then how many more. Empty when there is nothing to name, so the caller can append it unconditionally."""
    claims = []
    for finding in findings:
        claim = " ".join(str(finding.get("claim", "")).split())
        claims.append(f'"{claim[:77]}..."' if len(claim) > 80 else f'"{claim}"')
    if not claims:
        return ""
    text = "; ".join(claims[:3])
    if len(claims) > 3:
        text += f" and {len(claims) - 3} more"
    return f" (conflicting finding{'s' if len(claims) > 1 else ''}: {text})"


def _verdict_coherence(reviewers: Any, findings: Any) -> List[str]:
    """A verdict is a summary of the role's own findings, and the state can re-derive that summary.

    `BLOCK` with nothing of that role blocking, `REVISE` with nothing of that role at all or with something blocking, `PASS` over a finding the same role wrote -- each is a disagreement between two things one lane produced, and the one place severity was ever adjudicated by anything but the lane. Matched on the normalized role, so a verdict spelled `kein-legacy:critic` and a finding spelled `critic` are read as the one reviewer they are.
    """
    if not isinstance(reviewers, list) or not isinstance(findings, list):
        return []
    errors: List[str] = []
    for reviewer in reviewers:
        if not isinstance(reviewer, dict):
            continue
        role = reviewer.get("reviewer_role")
        normalized_role = _normalize_role(role)
        mine = [f for f in findings if isinstance(f, dict) and _normalize_role(f.get("reviewer_role")) == normalized_role]
        blocking = [f for f in mine if f.get("blocks") is not None]
        verdict = reviewer.get("verdict")
        if verdict == "BLOCK" and not blocking:
            errors.append(f"{role} returned BLOCK with no finding of its own citing what it blocks{_conflicting_claims(mine)}. Record a finding of {role} whose blocks cites the completion condition it breaks, or answer REVISE if none of its findings blocks")
        elif verdict == "REVISE" and blocking:
            errors.append(f"{role} returned REVISE over its own blocking finding{_conflicting_claims(blocking)}. A finding that cites the completion condition is a BLOCK: answer BLOCK for {role}, or, if the finding does not break that condition, correct its blocks field")
        elif verdict == "REVISE" and not mine:
            errors.append(f"{role} returned REVISE with no finding of its own. Record the finding that REVISE carries under reviewer_role {role}, or answer PASS if it found nothing")
        elif verdict == "PASS" and mine:
            errors.append(f"{role} returned PASS over its own recorded finding{_conflicting_claims(mine)}. Record REVISE for {role} (review-contract.md, Final Audit), or, if the finding's reviewer_role was misattributed, correct the role on the finding; do not remove the finding, it is recorded residual risk")
    return errors


def _standing_reviewers(reviewers: Any, acceptance_fingerprint: Any) -> List[Any]:
    """The verdicts of an acceptance that are still a current summary of their role, for coherence.

    A verdict stops being one when a later entry of the same normalized role is a `REVISE`, fresh and independent, read at the acceptance's own fingerprint: that lane read the accepted tree after it and replaced the role's standing findings with its own, so the earlier verdict is history. Nothing else supersedes, and a later `PASS` least of all, because a `PASS` that removed its role's earlier `REVISE` from coherence would remove the anchor of that role's finding. Superseded verdicts stay in the ledger and are only left out of the coherence read.
    Selection is by position over the whole list, so it does not depend on `reviewed_at` or on which fingerprint group a verdict is in. It reads the order of the list as the order of the lanes, which holds because a first acceptance holds one verdict per role (`validate_transition`) and the re-confirmation transition only appends: a later same-role entry is a re-confirmation verdict on every state the validator admits. The elements returned are the list's own objects.
    """
    if not isinstance(reviewers, list):
        return []
    standing: List[Any] = []
    for index, reviewer in enumerate(reviewers):
        role = _normalize_role(reviewer.get("reviewer_role")) if isinstance(reviewer, dict) else None
        superseded = isinstance(reviewer, dict) and any(
            isinstance(later, dict) and _normalize_role(later.get("reviewer_role")) == role
            and later.get("verdict") == "REVISE" and later.get("fresh") is True and later.get("independent") is True
            and later.get("worktree_fingerprint") == acceptance_fingerprint
            for later in reviewers[index + 1:]
        )
        if not superseded:
            standing.append(reviewer)
    return standing


def _one_verdict_per_role_errors(task_id: Any, acceptance: Any) -> List[str]:
    """A first acceptance holds one verdict per normalized role, the rule `review` already enforces on its lanes, so that `_standing_reviewers` can read a later same-role verdict as a re-confirmation one."""
    reviewers = acceptance.get("reviewers") if isinstance(acceptance, dict) else None
    if not isinstance(reviewers, list):
        return []
    counts: Dict[str, int] = {}
    for reviewer in reviewers:
        if isinstance(reviewer, dict):
            role = _normalize_role(reviewer.get("reviewer_role"))
            counts[role] = counts.get(role, 0) + 1
    return [f"{task_id} acceptance reviewers must hold one verdict per role at a first acceptance; {role} has {count}"
            for role, count in counts.items() if count > 1]


def _field_set_error(label: str, actual: Any, expected: frozenset, optional: frozenset = frozenset()) -> str:
    """Name the difference rather than the set the caller then has to go find.

    A field-set mismatch is the first thing a hand-authored `checkpoint` candidate hits, since `start`, `dispatch`, `submit`, `abort` and `close` build their own states. The first measured run hit it and answered by writing a script to read the constant out of this file.
    """
    keys = set(actual) if isinstance(actual, dict) else set()
    missing = sorted(expected - keys)
    unexpected = sorted(keys - expected - optional)
    return (label
            + (f"; missing {missing}" if missing else "")
            + (f"; unexpected {unexpected}" if unexpected else ""))


def _validate_scope_digest(value: Any, label: str) -> List[str]:
    """`dispatch_scope_fingerprint`'s shape: a map from a scope-relative path to the sha256 of that path's content, exactly what `_scope_content_digest` returns. An empty object is valid -- it means the scope covered nothing that existed yet at dispatch."""
    if not isinstance(value, dict):
        return [f"{label} must be an object mapping paths to content hashes"]
    errors: List[str] = []
    for path, value_hash in value.items():
        if not isinstance(path, str) or not path:
            errors.append(f"{label} requires a non-empty string for every key")
        if not _valid_hash(value_hash):
            errors.append(f"{label} requires a valid content hash for {path if isinstance(path, str) else '?'}")
    return errors


def _is_legacy_dispatch_seal(value: Any) -> bool:
    """A `dispatch_scope_fingerprint` written before this correction, in `worktree_fingerprint`'s field shape (`head` plus three diff hashes plus the combined one) rather than the per-path content digest.

    It is a valid seal in the sense that it once satisfied `_validate_fingerprint`, and a state holding it still validates -- refusing it would wedge a run this correction lands under mid-flight, exactly the failure `TASK_OPTIONAL` exists to rule out elsewhere in this file. It cannot answer the restored-scope question the new shape exists for, because it is a diff against HEAD rather than per-path content read straight off the tree, so a task holding one is treated exactly as a task with no seal at all: it cannot park from a write-active status.
    """
    return isinstance(value, dict) and set(value) == FINGERPRINT_FIELDS


def _split_citation(citation: str) -> Tuple[str, Optional[int]]:
    """A citation's path and line: the last `:` followed by a positive decimal integer ends the path, and anything else is all path, so a malformed line suffix fails as a path outside the scope."""
    head, separator, tail = citation.rpartition(":")
    if separator and head and tail.isascii() and tail.isdigit() and int(tail) >= 1:
        return head, int(tail)
    return citation, None


def _citation_path_shape_error(path: str) -> Optional[str]:
    """What is wrong with a citation's path before any tree is read: a citation is a repository-relative file, so an absolute path, a `..` segment, and a trailing `/` (a directory) are not one."""
    if path.startswith("/") or any(segment == ".." for segment in path.split("/")):
        return "is not a path inside the worktree"
    if path.endswith("/"):
        return "names a directory"
    return None


def _line_count(content: bytes) -> int:
    return content.count(b"\n") + (1 if content and not content.endswith(b"\n") else 0)


def _lead_citations_shape_errors(value: Any, label: str) -> List[str]:
    if not isinstance(value, list) or not value:
        return [f"{label} lead_citations must be a non-empty list of unique non-empty strings"]
    seen = set()
    for item in value:
        if not isinstance(item, str) or not item.strip():
            return [f"{label} lead_citations item {item!r} must be a non-empty string"]
        if item in seen:
            return [f"{label} lead_citations item {item!r} is listed twice"]
        seen.add(item)
    return []


def _acceptance_input_hash(acceptance: Any, input_value: Any) -> Optional[str]:
    """The input hash an acceptance counts as having been made under, for the revision-confirmation gate.

    An acceptance written before `input_sha256` existed carries none. Where the run has never been
    amended, every acceptance necessarily predates the only input hash the run has ever had, so an
    absent one reads as the run's current hash -- there is nothing else it could be. Where an
    amendment has landed, an acceptance with no recorded hash cannot be told apart from one made
    under any of the superseded hashes, so it reads as an unknown earlier revision -- `None`, which
    never equals a current hash -- and needs the same re-confirmation a hash that plainly differs
    would.
    """
    recorded = acceptance.get("input_sha256") if isinstance(acceptance, dict) else None
    if isinstance(recorded, str):
        return recorded
    if isinstance(input_value, dict) and not input_value.get("amendments"):
        return input_value.get("sha256")
    return None


def _unconfirmed_task_ids(state: Dict[str, Any]) -> List[str]:
    """The accepted tasks whose acceptance was made under an input revision other than the run's current one, which is to say the ones an amendment left waiting for a re-confirmation lane. Completion refuses while any stands, and `reconfirm` takes only these."""
    current_input_hash = state.get("input", {}).get("sha256")
    return sorted(
        task.get("id") for task in state.get("tasks", [])
        if isinstance(task, dict) and task.get("status") == "accepted"
        and isinstance(task.get("acceptance"), dict)
        and _acceptance_input_hash(task["acceptance"], state.get("input")) != current_input_hash
    )


def _validate_task(task: Any, current_fingerprint: str, inherited: frozenset = frozenset(),
                    now: Optional[datetime] = None, primed: bool = False, existing_stamps: frozenset = frozenset(),
                    existing_roles: frozenset = frozenset(), review_mode: str = "task") -> List[str]:
    if not isinstance(task, dict) or set(task) - TASK_OPTIONAL != TASK_FIELDS:
        return [_field_set_error("Task must use the exact task field set", task, TASK_FIELDS, TASK_OPTIONAL)]
    if task.get("scope_fingerprint") is not None:
        errors_scope = _validate_fingerprint(task["scope_fingerprint"], f"Task {task.get('id', '?')} scope_fingerprint")
        if errors_scope:
            return errors_scope
    if task.get("dispatch_scope_fingerprint") is not None:
        seal = task["dispatch_scope_fingerprint"]
        label = f"Task {task.get('id', '?')} dispatch_scope_fingerprint"
        errors_dispatch = _validate_fingerprint(seal, label) if _is_legacy_dispatch_seal(seal) else _validate_scope_digest(seal, label)
        if errors_dispatch:
            return errors_dispatch
    errors: List[str] = []
    for key in ("id", "title", "completion_condition", "rationale"):
        if not isinstance(task.get(key), str) or not task[key].strip():
            errors.append(f"Task requires non-empty {key}")
    for key in ("scope", "verification_path"):
        value = task.get(key)
        if not isinstance(value, list) or not value or not all(isinstance(item, str) and item for item in value):
            errors.append(f"Task requires non-empty {key}")
    if task.get("status") not in TASK_STATUSES:
        errors.append("Task status is invalid")
    if type(task.get("round")) is not int or task["round"] < 0:
        errors.append("Task round must be non-negative")
    if "blocking_roles" in task:
        blocking_roles_value = task["blocking_roles"]
        if not isinstance(blocking_roles_value, list) or not all(isinstance(role, str) and role.strip() for role in blocking_roles_value):
            errors.append("Task blocking_roles must be a list of non-empty role strings")
    if "delegated_because" in task:
        delegated = task["delegated_because"]
        delegated_label = f"Task {task.get('id', '?')}"
        if not isinstance(delegated, str) or not delegated.strip():
            errors.append(f"{delegated_label} delegated_because must be a non-empty string")
        if task.get("status") in {"pending", "withdrawn"}:
            errors.append(f"{delegated_label} delegated_because cannot be held by a {task.get('status')} task: dispatch writes it and the transitions that drop the seal drop it")
        if "lead_citations" in task:
            errors.append(f"{delegated_label} holds both lead_citations and delegated_because: a task is implemented by the lead or delegated, not both")
    if "worktree_lane" in task:
        errors.extend(_wl_shape_errors(task["worktree_lane"], f"Task {task.get('id', '?')}"))
        if "delegated_because" not in task:
            errors.append(f"Task {task.get('id', '?')} holds worktree_lane without delegated_because: a lane is a delegated task, and dispatch --lane-plan writes both")
    if "lead_citations" in task:
        citations = task["lead_citations"]
        task_label = f"Task {task.get('id', '?')}"
        shape_errors = _lead_citations_shape_errors(citations, task_label)
        errors.extend(shape_errors)
        if not shape_errors:
            seal = task.get("dispatch_scope_fingerprint")
            if task.get("status") in {"pending", "withdrawn"}:
                errors.append(f"{task_label} lead_citations {citations!r} cannot be held by a {task.get('status')} task: dispatch writes them and the transitions that drop the seal drop them")
            if not isinstance(seal, dict) or _is_legacy_dispatch_seal(seal):
                errors.append(f"{task_label} lead_citations {citations!r} need the task's current dispatch_scope_fingerprint to cite against")
            else:
                # A path outside the seal is a file the lead read that the task does not change. Whether git tracks it is a question for the tree, which this pure check never reads: the checkpoint that dispatches the task asks it, and the citations cannot change after.
                for citation in citations:
                    cited_path = _split_citation(citation)[0]
                    if cited_path in seal:
                        continue
                    shape_error = _citation_path_shape_error(cited_path)
                    if shape_error is not None:
                        errors.append(f"{task_label} citation {citation!r} {shape_error}; cite a file inside the task's scope at dispatch or a file git tracks in the worktree")
    parked = task.get("parked")
    if task.get("status") == "parked":
        if not isinstance(parked, dict) or set(parked) - PARKED_OPTIONAL != PARKED_FIELDS:
            errors.append(_field_set_error(f"Task {task.get('id', '?')} parked must use the exact field set", parked, PARKED_FIELDS, PARKED_OPTIONAL))
        else:
            if not isinstance(parked.get("question"), str) or not parked["question"].strip():
                errors.append("Task parked requires a non-empty question")
            if parked.get("from") not in PARKED_FROM_VALUES:
                errors.append(f"Task parked.from must be one of {', '.join(sorted(PARKED_FROM_VALUES))}")
            decision_ref = parked.get("decision_ref")
            if decision_ref is not None and (not isinstance(decision_ref, str) or not decision_ref.strip()):
                errors.append("Task parked.decision_ref must be null or non-empty text")
            if not _valid_time(parked.get("at")):
                errors.append("Task parked requires a timezone-aware at")
            # `route` and `diverged_paths` name the second route into this park: present together or not at all, and only where a seal comparison could have happened to diverge from in the first place -- never on a park `from` `pending`, which held no seal.
            has_route, has_diverged = "route" in parked, "diverged_paths" in parked
            if has_route != has_diverged:
                errors.append(f"Task {task.get('id', '?')} parked.route and parked.diverged_paths must appear together or not at all")
            elif has_route:
                if parked.get("from") == "pending":
                    errors.append(f"Task {task.get('id', '?')} parked.route cannot appear on a park from pending: pending held no seal to diverge from")
                if parked.get("route") not in PARKED_ROUTE_VALUES:
                    errors.append(f"Task {task.get('id', '?')} parked.route must be one of {', '.join(sorted(PARKED_ROUTE_VALUES))}")
                diverged_paths = parked.get("diverged_paths")
                if not isinstance(diverged_paths, list) or not diverged_paths or not all(isinstance(p, str) and p for p in diverged_paths):
                    errors.append(f"Task {task.get('id', '?')} parked.diverged_paths must be a non-empty list of non-empty strings")
    elif parked is not None:
        errors.append("Only a parked task may carry parked facts")
    kept_paths = task.get("diverged_paths")
    if kept_paths is not None:
        if not isinstance(kept_paths, list) or not kept_paths or not all(isinstance(path, str) and path for path in kept_paths):
            errors.append(f"Task {task.get('id', '?')} diverged_paths must be a non-empty list of non-empty strings")
        elif kept_paths != sorted(set(kept_paths)):
            errors.append(f"Task {task.get('id', '?')} diverged_paths must be sorted and unique")
        if task.get("status") == "withdrawn":
            errors.append(f"Task {task.get('id', '?')} cannot be withdrawn while it carries diverged_paths: its own work is in the tree")
    withdrawn = task.get("withdrawn")
    if task.get("status") == "withdrawn":
        if not isinstance(withdrawn, dict) or set(withdrawn) != WITHDRAWN_FIELDS:
            errors.append(_field_set_error(f"Task {task.get('id', '?')} withdrawn must use the exact field set", withdrawn, WITHDRAWN_FIELDS))
        else:
            if not isinstance(withdrawn.get("reason"), str) or not withdrawn["reason"].strip():
                errors.append("Task withdrawn requires a non-empty reason")
            if withdrawn.get("from") not in WITHDRAWN_FROM_VALUES:
                errors.append(f"Task withdrawn.from must be one of {', '.join(sorted(WITHDRAWN_FROM_VALUES))}")
            if not _valid_time(withdrawn.get("at")):
                errors.append("Task withdrawn requires a timezone-aware at")
    elif withdrawn is not None:
        errors.append("Only a withdrawn task may carry withdrawn facts")
    verification = task.get("latest_verification")
    if not isinstance(verification, list):
        errors.append("Task latest_verification must be a list")
        verification = []
    else:
        for item in verification:
            errors.extend(_validate_verification(item, now=now, existing_stamps=existing_stamps))
    findings = task.get("unresolved_findings")
    errors.extend(_validate_findings(findings, task.get("completion_condition") if isinstance(task.get("completion_condition"), str) else None,
                                     inherited if task.get("status") != "accepted" else frozenset(), existing_roles))
    acceptance = task.get("acceptance")
    if acceptance is not None:
        if not isinstance(acceptance, dict) or set(acceptance) - ACCEPTANCE_OPTIONAL != ACCEPTANCE_FIELDS:
            errors.append(_field_set_error("Task acceptance must use the exact field set", acceptance, ACCEPTANCE_FIELDS, ACCEPTANCE_OPTIONAL))
        else:
            acceptance_fingerprint = acceptance.get("worktree_fingerprint", "")
            if not _valid_hash(acceptance_fingerprint):
                errors.append("Task acceptance requires a valid worktree fingerprint")
            if "input_sha256" in acceptance and not _valid_hash(acceptance.get("input_sha256")):
                errors.append("Task acceptance input_sha256 must be a valid hash when present")
            if "skipped" in acceptance:
                errors.extend(_skipped_errors(acceptance["skipped"], "Task acceptance"))
            if "reconfirmed" in acceptance:
                errors.extend(_reconfirmed_errors(acceptance["reconfirmed"], acceptance.get("round"), now, existing_stamps))
            reviewers = acceptance.get("reviewers")
            if not isinstance(reviewers, list):
                errors.append("Task acceptance reviewers must be a list")
                reviewers = []
            # The third disposition. A non-blocking finding may be fixed before acceptance: the executor corrects within its required_correction, the task's verification path is re-run on the corrected tree, and the lead reads that diff. No fresh lane -- the review that found it already happened, the finding does not touch whether the task is done, and the final audit reads the whole change again. So the verdicts stand at the fingerprint they reviewed, and the acceptance stands at the corrected one.
            fixed = acceptance.get("fixed")
            if fixed is None:
                fixed = []
            elif not isinstance(fixed, list):
                errors.append("Task acceptance fixed must be a list of findings")
                fixed = []
            else:
                errors.extend(_validate_findings(fixed, task.get("completion_condition") if isinstance(task.get("completion_condition"), str) else None,
                                                 existing_roles=existing_roles))
                if _blocking(fixed):
                    errors.append("A finding that cites the completion condition cannot be fixed under the same review; it needs a correction round")
                if any(isinstance(f, dict) and f.get("carried_because") for f in fixed):
                    errors.append("A fixed finding carries no carried_because")
            # A reviewer bound to the acceptance's own `worktree_fingerprint` is reading the tree as it now
            # stands -- always a real value the checkpoint anchors elsewhere -- rather than whatever the
            # rest of `reviewers` shared, so it is excluded here from the "one shared fingerprint" rule.
            # A re-confirmation verdict is exactly this shape: it judges the task against the amended plan
            # on the tree actually checked in, not the one the original lanes read before a `fixed`
            # finding moved the acceptance's own fingerprint past them.
            original_reviewers = [r for r in reviewers if not (isinstance(r, dict) and r.get("worktree_fingerprint") == acceptance_fingerprint)]
            reviewed = {r.get("worktree_fingerprint") for r in original_reviewers if isinstance(r, dict)}
            reviewed_fingerprint = next(iter(reviewed)) if len(reviewed) == 1 else acceptance_fingerprint
            if len(reviewed) > 1:
                errors.append("Task acceptance reviewers must all have read one fingerprint")
            if fixed and reviewed_fingerprint == acceptance_fingerprint:
                errors.append("Task acceptance records fixed findings but the tree the reviewers read is the tree accepted; nothing was fixed")
            if not fixed:
                reviewed_fingerprint = acceptance_fingerprint
            if fixed and not reviewers:
                errors.append("Task acceptance records fixed findings but no reviewer: a finding is fixed after a lane found it")
            for reviewer in reviewers:
                expected_fingerprint = acceptance_fingerprint if (isinstance(reviewer, dict) and reviewer.get("worktree_fingerprint") == acceptance_fingerprint) else reviewed_fingerprint
                errors.extend(_validate_verdict(reviewer, task.get("id", ""), task.get("round", -1), expected_fingerprint, now=now, existing_stamps=existing_stamps, existing_roles=existing_roles))
            current_verification = any(
                isinstance(item, dict) and item.get("exit_code") == 0
                and item.get("round") == task.get("round")
                and item.get("worktree_fingerprint") == acceptance_fingerprint
                for item in verification
            )
            if not current_verification:
                errors.append("Accepted task requires current-round verification")
            # `REVISE` accepts: its findings are real, carried on the task, and not about whether the task is done. Only `BLOCK` says that.
            # A previous reviewer is ordinarily never fresh, so it never satisfies this on its own -- except for a run started `--primed`: there, the reviewer that raised the `BLOCK` may review the whole result again with the earlier findings as history and count, provided it is still independent of the executor, round > 0 (round 0 never had a prior `BLOCK` to close), and its own normalized role is among `blocking_roles`, the roles `_autofill` recorded from the correction that opened this round -- a role that never blocked has nothing here to close primed.
            # A round recorded with none at all (the correction opened some other way, such as a re-confirmation's negative judgement rather than a `BLOCK`) closes primed for no role, and neither does a task with no `blocking_roles` at all: that is a task never blocked, whatever its round, since a hand dispatch can raise the round.
            raw_blocking_roles = task.get("blocking_roles")
            blocking_roles = None if raw_blocking_roles is None else frozenset(
                _normalize_role(role) for role in raw_blocking_roles if isinstance(role, str)
            )
            current_pass = any(
                isinstance(item, dict) and item.get("verdict") in {"PASS", "REVISE"}
                and (
                    item.get("fresh") is True
                    or (
                        primed and item.get("fresh") is False and task.get("round", 0) > 0
                        and blocking_roles is not None and _normalize_role(item.get("reviewer_role")) in blocking_roles
                    )
                )
                and item.get("independent") is True
                and item.get("round") == task.get("round")
                and item.get("worktree_fingerprint") == reviewed_fingerprint
                for item in reviewers
            )
            if review_mode == "final":
                # Under `final` the lead's own re-run accepts a task and a reviewer is optional, so freshness is not asked of a verdict that is present; every other rule on a verdict still holds. A reviewer of each role that blocked this task's earlier round is owed, though, whatever else filed: the blocking role is closed only by a reviewer of that role.
                if blocking_roles and task.get("round", 0) > 0:
                    closers = {_normalize_role(item.get("reviewer_role")) for item in reviewers
                               if isinstance(item, dict) and item.get("verdict") in {"PASS", "REVISE"} and item.get("independent") is True
                               and item.get("round") == task.get("round") and item.get("worktree_fingerprint") == reviewed_fingerprint}
                    missing_roles = sorted(blocking_roles - closers)
                    if missing_roles:
                        errors.append(f"blocking roles still missing: {', '.join(missing_roles)}")
            elif not current_pass:
                errors.append("Accepted task requires a fresh independent PASS or REVISE")
            if any(isinstance(item, dict) and item.get("verdict") == "BLOCK" for item in reviewers):
                errors.append("Accepted task cannot retain a current BLOCK verdict")
            if acceptance.get("round") != task.get("round"):
                errors.append("Task acceptance does not match the current round")
            # A `fixed` finding is resolved by the tree a reviewer at the acceptance's own fingerprint reads, so a re-confirmation lane may answer `PASS` though its role wrote one; only a reviewer who read the tree before the fix is still a summary of it.
            # A later fresh independent `REVISE` of a role supersedes that role's earlier verdicts for this read, in either group; they stay in the ledger. A `PASS` supersedes nothing, so a `PASS` over its role's standing finding is still refused.
            carried = findings if isinstance(findings, list) else []
            standing_ids = {id(r) for r in _standing_reviewers(reviewers, acceptance_fingerprint)}
            errors.extend(_verdict_coherence([r for r in original_reviewers if id(r) in standing_ids], carried + fixed))
            errors.extend(_verdict_coherence([r for r in reviewers if r not in original_reviewers and id(r) in standing_ids], carried))
    if task.get("status") == "accepted" and acceptance is None:
        errors.append("Accepted task requires acceptance facts")
    if task.get("status") == "accepted":
        if _blocking(findings):
            errors.append("Accepted task cannot retain a finding that blocks its completion condition")
        # Carrying is the disposition that costs the least now and the most later, so it is the one that owes a reason once the finding is above minor. The severity the role assigned finally has a consumer: it prices the carry, and it never gates the acceptance. `_uncaptioned_carry` is the same predicate `validate_transition` applies to the run-level list at completion and `validate_state` applies to a receipt's `carried_findings`.
        if _uncaptioned_carry(findings):
            errors.append("Accepted task carrying an important or critical finding must record carried_because, fix it before acceptance, or promote it to a task")
    if task.get("status") != "accepted" and acceptance is not None:
        errors.append("Only an accepted task may retain acceptance facts")
    return errors


def _validate_amendments(input_value: Dict[str, Any]) -> List[str]:
    amendments = input_value.get("amendments")
    if amendments is None:
        return []
    if not isinstance(amendments, list):
        return ["Input amendments must be a list"]
    errors: List[str] = []
    previous_hash: Optional[str] = None
    for index, entry in enumerate(amendments):
        if not isinstance(entry, dict) or set(entry) != AMENDMENT_FIELDS:
            errors.append(_field_set_error(f"Amendment {index} must use the exact field set", entry, AMENDMENT_FIELDS))
            continue
        if not isinstance(entry.get("reason"), str) or not entry["reason"].strip():
            errors.append(f"Amendment {index} requires a non-empty reason")
        if not _valid_time(entry.get("at")):
            errors.append(f"Amendment {index} requires a timezone-aware at")
        if not _valid_hash(entry.get("from")) or not _valid_hash(entry.get("to")) or entry.get("from") == entry.get("to"):
            errors.append(f"Amendment {index} must move from one input hash to a different one")
        if previous_hash is not None and entry.get("from") != previous_hash:
            errors.append(f"Amendment {index} does not continue from the previous amendment")
        previous_hash = entry.get("to")
    if amendments and previous_hash != input_value.get("sha256"):
        errors.append("The last amendment must end at the input's current sha256; an input that moved again needs another `amend --reason`")
    return errors


def _review_entry_errors(task: Dict[str, Any], observed_fingerprint: Any) -> List[str]:
    """What a checkpoint that newly moves a task into `reviewing` owes: a passing verification of this round, at the scope's fingerprint as this checkpoint reads it.

    This is a rule on the transition and not on the standing state, so a state written before it still validates and a task already `reviewing` is never asked again. It exists because the only other verification check sat at acceptance, after a reviewer had already spent a lane on a tree nobody had run.
    `TASK_TRANSITIONS` is not touched: a task still reaches `reviewing` only from `verifying`, and this is what a hand-written checkpoint over that edge has to carry. A task with no `scope_fingerprint` of its own, recorded before the field existed, is read at the whole tree's only when `validate_transition` is called directly on a state that bypassed `_autofill`.
    At a checkpoint `_autofill` first fills every task not yet accepted with its scope fingerprint, so that fallback is not reached there, and a verification recorded at the whole tree's fingerprint before the field existed no longer matches and has to be made again.
    """
    label = task.get("id", "?")
    verification = task.get("latest_verification")
    if not isinstance(verification, list) or not verification:
        return [f"{label} cannot enter reviewing without a verification: its latest_verification is empty"]
    scoped = task.get("scope_fingerprint")
    expected = scoped.get("fingerprint") if isinstance(scoped, dict) else observed_fingerprint
    items = [item for item in verification if isinstance(item, dict)]
    errors: List[str] = []
    if any(item.get("exit_code") != 0 for item in items):
        errors.append(f"{label} cannot enter reviewing: every verification must have exit_code 0")
    if any(item.get("round") != task.get("round") for item in items):
        errors.append(f"{label} cannot enter reviewing: every verification must be of the task's current round")
    if any(item.get("worktree_fingerprint") != expected for item in items):
        errors.append(f"{label} cannot enter reviewing: every verification must match the task's scope fingerprint at this checkpoint; the scope moved after it ran")
    return errors


def _amendment_transition_errors(previous: Any, candidate: Any) -> List[str]:
    """The input may move under a run, and only through an amendment that says why.

    A plan is edited while its run is live whenever an owner ruling or a factual correction lands in it, and refusing the run at that point restarts it for a ledger's worth of nothing: three phase-48 and phase-49 runs were aborted and reopened on the same tree for exactly this. The identity rule stays -- a candidate that moves the hash without the entry is still refused -- and the entry is what the receipt carries, so the reader who inherits the tree sees what the plan was approved as and what it became.
    """
    refusal = ["Transition cannot change input identity; `amend --reason` records why the input moved"]
    if not isinstance(previous, dict) or not isinstance(candidate, dict):
        return refusal
    for key in ("kind", "reference"):
        if previous.get(key) != candidate.get(key):
            return refusal
    before = previous.get("amendments") or []
    after = candidate.get("amendments") or []
    if len(after) != len(before) + 1 or after[:len(before)] != before:
        return refusal
    entry = after[-1]
    if not isinstance(entry, dict) or entry.get("from") != previous.get("sha256") or entry.get("to") != candidate.get("sha256"):
        return refusal
    return []


def _validate_final_audit_history(value: Any, now: Optional[datetime] = None, existing_stamps: frozenset = frozenset(),
                                   existing_roles: frozenset = frozenset()) -> List[str]:
    """The shape of `final_audit_history`, which is a record and not a gate: each entry's verdicts and findings are checked as any whole-change ones are, but not against one another, because a `voided` entry holds verdicts whose findings stand on the run-level list.

    A `blocked` entry holds a `BLOCK` verdict or a blocking finding and a `voided` one holds neither, since a standing final audit cannot hold a blocking finding.
    """
    if not isinstance(value, list) or not value:
        return ["final_audit_history is present only as a non-empty list"]
    errors: List[str] = []
    for index, entry in enumerate(value):
        label = f"final_audit_history[{index}]"
        if not isinstance(entry, dict) or set(entry) != FINAL_AUDIT_HISTORY_FIELDS:
            errors.append(_field_set_error(f"{label} must use the exact field set", entry, FINAL_AUDIT_HISTORY_FIELDS))
            continue
        if not _valid_time(entry["at"]):
            errors.append(f"{label} requires a timezone-aware at")
        if type(entry["round"]) is not int or entry["round"] < 0:
            errors.append(f"{label} round must be non-negative")
        if not _valid_hash(entry["worktree_fingerprint"]):
            errors.append(f"{label} requires a valid worktree_fingerprint")
        if entry["outcome"] not in FINAL_AUDIT_HISTORY_OUTCOMES:
            errors.append(f"{label} outcome must be one of {', '.join(sorted(FINAL_AUDIT_HISTORY_OUTCOMES))}")
        verdicts = entry["verdicts"]
        if not isinstance(verdicts, list) or not verdicts:
            errors.append(f"{label} requires its verdicts as a non-empty list")
            verdicts = []
        for verdict in verdicts:
            errors.extend(_validate_verdict(verdict, "whole-change", entry["round"] if type(entry["round"]) is int else -1, entry["worktree_fingerprint"], now=now, existing_stamps=existing_stamps, existing_roles=existing_roles))
        errors.extend(_validate_findings(entry["findings"], existing_roles=existing_roles))
        blocking = _blocking(entry["findings"]) or any(isinstance(verdict, dict) and verdict.get("verdict") == "BLOCK" for verdict in verdicts)
        if entry["outcome"] == "blocked" and not blocking:
            errors.append(f"{label} is blocked but holds no BLOCK verdict and no blocking finding")
        if entry["outcome"] == "voided" and blocking:
            errors.append(f"{label} is voided and holds a BLOCK verdict or a blocking finding: that is a blocked pass")
    return errors


def _lead_produced_round(state: Any, task: Any) -> bool:
    """Whether the verification the lead's own `submit` recorded is the re-run an acceptance needs: round 0 of a task the lead implemented, where the lead ran the commands itself, or of a worktree lane whose launch is on record and which is not stopped, where the lead's `submit` after merging the lane's branch is that run. Every other round, and every other delegated task, needs a re-run of its own. The lane half is as pure as the rest: whether the branch is merged and the child finished is read live by `review` and the checkpoint's external-state check."""
    return isinstance(task, dict) and task.get("round") == 0 and ("lead_citations" in task or _wl_unstopped(task))


def _wl_launched(task: Any) -> bool:
    """Whether the task's `worktree_lane` records a launch: the child was tossed and `lane --toss-output` wrote its worktree, branch, base commit and handle."""
    lane = task.get("worktree_lane") if isinstance(task, dict) else None
    return isinstance(lane, dict) and LANE_LAUNCH_FIELDS <= set(lane)


def _wl_unstopped(task: Any) -> bool:
    """A launched lane whose lead has not recorded that its work will not be merged."""
    return _wl_launched(task) and "stopped" not in task["worktree_lane"]


def _wl_shape_errors(lane: Any, label: str) -> List[str]:
    """The shape of a `worktree_lane`: the plan and its hash, the launch fields all or none, and a `stopped` record only once launched."""
    if not isinstance(lane, dict):
        return [f"{label} worktree_lane must be an object"]
    keys = set(lane)
    allowed = LANE_PLAN_FIELDS | LANE_LAUNCH_FIELDS | {"stopped"}
    errors: List[str] = []
    if not LANE_PLAN_FIELDS <= keys or keys - allowed:
        return [f"{label} worktree_lane must carry plan and plan_sha256, optionally the launch fields {', '.join(sorted(LANE_LAUNCH_FIELDS))} and stopped; it holds {', '.join(sorted(keys))}"]
    if not isinstance(lane.get("plan"), str) or not lane["plan"].strip():
        errors.append(f"{label} worktree_lane plan must be a non-empty path")
    if not _valid_hash(lane.get("plan_sha256")):
        errors.append(f"{label} worktree_lane plan_sha256 must be a sha256")
    launch = keys & LANE_LAUNCH_FIELDS
    if launch and launch != LANE_LAUNCH_FIELDS:
        errors.append(f"{label} worktree_lane holds {', '.join(sorted(launch))} of the launch fields; they are all present or all absent, missing {', '.join(sorted(LANE_LAUNCH_FIELDS - launch))}")
    elif launch:
        for key in ("worktree", "branch", "handle"):
            if not isinstance(lane.get(key), str) or not lane[key].strip():
                errors.append(f"{label} worktree_lane {key} must be a non-empty string")
        if not _valid_oid(lane.get("base_commit")):
            errors.append(f"{label} worktree_lane base_commit must be a commit id")
        if not _valid_time(lane.get("tossed_at")):
            errors.append(f"{label} worktree_lane tossed_at must be a timezone-aware time")
    if "stopped" in lane:
        stopped = lane["stopped"]
        if launch != LANE_LAUNCH_FIELDS:
            errors.append(f"{label} worktree_lane stopped needs a launched lane")
        elif not isinstance(stopped, dict) or not LANE_STOPPED_FIELDS <= set(stopped) <= LANE_STOPPED_FIELDS | LANE_STOPPED_OPTIONAL:
            errors.append(f"{label} worktree_lane stopped must carry {', '.join(sorted(LANE_STOPPED_FIELDS))} and optionally discard")
        else:
            if not _valid_time(stopped.get("at")):
                errors.append(f"{label} worktree_lane stopped.at must be a timezone-aware time")
            if not isinstance(stopped.get("reason"), str) or not stopped["reason"].strip():
                errors.append(f"{label} worktree_lane stopped.reason must be non-blank")
            if stopped.get("child_lifecycle") not in LANE_STOPPED_LIFECYCLES:
                errors.append(f"{label} worktree_lane stopped.child_lifecycle must be one of {', '.join(sorted(LANE_STOPPED_LIFECYCLES))}")
            if stopped.get("branch_tip") is not None and not _valid_oid(stopped.get("branch_tip")):
                errors.append(f"{label} worktree_lane stopped.branch_tip must be a commit id or null")
            if "discard" in stopped and stopped["discard"] is not True:
                errors.append(f"{label} worktree_lane stopped.discard is present only as true")
    return errors


def _wl_transition_errors(task: Dict[str, Any], old: Dict[str, Any], old_status: Any, new_status: Any) -> List[str]:
    """What may move a task's `worktree_lane` between two checkpoints, besides the seal's own moves. `dispatch --lane-plan` writes `{plan, plan_sha256}` as the task leaves `pending`, and `unpark` and `withdraw` drop the record; nothing else rewrites it except the two additions `lane` makes, the launch fields once, on an implementing task, and the `stopped` record, then `discard` into it. A launched lane cannot park until it is stopped, because a parked task holds nothing the lead would then look for in the child's worktree."""
    task_id = task["id"]
    before, after = old.get("worktree_lane"), task.get("worktree_lane")
    errors: List[str] = []
    if before != after:
        seal_move = (old_status == "pending" and new_status == "implementing") or (old_status == "parked" and new_status in {"pending", "withdrawn"})
        if seal_move:
            if old_status == "pending" and after is not None and set(after) != LANE_PLAN_FIELDS:
                errors.append(f"{task_id} worktree_lane is written by dispatch with its plan only; the launch and stop records come from lane")
            if old_status == "parked" and after is not None:
                errors.append(f"{task_id} worktree_lane is dropped when the task is unparked or withdrawn")
        elif isinstance(before, dict) and isinstance(after, dict):
            launch_added = "stopped" not in before and not (LANE_LAUNCH_FIELDS & set(before)) and {k: v for k, v in after.items() if k not in LANE_LAUNCH_FIELDS} == before and LANE_LAUNCH_FIELDS <= set(after)
            stop_added = LANE_LAUNCH_FIELDS <= set(before) and "stopped" not in before and {k: v for k, v in after.items() if k != "stopped"} == before and "stopped" in after
            discard_added = isinstance(before.get("stopped"), dict) and isinstance(after.get("stopped"), dict) and "discard" not in before["stopped"] \
                and after["stopped"].get("discard") is True and {k: v for k, v in after["stopped"].items() if k != "discard"} == before["stopped"] \
                and {k: v for k, v in after.items() if k != "stopped"} == {k: v for k, v in before.items() if k != "stopped"}
            if launch_added:
                if not (old_status == new_status == "implementing"):
                    errors.append(f"{task_id} worktree_lane launch is recorded on an implementing task")
            elif stop_added:
                if not (old_status == new_status and new_status in {"implementing", "correcting"}):
                    errors.append(f"{task_id} worktree_lane stopped is recorded on an implementing or correcting task")
            elif discard_added:
                if old_status != new_status:
                    errors.append(f"{task_id} worktree_lane stopped.discard is added without the task changing status")
            else:
                errors.append(f"{task_id} worktree_lane cannot change except when dispatched, unparked or withdrawn, or by lane --toss-output and lane --stopped")
        else:
            errors.append(f"{task_id} worktree_lane cannot change except when dispatched, unparked or withdrawn, or by lane --toss-output and lane --stopped")
    if new_status == "parked" and old_status in {"implementing", "correcting"} and _wl_launched(task) and "stopped" not in task["worktree_lane"]:
        errors.append(f"{task_id} cannot park from {old_status} while its worktree lane is launched and not stopped: record `lane {task_id} --stopped` first")
    return errors



def _wl_git(root: Path, args: List[str]) -> Optional[subprocess.CompletedProcess]:
    """One read-only git call over `root`; a git that cannot run reads as no answer, which every caller takes as the cautious one."""
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError:
        return None


def _wl_tip(root: Path, branch: str) -> Optional[str]:
    """The commit the lane branch points at, or None when the branch is gone or git cannot say."""
    result = _wl_git(root, ["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}"])
    tip = result.stdout.strip() if result is not None and result.returncode == 0 else ""
    return tip or None


def _wl_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    result = _wl_git(root, ["merge-base", "--is-ancestor", ancestor, descendant])
    return result is not None and result.returncode == 0


def _wl_branch_state(root: Path, lane: Dict[str, Any]) -> str:
    """The branch test of a lane, read live: `merged` when the branch exists, its tip is not an ancestor of `base_commit`, and its tip is an ancestor of HEAD in the run's worktree; `none-beyond-base` when it holds no commit beyond `base_commit`; `missing` when it is gone or git cannot say; `unmerged` otherwise. Anything unreadable reads as not merged."""
    tip = _wl_tip(root, lane["branch"])
    if tip is None:
        return "missing"
    if _wl_ancestor(root, tip, lane["base_commit"]):
        return "none-beyond-base"
    return "merged" if _wl_ancestor(root, tip, "HEAD") else "unmerged"


def _wl_unmerged_message(task_id: str, lane: Dict[str, Any], branch_state: str) -> str:
    branch = lane["branch"]
    if branch_state == "none-beyond-base":
        return (f"{task_id}'s lane branch {branch} holds no commit beyond its base {lane['base_commit'][:12]}: stage the task's scope paths in {lane['worktree']} (`git add -- <scope paths>`, never .agents/kein/runs/) and commit them on {branch}, "
                f"merge it, then submit the verification path run on the merged tree; or record `lane {task_id} --stopped` when the lane's work will not be merged (on an implementing or correcting task)")
    if branch_state == "missing":
        return (f"{task_id}'s lane branch {branch} is gone, so the branch test cannot read it: when the lane's work is already in this branch, recreate the name at the commit the child's work ended on (`git branch {branch} <commit>`); "
                f"otherwise record `lane {task_id} --stopped` (on an implementing or correcting task)")
    return (f"{task_id}'s lane branch {branch} is not merged into this branch: merge it, then submit the verification path run on the merged tree; or record `lane {task_id} --stopped` when the lane's work will not be merged "
            f"(a stop is recorded on an implementing or correcting task, so a task already reviewing goes to correction first)")


def _wl_removal_safe(root: Path, lane: Dict[str, Any]) -> bool:
    """The removal rule: a lane's worktree and branch may be removed only when the branch is merged, holds no commit beyond `base_commit`, or the stop recorded `--discard`; the child's receipt is copied first. A branch that cannot be found reads as not merged, since a child that renamed its branch holds commits no removal should delete."""
    stopped = lane.get("stopped")
    if isinstance(stopped, dict) and stopped.get("discard") is True:
        return True
    return _wl_branch_state(root, lane) in {"merged", "none-beyond-base"}


def _wl_present(root: Path, lane: Dict[str, Any]) -> bool:
    """Whether the lane's worktree directory or its branch still exists."""
    return Path(lane["worktree"]).exists() or _wl_tip(root, lane["branch"]) is not None


def _wl_reads_plan(payload: Any, worktree: Path, plan: str) -> bool:
    """Whether a child's state or receipt ran on the lane plan: its `input.reference`, or `input_reference` on an aborted receipt, resolves to the plan's repository-relative path inside the child's worktree."""
    if not isinstance(payload, dict):
        return False
    reference = payload.get("input_reference") if payload.get("lifecycle") == "aborted" else (payload.get("input") or {}).get("reference") if isinstance(payload.get("input"), dict) else None
    if not isinstance(reference, str) or not reference:
        return False
    try:
        base = worktree.resolve()
        candidate = Path(reference) if os.path.isabs(reference) else base / reference
        return os.path.normpath(candidate.resolve().relative_to(base)) == os.path.normpath(plan)
    except (OSError, ValueError):
        return False


def _wl_child(run_dir: Path, task: Dict[str, Any]) -> Tuple[Optional[Path], str]:
    """The child run of a lane and its lifecycle, read from disk only: the latest run id among the states under `<worktree>/.agents/kein/runs/execute/` that ran on the lane plan, with `unstarted` when the worktree exists and holds none; the copy at `<run dir>/lanes/<task>.receipt.json` once the worktree is gone, which reads `missing` unless it is terminal; `unlaunched` before a launch is on record."""
    lane = task.get("worktree_lane") or {}
    if not _wl_launched(task):
        return None, "unlaunched"
    worktree = Path(lane["worktree"])
    receipt = run_dir / "lanes" / f"{task['id']}.receipt.json"
    if worktree.is_dir():
        found: List[Tuple[str, Path, Dict[str, Any]]] = []
        for candidate in sorted((worktree / ".agents" / "kein" / "runs" / "execute").glob("*/state.json")):
            try:
                payload = json.loads(candidate.read_text())
            except (OSError, UnicodeError, ValueError):
                continue
            if _wl_reads_plan(payload, worktree, lane["plan"]):
                found.append((str(payload.get("run_id") or candidate.parent.name), candidate, payload))
        if not found:
            return None, "unstarted"
        _, path, payload = max(found, key=lambda item: item[0])
        lifecycle = payload.get("lifecycle")
        return path, lifecycle if isinstance(lifecycle, str) else "missing"
    if receipt.is_file():
        try:
            lifecycle = json.loads(receipt.read_text()).get("lifecycle")
        except (OSError, UnicodeError, ValueError, AttributeError):
            lifecycle = None
        return receipt, lifecycle if lifecycle in TERMINAL_LIFECYCLES else "missing"
    return None, "missing"


def _wl_child_review(path: Optional[Path]) -> Optional[str]:
    """The review mode of the child run at `path`, `task` for one that never recorded it."""
    if path is None:
        return None
    try:
        return _review_mode(json.loads(path.read_text()))
    except (OSError, UnicodeError, ValueError):
        return None


def _wl_plan_attempts(lanes_dir: Path, task_id: str) -> int:
    """How many dispatches of this task moved a `.toss` or `.toss.part` aside: the highest `<k>` of its `.superseded-<k>` files."""
    highest = 0
    if lanes_dir.is_dir():
        for name in os.listdir(lanes_dir):
            match = re.fullmatch(re.escape(task_id) + r"\.toss(?:\.part)?\.superseded-(\d+)", name)
            if match:
                highest = max(highest, int(match.group(1)))
    return highest


def _wl_name(run_id: str, task_id: str, attempt: int) -> str:
    """The worktree name `toss.sh --name` takes: `<parent run id>-<task id>-<n>`, anything outside `[A-Za-z0-9._-]` replaced with `-`."""
    return re.sub(r"[^A-Za-z0-9._-]", "-", f"{run_id}-{task_id}-{attempt}")


def _wl_toss_command(run_dir: Path, task_id: str, plan_path: Path, name: str, mode: str) -> str:
    part = run_dir / "lanes" / f"{task_id}.toss.part"
    return f"ocs toss {shlex.quote(str(plan_path))} -xl --name {name} --flags '--review {mode}' > {shlex.quote(str(part))} && mv {shlex.quote(str(part))} {shlex.quote(str(run_dir / 'lanes' / (task_id + '.toss')))}"

def _skipped_errors(skipped: Any, label: str) -> List[str]:
    """The shape of a list of skipped records, `{entry, reason}` each: a `verification_path` entry the lead did not run, and why."""
    if not isinstance(skipped, list) or not skipped:
        return [f"{label} skipped must be a non-empty list of {{entry, reason}}"]
    errors: List[str] = []
    for index, item in enumerate(skipped):
        if not isinstance(item, dict) or set(item) != {"entry", "reason"}:
            errors.append(f"{label} skipped record {index} must carry exactly entry and reason")
        elif not all(isinstance(item[key], str) and item[key].strip() for key in ("entry", "reason")):
            errors.append(f"{label} skipped record {index} needs a non-empty entry and a non-blank reason")
    return errors


RECONFIRMED_FIELDS = frozenset({"at", "input_sha256", "verification"})


def _reconfirmed_errors(entries: Any, acceptance_round: Any, now: Optional[datetime], existing_stamps: frozenset) -> List[str]:
    """The shape of `acceptance.reconfirmed`: one entry per `reconfirm --verification`, each `{at, input_sha256, verification[, skipped]}`, the verification being non-empty green entries at the acceptance's own round."""
    if not isinstance(entries, list) or not entries:
        return ["Task acceptance reconfirmed must be a non-empty list of entries"]
    errors: List[str] = []
    for index, entry in enumerate(entries):
        label = f"Task acceptance reconfirmed entry {index}"
        if not isinstance(entry, dict) or set(entry) - {"skipped"} != RECONFIRMED_FIELDS:
            errors.append(f"{label} must use the exact field set at, input_sha256, verification and optionally skipped")
            continue
        if not _valid_time(entry.get("at")):
            errors.append(f"{label} requires a timezone-aware at")
        if not _valid_hash(entry.get("input_sha256")):
            errors.append(f"{label} input_sha256 must be a valid hash")
        items = entry.get("verification")
        if not isinstance(items, list) or not items:
            errors.append(f"{label} verification must be a non-empty list")
        else:
            for item in items:
                errors.extend(_validate_verification(item, acceptance_round if type(acceptance_round) is int else None, None, now, existing_stamps))
                if isinstance(item, dict) and _valid_time(entry.get("at")) and item.get("observed_at") != entry.get("at"):
                    errors.append(f"{label} verification must be stamped at the entry's own at, as reconfirm writes it")
                if isinstance(item, dict) and item.get("exit_code") != 0:
                    errors.append(f"{label} verification must be green; {item.get('command')} exited {item.get('exit_code')}")
        if "skipped" in entry:
            errors.extend(_skipped_errors(entry["skipped"], label))
    return errors


def _reconfirm_by_verification_errors(task: Dict[str, Any], old: Dict[str, Any], candidate: Dict[str, Any]) -> List[str]:
    """What the validator holds an `accepted -> accepted` task to when its acceptance moved by one appended `reconfirmed` entry and no verdict (a final run's `reconfirm --verification`): the shape `reconfirm` writes, and nothing else on the task changed. Whether the entry's fingerprint is the live scope's is `validate_external_state`'s."""
    task_id = task["id"]
    old_acc, new_acc = old["acceptance"], task["acceptance"]
    entry = new_acc["reconfirmed"][-1]
    errors: List[str] = []
    if old_acc.get("input_sha256") == new_acc.get("input_sha256"):
        errors.append(f"{task_id} re-confirmation must move input_sha256 to a different revision than it was accepted under")
    elif new_acc.get("input_sha256") != candidate.get("input", {}).get("sha256"):
        errors.append(f"{task_id} re-confirmation must move input_sha256 to the run's current input hash")
    if not isinstance(entry, dict):
        return errors
    if entry.get("input_sha256") != new_acc.get("input_sha256"):
        errors.append(f"{task_id} reconfirmed entry must name the input hash the acceptance now stands over")
    amendments = candidate.get("input", {}).get("amendments") or []
    latest_amendment = amendments[-1].get("at") if amendments and isinstance(amendments[-1], dict) else None
    items = [item for item in entry.get("verification") or [] if isinstance(item, dict)]
    if _valid_time(latest_amendment):
        stamps = [entry.get("at")] + [item.get("observed_at") for item in items]
        if any(not _valid_time(stamp) or datetime.fromisoformat(stamp) < datetime.fromisoformat(latest_amendment) for stamp in stamps):
            errors.append(f"{task_id} reconfirmed entry was run before the amendment it has to answer")
    commands = {item.get("command") for item in items}
    saved = [item.get("command") for item in old.get("latest_verification") or [] if isinstance(item, dict)]
    missing = [command for command in saved if command not in commands]
    if missing:
        errors.append(f"{task_id} reconfirmed entry must name every command of the task's latest_verification; missing: {', '.join(map(str, missing))}")
    skipped = entry.get("skipped")
    if isinstance(skipped, list):
        unknown = [item.get("entry") for item in skipped if isinstance(item, dict) and item.get("entry") not in task.get("verification_path", [])]
        if unknown:
            errors.append(f"{task_id} reconfirmed entry skips what the verification_path does not hold: {'; '.join(map(str, unknown))}")
    uncovered = _verification_gaps(task, commands, skipped)
    if uncovered:
        errors.append(f"{task_id} reconfirmed entry's commands and skipped records must cover every verification_path entry; not covered: {'; '.join(uncovered)}")
    changed = [key for key in ("verification_path", "title", "rationale") if task.get(key) != old.get(key)]
    if changed:
        errors.append(f"{task_id} re-confirmation by verification changes nothing else on the task; {', '.join(changed)} changed")
    if task.get("latest_verification") != old.get("latest_verification"):
        errors.append(f"{task_id} re-confirmation by verification leaves latest_verification as it was")
    if task.get("unresolved_findings") != old.get("unresolved_findings"):
        errors.append(f"{task_id} re-confirmation by verification changes no finding")
    return errors


def _verification_gaps(task: Dict[str, Any], commands: Iterable[str], skipped: Any) -> List[str]:
    """The `verification_path` entries of `task` that neither a command run nor a skipped record with a reason covers."""
    covered = set(commands)
    if isinstance(skipped, list):
        covered |= {item["entry"] for item in skipped if isinstance(item, dict) and isinstance(item.get("entry"), str)
                    and isinstance(item.get("reason"), str) and item["reason"].strip()}
    return [entry for entry in task.get("verification_path") or [] if entry not in covered]


def _initial_acceptance_errors(task: Dict[str, Any], candidate: Dict[str, Any]) -> List[str]:
    """What an accepted task on an initial checkpoint owes on a final run: no `submit` stands behind it to re-run, so its saved verification has to be green and cover the verification_path itself, as an accepting re-run does, and a task run takes no skipped records."""
    acceptance = task.get("acceptance")
    skipped = acceptance.get("skipped") if isinstance(acceptance, dict) else None
    if _review_mode(candidate) != "final":
        return [f"{task.get('id', '?')}: skipped records on an acceptance belong to a final run; this run's review is {_review_mode(candidate)}"] if skipped is not None else []
    items = [item for item in task.get("latest_verification") or [] if isinstance(item, dict)]
    errors: List[str] = []
    if not items or any(item.get("exit_code") != 0 for item in items):
        errors.append(f"{task.get('id', '?')}: on a final run an accepted task on the initial checkpoint needs a green verification")
    gaps = _verification_gaps(task, {item.get("command") for item in items}, skipped)
    if gaps:
        errors.append(f"{task.get('id', '?')}: on a final run an acceptance's commands and skipped records must cover every verification_path entry; not covered: {'; '.join(gaps)}")
    unknown = [record.get("entry") for record in skipped if isinstance(record, dict) and record.get("entry") not in (task.get("verification_path") or [])] if isinstance(skipped, list) else []
    if unknown:
        errors.append(f"{task.get('id', '?')}: an acceptance skips what the verification_path does not hold: {'; '.join(map(str, unknown))}")
    return errors


def _later_than_all(new_items: List[Dict[str, Any]], old_items: List[Dict[str, Any]]) -> bool:
    """Whether every entry of a re-run is stamped later than every entry of the verification it re-runs."""
    return bool(new_items) and all(_later_than(item.get("observed_at"), [old.get("observed_at") for old in old_items]) for item in new_items)


def _later_than(stamp: Any, others: Iterable[Any]) -> bool:
    """Whether `stamp` is later than every one of `others`, as instants."""
    try:
        moment = datetime.fromisoformat(stamp)
        return all(moment > datetime.fromisoformat(other) for other in others)
    except (TypeError, ValueError):
        return False


def _review_mode(state: Any) -> str:
    """The run's review mode: `final` or `task`. A state without the key reads as `task`, so every run and fixture from before the key keeps its meaning."""
    mode = state.get("review") if isinstance(state, dict) else None
    return mode if mode in REVIEW_MODES else "task"


def _validate_run_options(payload: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if "review" in payload and payload["review"] not in REVIEW_MODES:
        errors.append("`review` is present only as final or task")
    if "primed" in payload and payload["primed"] is not True:
        errors.append("`primed` is present only as true")
    if "max_rounds" in payload and (type(payload["max_rounds"]) is not int or payload["max_rounds"] < 1):
        errors.append("`max_rounds` must be a positive integer")
    if "executor" in payload and payload["executor"] != "lead":
        errors.append("`executor` is present only as lead")
    if "audit_by" in payload and payload["audit_by"] not in AUDIT_BY_VALUES:
        errors.append("`audit_by` is present only as parent")
    return errors


def validate_state(payload: Any, state_path: Path, inherited: frozenset = frozenset(),
                    now: Optional[datetime] = None, existing_stamps: frozenset = frozenset(),
                    existing_roles: frozenset = frozenset()) -> List[str]:
    del state_path
    if not isinstance(payload, dict):
        return ["State must be a JSON object"]
    errors: List[str] = []
    if payload.get("schema_version") != SCHEMA_VERSION:
        errors.append("State schema_version must be 1")
    if type(payload.get("revision")) is not int or payload["revision"] < 0:
        errors.append("State revision must be a non-negative integer")
    if payload.get("workflow") != "execute":
        errors.append("State workflow must be execute")
    if not isinstance(payload.get("run_id"), str) or not payload["run_id"]:
        errors.append("State requires a run_id")
    lifecycle = payload.get("lifecycle")
    if lifecycle in NONTERMINAL_LIFECYCLES:
        if not NONTERMINAL_FIELDS <= set(payload) <= NONTERMINAL_FIELDS | NONTERMINAL_OPTIONAL:
            errors.append(_field_set_error("Nonterminal state must use the exact resumable field set", payload, NONTERMINAL_FIELDS, NONTERMINAL_OPTIONAL))
            return errors
        errors.extend(_validate_run_options(payload))
        if "flow" in payload:
            errors.extend(_flow.validate_flow(payload["flow"]))
        if payload.get("phase") not in PHASES:
            errors.append("Nonterminal phase is invalid")
        if lifecycle == "blocked" and payload.get("phase") != "blocked":
            errors.append("Blocked lifecycle requires blocked phase")
        if lifecycle == "interrupted" and payload.get("phase") != "interrupted":
            errors.append("Interrupted lifecycle requires interrupted phase")
        if lifecycle == "active" and payload.get("phase") in {"blocked", "interrupted"}:
            errors.append("Active lifecycle cannot use blocked or interrupted phase")
        if not isinstance(payload.get("next_action"), str) or not payload["next_action"]:
            errors.append("Nonterminal state requires the exact next action")
        input_value = payload.get("input")
        if not isinstance(input_value, dict) or set(input_value) - INPUT_OPTIONAL != INPUT_FIELDS:
            errors.append(_field_set_error("Input must use the exact field set", input_value, INPUT_FIELDS, INPUT_OPTIONAL))
        else:
            errors.extend(_validate_amendments(input_value))
            if input_value.get("kind") not in {"plan", "brief"}:
                errors.append("Input kind must be plan or brief")
            if input_value.get("reference") is not None and not isinstance(input_value["reference"], str):
                errors.append("Input reference must be null or a path")
            if input_value.get("summary") is not None and not isinstance(input_value["summary"], str):
                errors.append("Input summary must be null or text")
            if not _valid_hash(input_value.get("sha256")):
                errors.append("Input requires a valid sha256")
            if input_value.get("kind") == "brief":
                if input_value.get("reference") is not None or not isinstance(input_value.get("summary"), str) or not input_value["summary"]:
                    errors.append("Brief input requires null reference and non-empty summary")
                elif _sha256_bytes(input_value["summary"].encode("utf-8")) != input_value.get("sha256"):
                    errors.append("Brief input sha256 must match the normalized summary")
            if input_value.get("kind") == "plan":
                if not isinstance(input_value.get("reference"), str) or not input_value["reference"] or input_value.get("summary") is not None:
                    errors.append("Plan input requires a reference and null summary")
        worktree = payload.get("worktree")
        current_fingerprint = ""
        if not isinstance(worktree, dict) or set(worktree) != WORKTREE_FIELDS:
            errors.append(_field_set_error("Worktree must use the exact field set", worktree, WORKTREE_FIELDS))
        else:
            for key in ("root", "git_common_dir"):
                if not isinstance(worktree.get(key), str) or not worktree[key]:
                    errors.append(f"Worktree requires non-empty {key}")
            errors.extend(_validate_fingerprint(worktree.get("baseline"), "Worktree baseline"))
            errors.extend(_validate_fingerprint(worktree.get("observed"), "Worktree observed"))
            if isinstance(worktree.get("observed"), dict):
                current_fingerprint = worktree["observed"].get("fingerprint", "")
        tasks = payload.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            errors.append("Nonterminal state requires at least one task")
            tasks = []
        primed = payload.get("primed") is True
        identifiers = []
        for task in tasks:
            errors.extend(_validate_task(task, current_fingerprint, inherited, now, primed, existing_stamps, existing_roles, _review_mode(payload)))
            if isinstance(task, dict):
                identifiers.append(task.get("id"))
                if "lead_citations" in task and payload.get("executor") != "lead":
                    errors.append(f"Task {task.get('id', '?')} carries lead_citations but the run was not started with --executor lead")
                if "delegated_because" in task and payload.get("executor") != "lead":
                    errors.append(f"Task {task.get('id', '?')} carries delegated_because but the run was not started with --executor lead")
                if "worktree_lane" in task and payload.get("executor") != "lead":
                    errors.append(f"Task {task.get('id', '?')} carries worktree_lane but the run was not started with --executor lead")
                if "worktree_lane" in task and "audit_by" in payload:
                    errors.append(f"Task {task.get('id', '?')} carries worktree_lane on a run holding audit_by: a lane's own run opens no lanes")
        if len(identifiers) != len(set(identifiers)):
            errors.append("Task ids must be unique")
        # At the round bound, a task still reviewing a `BLOCK` cannot open another correction round --
        # `validate_transition` refuses that below -- so the only way forward is to stop unapproved: the
        # run's own phase must read `blocked` (or `interrupted`, the other resting phase a live session
        # already leaves a run in without touching it), the same way an unmet decision or a failed
        # Evidence Gate already stops the run, so the lead's next action is to report the open findings
        # rather than silently sit on a task nothing can advance.
        max_rounds = payload.get("max_rounds")
        if type(max_rounds) is int and _review_mode(payload) == "task":
            for task in tasks:
                if (isinstance(task, dict) and task.get("status") == "reviewing"
                        and isinstance(task.get("round"), int) and task["round"] + 1 >= max_rounds
                        and _blocking(task.get("unresolved_findings")) and payload.get("phase") not in {"blocked", "interrupted"}):
                    errors.append(f"{task.get('id', '?')} is at --max-rounds {max_rounds}'s bound with an open BLOCK; checkpoint phase blocked and report the open findings")
        # The same stop for the final audit of a `final` run, where `--max-rounds` bounds the audit passes the run records as `blocked` instead of the rounds of a task: once the history holds that many, the run rests in `blocked` (or `interrupted`) and its exit is `abort`. The history only grows, so no later checkpoint can return the run to `task`.
        if type(max_rounds) is int and _review_mode(payload) == "final":
            held_blocked = [entry for entry in payload.get("final_audit_history") or [] if isinstance(entry, dict) and entry.get("outcome") == "blocked"]
            if len(held_blocked) >= max_rounds and payload.get("phase") not in {"blocked", "interrupted"}:
                errors.append(f"final audit blocked at --max-rounds {max_rounds}: {len(held_blocked)} blocked pass(es) are on record; checkpoint phase blocked and abort the run")
        # The active-scope collision rule (tasks written at once only where their scopes do not meet, and never ahead of an earlier task whose scope meets theirs) is checked in `validate_transition`, not here, and only against tasks a transition newly dispatches or reopens into a write-active status -- see the comment there. Checking it as a standing fact about a snapshot in isolation would strand a run whose already-active tasks predate the root-scope reading `_scopes_collide` now gives an empty-parts entry (`.`, `./`, `""`): `validate_state` runs on the predecessor of every transition, including `abort`, so a run in that shape could never be checkpointed again, not even to end it.
        if payload.get("current_task_id") is not None and payload.get("current_task_id") not in identifiers:
            errors.append("current_task_id must identify a task")
        if type(payload.get("current_round")) is not int or payload["current_round"] < 0:
            errors.append("current_round must be non-negative")
        latest_verification = payload.get("latest_verification")
        if not isinstance(latest_verification, list):
            errors.append("latest_verification must be a list")
            latest_verification = []
        else:
            for item in latest_verification:
                errors.extend(_validate_verification(item, expected_fingerprint=current_fingerprint, now=now, existing_stamps=existing_stamps))
        final_audit = payload.get("final_audit")
        if not isinstance(final_audit, list):
            errors.append("final_audit must be a list")
            final_audit = []
        else:
            for verdict in final_audit:
                errors.extend(_validate_verdict(verdict, "whole-change", payload.get("current_round", -1), current_fingerprint, now=now, existing_stamps=existing_stamps, existing_roles=existing_roles))
        if payload.get("phase") == "regression_verifying" and latest_verification:
            if any(item.get("exit_code") != 0 for item in latest_verification if isinstance(item, dict)):
                errors.append("Regression verification evidence must pass")
        errors.extend(_validate_findings(payload.get("unresolved_findings"), inherited=inherited if payload.get("phase") != "final_audit" else frozenset(), existing_roles=existing_roles))
        if payload.get("phase") == "final_audit" and _blocking(payload.get("unresolved_findings")):
            errors.append("Final audit cannot retain a blocking finding")
        if "final_audit_history" in payload:
            errors.extend(_validate_final_audit_history(payload["final_audit_history"], now, existing_stamps, existing_roles))
    elif lifecycle == "completed":
        if not COMPLETED_FIELDS <= set(payload) <= COMPLETED_FIELDS | COMPLETED_OPTIONAL:
            errors.append(_field_set_error("Completed receipt must use the exact compact field set", payload, COMPLETED_FIELDS, COMPLETED_OPTIONAL))
            return errors
        errors.extend(_validate_run_options(payload))
        if "final_audit_history" in payload:
            errors.extend(_validate_final_audit_history(payload["final_audit_history"], now, existing_stamps, existing_roles))
        if "flow" in payload:
            errors.extend(_flow.validate_flow(payload["flow"]))
        if not _valid_time(payload.get("completed_at")):
            errors.append("Completed receipt requires timezone-aware completed_at")
        compact_input = payload.get("input")
        if not isinstance(compact_input, dict) or set(compact_input) - INPUT_OPTIONAL != COMPLETED_INPUT_FIELDS:
            errors.append("Completed input must use the exact compact field set")
        elif not _valid_hash(compact_input.get("sha256")):
            errors.append("Completed input requires a valid sha256")
        compact_worktree = payload.get("worktree")
        fingerprint = ""
        if not isinstance(compact_worktree, dict) or set(compact_worktree) != COMPLETED_WORKTREE_FIELDS:
            errors.append("Completed worktree must use the exact compact field set")
        else:
            fingerprint = compact_worktree.get("final_fingerprint", "")
            if not _valid_hash(fingerprint):
                errors.append("Completed worktree requires a final fingerprint")
        accepted_tasks = payload.get("accepted_tasks")
        if not isinstance(accepted_tasks, list) or not accepted_tasks:
            errors.append("Completed receipt requires accepted task summaries")
        else:
            accepted_ids = []
            for task in accepted_tasks:
                if not isinstance(task, dict) or set(task) - ACCEPTED_TASK_OPTIONAL != ACCEPTED_TASK_FIELDS:
                    errors.append("Accepted task summary must use the exact compact field set")
                    continue
                accepted_ids.append(task.get("id"))
                for key in ACCEPTED_TASK_FIELDS - {"carried_findings"}:
                    if not isinstance(task.get(key), str) or not task[key].strip():
                        errors.append(f"Accepted task summary requires non-empty {key}")
                errors.extend(_validate_findings(task.get("carried_findings"), task.get("completion_condition"), existing_roles=existing_roles))
                if task.get("fixed_findings") is not None:
                    errors.extend(_validate_findings(task.get("fixed_findings"), task.get("completion_condition"), existing_roles=existing_roles))
                if "skipped" in task:
                    errors.extend(_skipped_errors(task["skipped"], f"Accepted task summary {task.get('id', '?')}"))
                if "lead_citations" in task:
                    errors.extend(_lead_citations_shape_errors(task["lead_citations"], f"Accepted task summary {task.get('id', '?')}"))
                    if payload.get("executor") != "lead":
                        errors.append(f"Accepted task summary {task.get('id', '?')} carries lead_citations but the run was not started with --executor lead")
                if "delegated_because" in task:
                    if not isinstance(task["delegated_because"], str) or not task["delegated_because"].strip():
                        errors.append(f"Accepted task summary {task.get('id', '?')} delegated_because must be a non-empty string")
                    if payload.get("executor") != "lead":
                        errors.append(f"Accepted task summary {task.get('id', '?')} carries delegated_because but the run was not started with --executor lead")
                if "worktree_lane" in task:
                    errors.extend(_wl_shape_errors(task["worktree_lane"], f"Accepted task summary {task.get('id', '?')}"))
                    if payload.get("executor") != "lead":
                        errors.append(f"Accepted task summary {task.get('id', '?')} carries worktree_lane but the run was not started with --executor lead")
                if _blocking(task.get("carried_findings")):
                    errors.append("Accepted task summary cannot carry a blocking finding")
            if len(accepted_ids) != len(set(accepted_ids)):
                errors.append("Accepted task summary ids must be unique")
        if "withdrawn_tasks" in payload:
            withdrawn_tasks = payload.get("withdrawn_tasks")
            if not isinstance(withdrawn_tasks, list) or not withdrawn_tasks:
                errors.append("Completed withdrawn_tasks must be a non-empty list when present")
            else:
                withdrawn_ids = []
                for task in withdrawn_tasks:
                    if not isinstance(task, dict) or set(task) != WITHDRAWN_TASK_FIELDS:
                        errors.append("Withdrawn task summary must use the exact compact field set")
                        continue
                    withdrawn_ids.append(task.get("id"))
                    for key in WITHDRAWN_TASK_FIELDS:
                        if not isinstance(task.get(key), str) or not task[key].strip():
                            errors.append(f"Withdrawn task summary requires non-empty {key}")
                    if task.get("from") not in WITHDRAWN_FROM_VALUES:
                        errors.append(f"Withdrawn task summary from must be one of {', '.join(sorted(WITHDRAWN_FROM_VALUES))}")
                if len(withdrawn_ids) != len(set(withdrawn_ids)):
                    errors.append("Withdrawn task summary ids must be unique")
        final_verification = payload.get("final_verification")
        if not isinstance(final_verification, list) or not final_verification:
            errors.append("Completed receipt requires final verification")
        else:
            for item in final_verification:
                errors.extend(_validate_verification(item, expected_fingerprint=fingerprint, now=now, existing_stamps=existing_stamps))
            if any(not isinstance(item, dict) or item.get("exit_code") != 0 for item in final_verification):
                errors.append("Completed receipt requires passing final verification")
        errors.extend(_validate_findings(payload.get("carried_findings"), existing_roles=existing_roles))
        if _blocking(payload.get("carried_findings")):
            errors.append("Completed receipt cannot carry a blocking finding")
        # The same reason-for-carrying rule a task's acceptance owes, and completion owes the run-level list it freezes here: a receipt is what the next reader inherits, so an above-minor finding sitting in it with no stated reason is the exact silence `carried_because` exists to end, whether the receipt came from a live completion or was hand-authored directly.
        if _uncaptioned_carry(payload.get("carried_findings")):
            errors.append("Completed receipt carrying an important or critical finding must record carried_because")
        waiver = payload.get("audit_waiver")
        if "audit_waiver" in payload:
            errors.extend(_audit_waiver_errors(waiver))
        final_audit = payload.get("final_audit")
        if not isinstance(final_audit, list):
            errors.append("Completed receipt requires final audit PASS or coherent REVISE facts")
        elif not final_audit:
            # An empty final audit is the one shape only a waiver explains, or a run whose audit is its parent's (`audit_by`); a receipt with neither must carry the audit.
            if "audit_waiver" not in payload and "audit_by" not in payload:
                errors.append("Completed receipt requires final audit PASS or coherent REVISE facts")
        else:
            for verdict in final_audit:
                round_number = verdict.get("round", -1) if isinstance(verdict, dict) else -1
                errors.extend(_validate_verdict(verdict, "whole-change", round_number, fingerprint, now=now, existing_stamps=existing_stamps, existing_roles=existing_roles))
                if isinstance(verdict, dict) and not (
                    verdict.get("verdict") in {"PASS", "REVISE"} and verdict.get("fresh") is True and verdict.get("independent") is True
                ):
                    errors.append("Final audit requires fresh independent PASS or coherent REVISE verdicts")
            # A final-audit REVISE is held to the same coherence `_verdict_coherence` already gives an acceptance verdict, read here against the receipt's own run-level list rather than a task's: `PASS` stands only where none of that role's findings are in `carried_findings`, `REVISE` only where at least one is and none of them blocks. `BLOCK` can never pass this either way, because a blocking finding can never reach `carried_findings` in the first place -- `_blocking` above already refuses that.
            errors.extend(_verdict_coherence(final_audit, payload.get("carried_findings")))
    elif lifecycle == "aborted":
        if not ABORTED_FIELDS <= set(payload) <= ABORTED_FIELDS | ABORTED_OPTIONAL:
            errors.append(_field_set_error("Aborted receipt must use the exact compact field set", payload, ABORTED_FIELDS, ABORTED_OPTIONAL))
            return errors
        errors.extend(_validate_run_options(payload))
        if "flow" in payload:
            errors.extend(_flow.validate_flow(payload["flow"]))
        if not _valid_time(payload.get("aborted_at")):
            errors.append("Aborted receipt requires timezone-aware aborted_at")
        for key in ("worktree_root", "reason"):
            if not isinstance(payload.get(key), str) or not payload[key]:
                errors.append(f"Aborted receipt requires non-empty {key}")
        if "input_reference" in payload and (not isinstance(payload["input_reference"], str) or not payload["input_reference"]):
            errors.append("Aborted receipt input_reference must be a non-empty string")
        if "lanes" in payload:
            errors.extend(_aborted_lanes_errors(payload["lanes"]))
    else:
        errors.append("State lifecycle is invalid")
    return errors


def _aborted_lanes_errors(value: Any) -> List[str]:
    """The shape of an aborted receipt's `lanes`: one `{task_id, worktree, branch, handle}` per launched lane the run left, with its `stopped` record when it had one."""
    if not isinstance(value, list) or not value:
        return ["Aborted receipt lanes is present only as a non-empty list"]
    errors: List[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict) or not LANE_ABORTED_FIELDS <= set(item) <= LANE_ABORTED_FIELDS | LANE_ABORTED_OPTIONAL:
            errors.append(f"Aborted receipt lanes[{index}] must carry {', '.join(sorted(LANE_ABORTED_FIELDS))} and optionally stopped")
            continue
        for key in LANE_ABORTED_FIELDS:
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"Aborted receipt lanes[{index}] requires non-empty {key}")
        if "stopped" in item:
            stopped = item["stopped"]
            if not isinstance(stopped, dict) or not LANE_STOPPED_FIELDS <= set(stopped) <= LANE_STOPPED_FIELDS | LANE_STOPPED_OPTIONAL:
                errors.append(f"Aborted receipt lanes[{index}] stopped must be the stop record of the lane")
    return errors


def _abort_lanes(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Every launched lane of the run that was not discarded, as the aborted receipt lists it, so a cancelled parent leaves its children and their unmerged work findable. A lane whose stop recorded `--discard` is left out: nothing of it was to be kept."""
    found: List[Dict[str, Any]] = []
    for task in state.get("tasks") or []:
        if not _wl_launched(task):
            continue
        lane = task["worktree_lane"]
        stopped = lane.get("stopped")
        if isinstance(stopped, dict) and stopped.get("discard") is True:
            continue
        entry: Dict[str, Any] = {"task_id": task["id"], "worktree": lane["worktree"], "branch": lane["branch"], "handle": lane["handle"]}
        if isinstance(stopped, dict):
            entry["stopped"] = copy.deepcopy(stopped)
        found.append(entry)
    return found


def _audit_waiver_errors(waiver: Any) -> List[str]:
    """The shape of a receipt's `audit_waiver`: exactly `reason` and `waived`, a non-blank reason, and a non-empty, duplicate-free `waived` naming only `AUDIT_WAIVER_RULES` in their own order."""
    if not isinstance(waiver, dict) or set(waiver) != AUDIT_WAIVER_FIELDS:
        return ["Completed audit_waiver must use the exact field set reason and waived"]
    errors: List[str] = []
    if not isinstance(waiver.get("reason"), str) or not waiver["reason"].strip():
        errors.append("Completed audit_waiver requires a non-empty reason")
    names = [name for name, _ in AUDIT_WAIVER_RULES]
    waived = waiver.get("waived")
    if not isinstance(waived, list) or not waived or any(not isinstance(item, str) for item in waived):
        errors.append("Completed audit_waiver requires a non-empty waived list of rule names")
    elif waived != [name for name in names if name in waived] or len(waived) != len(set(waived)):
        errors.append(f"Completed audit_waiver waived must be a duplicate-free subset of {', '.join(names)}, in that order")
    return errors


def _failing_audit_rules(previous: Dict[str, Any], final_fingerprint: Any) -> List[str]:
    """The names, in `AUDIT_WAIVER_RULES` order, of the final-audit rules the saved state fails against `final_fingerprint`: the same two conditions `validate_transition` refuses on, kept in one place so the refusal and the waiver cannot disagree."""
    failing: List[str] = []
    if previous.get("phase") != "final_audit":
        failing.append("final_audit_phase")
    previous_audit = previous.get("final_audit", [])
    # A run whose final audit is its parent's holds no verdicts of its own, so only the phase rule binds it.
    if "audit_by" not in previous and (not previous_audit or any(
        not isinstance(item, dict) or item.get("verdict") not in {"PASS", "REVISE"}
        or item.get("fresh") is not True or item.get("independent") is not True
        or item.get("worktree_fingerprint") != final_fingerprint
        for item in previous_audit
    )):
        failing.append("final_audit_verdict")
    return failing


def _findings_of(findings: Any, wanted) -> List[Any]:
    """The order-preserving sublist of dict findings whose normalized role satisfies `wanted`."""
    if not isinstance(findings, list):
        return []
    return [f for f in findings if isinstance(f, dict) and wanted(_normalize_role(f.get("reviewer_role")))]


def _carried_because_only(old: Any, new: Any) -> bool:
    """`new` is `old` with `carried_because` added or reworded to non-empty text, and nothing else different."""
    if not isinstance(old, dict) or not isinstance(new, dict):
        return False
    reason = new.get("carried_because")
    if not isinstance(reason, str) or not reason.strip():
        return False
    return {k: v for k, v in old.items() if k != "carried_because"} == {k: v for k, v in new.items() if k != "carried_because"}


def _unchanged_acceptance_findings_errors(task_id: Any, old_findings: Any, new_findings: Any, appended_rationales: List[str]) -> List[str]:
    """The findings of an accepted task whose acceptance a checkpoint leaves alone: the predecessor's, in order, except that a finding may gain or reword its `carried_because` (P1) and may be removed when a task appended in the same checkpoint has a rationale containing its claim (P2). With the acceptance unchanged, nothing else keeps a finding on the task: only the coherence of its role's verdicts does, and a role with no verdict, or one whose `REVISE` is also anchored by a `fixed` finding, could otherwise have it dropped, rewritten or relabelled here."""
    old_list = old_findings if isinstance(old_findings, list) else []
    new_list = new_findings if isinstance(new_findings, list) else []
    position = 0
    for old in old_list:
        if position < len(new_list) and (new_list[position] == old or _carried_because_only(old, new_list[position])):
            position += 1
            continue
        claim = _normalized(old.get("claim")) if isinstance(old, dict) else ""
        if claim and any(claim in _normalized(rationale) for rationale in appended_rationales):
            continue
        return [f"{task_id} is accepted, and its findings change only by a re-confirmation REVISE of their role, a carried_because, or promotion to a task appended in the same checkpoint"]
    if position != len(new_list):
        return [f"{task_id} is accepted, and its findings change only by a re-confirmation REVISE of their role, a carried_because, or promotion to a task appended in the same checkpoint"]
    return []


def validate_transition(previous: Optional[Dict[str, Any]], candidate: Dict[str, Any],
                         now: Optional[datetime] = None, existing_stamps: Optional[frozenset] = None,
                         existing_roles: Optional[frozenset] = None) -> List[str]:
    inherited = _legacy_findings(previous) if previous is not None else frozenset()
    if existing_stamps is None:
        existing_stamps = _existing_stamps(previous) if previous is not None else frozenset()
    if existing_roles is None:
        existing_roles = _existing_roles(previous) if previous is not None else frozenset()
    errors = validate_state(candidate, Path("state.json"), inherited, now, existing_stamps, existing_roles)
    if previous is None:
        if candidate.get("revision") != 0:
            errors.append("Initial state revision must be zero")
        if candidate.get("lifecycle") not in NONTERMINAL_LIFECYCLES:
            errors.append("Initial checkpoint must be nonterminal")
        # There is no predecessor for the per-task loop below to read, so nothing there ever runs against an initial checkpoint; a hand-authored one could otherwise declare a task already `implementing` with a forged seal, or already `parked` from a write-active status that never happened, since neither `dispatch` nor a restored scope can have occurred before the first checkpoint exists. So here, directly: no task may carry `dispatch_scope_fingerprint`, and a `parked` task's `parked.from` must equal `pending`.
        for task in candidate.get("tasks", []) if isinstance(candidate.get("tasks"), list) else []:
            if not isinstance(task, dict):
                continue
            task_id = task.get("id", "?")
            if task.get("dispatch_scope_fingerprint") is not None:
                errors.append(f"{task_id} cannot carry a seal on the initial checkpoint; nothing has dispatched it yet")
            if task.get("status") == "withdrawn":
                errors.append(f"{task_id} cannot begin withdrawn; a task is withdrawn from a ledger that already holds it")
            # A task declared accepted on the initial checkpoint is a first acceptance no transition rule below ever reads, so the one rule supersession depends on is applied to it here.
            if task.get("status") == "accepted":
                errors.extend(_one_verdict_per_role_errors(task_id, task.get("acceptance")))
                errors.extend(_initial_acceptance_errors(task, candidate))
            # A first checkpoint that declares a task already `reviewing` moves it there as much as a later one does, so it owes the same verification; otherwise it is a way past the rule that no checkpoint after it has.
            if task.get("status") == "reviewing":
                initial_observed = (candidate.get("worktree") or {}).get("observed") if isinstance(candidate.get("worktree"), dict) else None
                errors.extend(_review_entry_errors(task, initial_observed.get("fingerprint") if isinstance(initial_observed, dict) else None))
            if task.get("status") == "parked":
                parked_info = task.get("parked")
                from_status = parked_info.get("from") if isinstance(parked_info, dict) else None
                if from_status != "pending":
                    errors.append(f"{task_id} cannot park from {from_status} on the initial checkpoint; nothing has dispatched it yet")
        # Every write-active task on an initial checkpoint is, by construction, one this very checkpoint is what dispatches it -- there is no predecessor for any of them to have been write-active in already -- so the active-scope collision rule applies to every one of them here, the same as it applies to a later transition that newly dispatches a task (see the comment below).
        initial_active_ids = [task["id"] for task in candidate.get("tasks", [])
                               if isinstance(task, dict) and "id" in task and task.get("status") in WRITE_ACTIVE_STATUSES]
        initial_ids = [task.get("id") for task in candidate.get("tasks", []) if isinstance(task, dict)]
        if initial_active_ids and len(initial_ids) == len(set(initial_ids)):
            for collision in _scope_collisions(candidate.get("tasks", []), initial_active_ids):
                left, right = collision["tasks"]
                errors.append(f"{left} and {right} cannot both be under way: their scopes meet at {', '.join(collision['paths'])}")
        return errors
    # The predecessor was already checkpointed once; re-validating it against this later checkpoint's
    # clock would refuse a stamp that only ever needed to satisfy the clock it was written under, and an
    # old future stamp already on disk -- from before this rule existed, or from a bypass -- would wedge
    # every later checkpoint of the run, `abort` included, forever rather than just failing once.
    # The role-membership check is not skipped here the way the future-time check is: `existing_roles`
    # was derived from this very `previous`, so every role it already carries is trivially a member and
    # passes on that basis, while `validate_state` still catches anything else wrong with it. A role
    # already accepted onto the predecessor is never re-litigated against a manifest that may have moved
    # on since, the same way an old future stamp is never re-litigated against a later clock.
    previous_errors = validate_state(previous, Path("state.json"), inherited, existing_stamps=_existing_stamps(previous), existing_roles=existing_roles)
    if candidate.get("lifecycle") == "completed" and _blocking(previous.get("unresolved_findings")):
        errors.append("Completion cannot retain a blocking finding")
    # The acceptance-level rule that an important or critical carry owes `carried_because` applies here too: the run-level `unresolved_findings` this checkpoint is about to freeze into the receipt's `carried_findings` is exactly the list an above-minor carry's cost-control reason is about, and the final audit's own stopping rule now ends every long audit by carrying findings at this level, which is what makes a stated reason here load-bearing rather than optional.
    if candidate.get("lifecycle") == "completed" and _uncaptioned_carry(previous.get("unresolved_findings")):
        errors.append("Completion carrying an important or critical run-level finding must record carried_because, fix it before completion, or promote it to a task")
    if previous_errors:
        return [f"Previous state is invalid: {error}" for error in previous_errors] + errors
    for key in ("schema_version", "workflow", "run_id"):
        if previous.get(key) != candidate.get(key):
            errors.append(f"Transition cannot change {key}")
    if candidate.get("revision") != previous.get("revision", -1) + 1:
        errors.append("Candidate revision does not match the current predecessor")
    if previous.get("lifecycle") in TERMINAL_LIFECYCLES:
        errors.append("Terminal state cannot transition")
        return errors
    if previous.get("flow") != candidate.get("flow"):
        errors.append("Transition cannot change flow")
    if previous.get("review") != candidate.get("review"):
        errors.append("Transition cannot change review")
    if candidate.get("lifecycle") == "aborted":
        # The receipt of a run holding `audit_by` names the input it ran on, since nothing else of the input survives an abort; no other receipt carries the key.
        expected_reference = (previous.get("input") or {}).get("reference") if "audit_by" in previous else None
        if candidate.get("input_reference") != expected_reference:
            errors.append("Aborted receipt must carry input_reference as the input's reference when the run held audit_by, and only then")
        if (candidate.get("lanes") or []) != _abort_lanes(previous) or ("lanes" in candidate) != bool(_abort_lanes(previous)):
            errors.append("Aborted receipt must list every launched lane the run left that was not discarded, with its stop record, and only when there are some")
    if candidate.get("lifecycle") in NONTERMINAL_LIFECYCLES:
        input_changed = previous.get("input") != candidate.get("input")
        if input_changed:
            errors.extend(_amendment_transition_errors(previous.get("input"), candidate.get("input")))
        # Fixed at `start`, for the life of the run: there is no round-opening command here to hook a raise onto the way `ralplan open --max-rounds` does, and `amend` moves only the input, so a run that needs a higher bound is aborted and a new run started.
        for key in ("primed", "max_rounds", "executor", "audit_by"):
            if previous.get(key) != candidate.get(key):
                errors.append(f"Transition cannot change {key}")
        if previous.get("worktree", {}).get("root") != candidate.get("worktree", {}).get("root"):
            errors.append("Transition cannot change canonical worktree")
        previous_phase = previous.get("phase")
        candidate_phase = candidate.get("phase")
        if candidate_phase not in PHASE_TRANSITIONS.get(previous_phase, frozenset()):
            errors.append(f"Phase transition {previous_phase} -> {candidate_phase} is not allowed")
        previous_task_list = previous.get("tasks", [])
        candidate_task_list = candidate.get("tasks", [])
        previous_ids = [task.get("id") for task in previous_task_list if isinstance(task, dict)]
        candidate_ids = [task.get("id") for task in candidate_task_list if isinstance(task, dict)]
        if candidate_ids[:len(previous_ids)] != previous_ids:
            errors.append("Existing tasks cannot be removed or reordered")
        for appended in candidate_task_list[len(previous_ids):]:
            if not isinstance(appended, dict) or appended.get("status") != "pending" or appended.get("round") != 0:
                errors.append("Newly appended tasks must begin pending at round zero")
        previous_tasks = {task["id"]: task for task in previous_task_list if isinstance(task, dict) and "id" in task}
        # An acceptance that newly lands this checkpoint reads "the run's current input hash" from this
        # very candidate; amending the input in the same breath leaves that phrase ambiguous -- current
        # before the move, or after it -- so the two are refused together rather than resolved by guessing.
        if input_changed and any(
            isinstance(task, dict) and task.get("id") in previous_tasks
            and previous_tasks[task["id"]].get("status") != "accepted" and task.get("status") == "accepted"
            for task in candidate_task_list
        ):
            errors.append("A checkpoint cannot both move the input and newly accept a task; accept first, or amend on its own checkpoint")
        newly_active_ids = []
        for task in candidate.get("tasks", []):
            if not isinstance(task, dict) or task.get("id") not in previous_tasks:
                continue
            old = previous_tasks[task["id"]]
            old_status = old.get("status")
            new_status = task.get("status")
            if new_status not in TASK_TRANSITIONS.get(old_status, frozenset()):
                errors.append(f"Task status transition {old_status} -> {new_status} is not allowed")
            if new_status == "reviewing" and old_status != "reviewing":
                errors.extend(_review_entry_errors(task, candidate.get("worktree", {}).get("observed", {}).get("fingerprint")))
            if new_status in WRITE_ACTIVE_STATUSES and old_status not in WRITE_ACTIVE_STATUSES:
                newly_active_ids.append(task["id"])
            old_round = old.get("round", 0)
            new_round = task.get("round", 0)
            entering_correction = new_status == "correcting" and old_status != "correcting"
            initial_dispatch = old_status == "pending" and new_status == "implementing"
            allowed_rounds = {old_round, old_round + 1} if initial_dispatch else ({old_round + 1} if entering_correction else {old_round})
            if new_round not in allowed_rounds:
                errors.append("Task round does not match its status transition")
            if entering_correction:
                if task.get("acceptance") is not None:
                    errors.append("Correction must clear previous acceptance")
                if task.get("latest_verification"):
                    errors.append("Correction must clear previous verification")
                # At most `max_rounds` rounds per task, counting the first attempt (round 0) as one of
                # them: a further correction is refused once it would need round `max_rounds` or later.
                # Nothing is accepted by running out of rounds -- the run stops instead, at the invariant
                # above requiring `blocked` once a task is stuck here with a `BLOCK` still open.
                if type(candidate.get("max_rounds")) is int and _review_mode(candidate) == "task" and new_round >= candidate["max_rounds"]:
                    errors.append(f"{task['id']} cannot open round {new_round}: --max-rounds {candidate['max_rounds']} allows at most {candidate['max_rounds']} round(s) per task; checkpoint phase blocked and report the open findings instead")
            if old.get("scope") != task.get("scope") or old.get("completion_condition") != task.get("completion_condition"):
                errors.append("Existing task scope and completion condition cannot change during execution")
            if _review_mode(candidate) == "final":
                # The coverage rule measures a re-run against the task's verification_path, so a path rewritten after the task left `pending` would let the lead shrink what the re-run has to cover; the reconfirm route holds it fixed the same way.
                dispatched = old_status != "pending" or old.get("round", 0) > 0 or bool(old.get("latest_verification")) or bool(old.get("blocking_roles"))
                if dispatched and not set(old.get("verification_path") or []) <= set(task.get("verification_path") or []):
                    errors.append(f"{task['id']}: On a final run a task's verification_path can only gain entries once the task has been dispatched; dropped: {', '.join(map(str, sorted(set(old.get('verification_path') or []) - set(task.get('verification_path') or []))))}")
                # The saved set is what the accepting re-run is measured against, so it cannot move while the task is reviewed: `submit` writes it on the way into `reviewing` and the accepting re-run on the way out.
                if old_status == "reviewing" and new_status == "reviewing" and old.get("latest_verification") != task.get("latest_verification"):
                    errors.append(f"{task['id']}: On a final run a reviewing task's latest_verification cannot change; submit and the accepting re-run write it")
                if new_status == "accepted" and old_status != "accepted":
                    new_acceptance = task.get("acceptance")
                    skipped_records = new_acceptance.get("skipped") if isinstance(new_acceptance, dict) else None
                    new_items = [item for item in task.get("latest_verification") or [] if isinstance(item, dict)]
                    new_commands = {item.get("command") for item in new_items}
                    # Round 0 of the lead's own task takes `submit`'s run as the re-run, so only the later-stamp test is waived there: the entries still have to be green and name every submitted command.
                    old_items = [item for item in old.get("latest_verification") or [] if isinstance(item, dict)]
                    if any(item.get("exit_code") != 0 for item in new_items):
                        errors.append(f"{task['id']}: on a final run an acceptance needs the lead's re-run, and every entry of it must be green")
                    if not _lead_produced_round(previous, old) and not _later_than_all(new_items, old_items):
                        errors.append(f"{task['id']}: on a final run an acceptance needs the lead's re-run, re-stamped after the verification submit recorded; its entries are not later than that")
                    dropped_commands = sorted(item.get("command") for item in old_items if item.get("command") not in new_commands)
                    if dropped_commands:
                        errors.append(f"{task['id']}: on a final run the accepting re-run must name every submitted command; missing: {', '.join(map(str, dropped_commands))}")
                    uncovered = _verification_gaps(task, new_commands, skipped_records)
                    if uncovered:
                        errors.append(f"{task['id']}: on a final run an acceptance's commands and skipped records must cover every verification_path entry; not covered: {'; '.join(uncovered)}")
                    unknown_skips = [record.get("entry") for record in skipped_records if isinstance(record, dict) and record.get("entry") not in (task.get("verification_path") or [])] if isinstance(skipped_records, list) else []
                    if unknown_skips:
                        errors.append(f"{task['id']}: an acceptance skips what the verification_path does not hold: {'; '.join(map(str, unknown_skips))}")
            elif new_status == "accepted" and isinstance(task.get("acceptance"), dict) and "skipped" in task["acceptance"]:
                errors.append(f"{task['id']}: skipped records on an acceptance belong to a final run; this run's review is {_review_mode(candidate)}")
            if new_status == "accepted" and old_status != "accepted" and isinstance(task.get("acceptance"), dict) and "reconfirmed" in task["acceptance"]:
                errors.append(f"{task['id']} acceptance cannot carry reconfirmed at its first acceptance; only reconfirm writes it")
            if new_status == "accepted" and old_status != "accepted":
                scoped = task.get("scope_fingerprint")
                expected = scoped.get("fingerprint") if isinstance(scoped, dict) else None
                if expected is not None and isinstance(task.get("acceptance"), dict) and task["acceptance"].get("worktree_fingerprint") != expected:
                    errors.append(f"{task['id']} acceptance must match its scope fingerprint at this checkpoint; the scope moved after review")
                # A fresh acceptance's `input_sha256` -- absent or `"auto"` -- is filled with the run's
                # current input hash by `_autofill` before this ever runs, so a literal value reaching
                # here that still disagrees with it was written by hand: a task cannot claim to have
                # accepted under a revision that was never the run's current one.
                new_acceptance = task.get("acceptance")
                if isinstance(new_acceptance, dict):
                    claimed_hash = new_acceptance.get("input_sha256")
                    if claimed_hash is not None and claimed_hash != candidate.get("input", {}).get("sha256"):
                        errors.append(f"{task['id']} acceptance's input_sha256 must be the run's current input hash on a fresh acceptance")
                    # `_validate_task` lets a reviewer bound to the acceptance's own fingerprint sit apart
                    # from the "one shared fingerprint" rule, because a re-confirmation verdict is exactly
                    # that shape -- but nothing has been appended yet at a *first* acceptance: every
                    # reviewer here is from the same original round, so all of them, without exception,
                    # must share the one fingerprint that round actually read.
                    first_reviewers = new_acceptance.get("reviewers")
                    if isinstance(first_reviewers, list):
                        first_fingerprints = {r.get("worktree_fingerprint") for r in first_reviewers if isinstance(r, dict)}
                        if len(first_fingerprints) > 1:
                            errors.append(f"{task['id']} acceptance reviewers must all have read one fingerprint at a first acceptance")
                    errors.extend(_one_verdict_per_role_errors(task["id"], new_acceptance))
            elif new_status == "accepted" and old_status == "accepted" and old.get("acceptance") != task.get("acceptance"):
                # An amendment moves the run's input without touching an already-accepted task, so its
                # acceptance still names the revision it was made under. The only route back to a current
                # one is a re-confirmation lane: fresh and independent, judging the task against the
                # amended plan, its verdict appended to the reviewers already on record rather than
                # replacing them, with the round and the code it accepted left exactly as they were --
                # only the revision moves. Everything else about an accepted task's facts is frozen.
                old_acc = old.get("acceptance") if isinstance(old.get("acceptance"), dict) else {}
                new_acc = task.get("acceptance") if isinstance(task.get("acceptance"), dict) else {}
                old_reviewers = old_acc.get("reviewers") if isinstance(old_acc.get("reviewers"), list) else []
                new_reviewers = new_acc.get("reviewers") if isinstance(new_acc.get("reviewers"), list) else []
                same_facts = (
                    new_acc.get("round") == old_acc.get("round")
                    and new_acc.get("worktree_fingerprint") == old_acc.get("worktree_fingerprint")
                    and new_acc.get("fixed") == old_acc.get("fixed")
                    and new_acc.get("skipped") == old_acc.get("skipped")
                )
                is_confirmation = (
                    same_facts
                    and new_acc.get("reconfirmed") == old_acc.get("reconfirmed")
                    and len(new_reviewers) == len(old_reviewers) + 1
                    and new_reviewers[:len(old_reviewers)] == old_reviewers
                )
                old_entries = old_acc.get("reconfirmed") if isinstance(old_acc.get("reconfirmed"), list) else []
                new_entries = new_acc.get("reconfirmed") if isinstance(new_acc.get("reconfirmed"), list) else []
                # On a final run the revision also moves by the lead's re-run, one appended `reconfirmed` entry and no verdict.
                is_verification_confirmation = (
                    _review_mode(candidate) == "final"
                    and same_facts
                    and new_reviewers == old_reviewers
                    and len(new_entries) == len(old_entries) + 1
                    and new_entries[:len(old_entries)] == old_entries
                )
                if is_verification_confirmation:
                    errors.extend(_reconfirm_by_verification_errors(task, old, candidate))
                elif not is_confirmation:
                    errors.append(f"{task['id']} acceptance can only change by a re-confirmation lane appending one fresh independent verdict and moving input_sha256 to the run's current input hash"
                                  + (", or on a final run by a reconfirm --verification entry" if _review_mode(candidate) == "final" else ""))
                else:
                    added = new_reviewers[-1]
                    if old_acc.get("input_sha256") == new_acc.get("input_sha256"):
                        errors.append(f"{task['id']} re-confirmation must move input_sha256 to a different revision than it was accepted under")
                    elif new_acc.get("input_sha256") != candidate.get("input", {}).get("sha256"):
                        errors.append(f"{task['id']} re-confirmation must move input_sha256 to the run's current input hash")
                    if not isinstance(added, dict) or added.get("fresh") is not True or added.get("independent") is not True:
                        errors.append(f"{task['id']} re-confirmation verdict must be fresh and independent")
                    # It has to be a judgement of the amended plan, so neither a copy of a verdict already on record nor one stamped before the amendment it answers can stand in for the lane.
                    if isinstance(added, dict) and _canonical(added) in _existing_stamps(previous):
                        errors.append(f"{task['id']} re-confirmation verdict must be a new review, not a copy of one already on record")
                    amendments = candidate.get("input", {}).get("amendments") or []
                    latest_amendment = amendments[-1].get("at") if amendments and isinstance(amendments[-1], dict) else None
                    if isinstance(added, dict) and _valid_time(added.get("reviewed_at")) and _valid_time(latest_amendment) \
                            and datetime.fromisoformat(added["reviewed_at"]) < datetime.fromisoformat(latest_amendment):
                        errors.append(f"{task['id']} re-confirmation verdict was reviewed before the amendment it has to judge")
                    # It judges the tree as accepted, not whatever the original lanes read before a
                    # `fixed` finding moved the acceptance's own fingerprint past them. `"auto"` resolves
                    # to exactly this value already -- the sealed task's frozen `scope_fingerprint` --
                    # through the generic fill `_autofill` already runs over every task.
                    if isinstance(added, dict) and added.get("worktree_fingerprint") != new_acc.get("worktree_fingerprint"):
                        errors.append(f"{task['id']} re-confirmation verdict must read the acceptance's own worktree_fingerprint")
                    # A re-confirmation carries exactly what `reconfirm` writes: no other role's findings change, a `PASS` changes none of its own role's, and a `REVISE` leaves its own role a non-empty set. The changes of an unchanged acceptance (P1, P2) are not available here.
                    if isinstance(added, dict):
                        lane_role = _normalize_role(added.get("reviewer_role"))
                        not_lane = lambda role: role != lane_role
                        is_lane = lambda role: role == lane_role
                        if _findings_of(task.get("unresolved_findings"), not_lane) != _findings_of(old.get("unresolved_findings"), not_lane):
                            errors.append(f"{task['id']} re-confirmation can change only the findings of the role it appends, {lane_role}; another role's findings changed")
                        if added.get("verdict") == "PASS" and _findings_of(task.get("unresolved_findings"), is_lane) != _findings_of(old.get("unresolved_findings"), is_lane):
                            errors.append(f"{task['id']} re-confirmation PASS cannot change {lane_role}'s findings; a lane that has findings answers REVISE")
                        if added.get("verdict") == "REVISE" and not _findings_of(task.get("unresolved_findings"), is_lane):
                            errors.append(f"{task['id']} re-confirmation REVISE must leave {lane_role} a finding of its own")
            # With the acceptance unchanged an accepted task's findings are frozen too, except for the two dispositions named in `_unchanged_acceptance_findings_errors`; `accepted -> correcting` is not covered, since a correction is where findings move.
            if new_status == "accepted" and old_status == "accepted" and old.get("acceptance") == task.get("acceptance"):
                appended_rationales = [t.get("rationale") for t in candidate_task_list if isinstance(t, dict) and t.get("id") not in previous_tasks and isinstance(t.get("rationale"), str)]
                errors.extend(_unchanged_acceptance_findings_errors(task["id"], old.get("unresolved_findings"), task.get("unresolved_findings"), appended_rationales))
            # `dispatch_scope_fingerprint` may change on exactly three transitions: `pending -> implementing`, where `dispatch` (or `_autofill`, for any candidate that leaves it unfilled) seals it fresh, `parked -> pending`, where `unpark` drops it so the next dispatch seals again, and `parked -> withdrawn`, where `withdraw` drops it. Every other transition must carry it forward unchanged -- explicitly including `accepted -> correcting`, which is not a write-active status and so was once missed here, the gap a forged seal could pass through unchecked.
            seal_may_change = (old_status == "pending" and new_status == "implementing") or (old_status == "parked" and new_status in {"pending", "withdrawn"})
            if not seal_may_change and old.get("dispatch_scope_fingerprint") != task.get("dispatch_scope_fingerprint"):
                errors.append(f"{task['id']} dispatch_scope_fingerprint cannot change except when dispatched or unparked")
            # `lead_citations` follows the seal: it is written at dispatch, dropped where the seal is dropped, and carried unchanged everywhere else, correction rounds included.
            if not seal_may_change and old.get("lead_citations") != task.get("lead_citations"):
                errors.append(f"{task['id']} lead_citations cannot change except when dispatched or unparked")
            if not seal_may_change and old.get("delegated_because") != task.get("delegated_because"):
                errors.append(f"{task['id']} delegated_because cannot change except when dispatched or unparked")
            errors.extend(_wl_transition_errors(task, old, old_status, new_status))
            # `blocking_roles` is sealed the same way: `_autofill` derives it fresh from the candidate's
            # own `unresolved_findings` on exactly one transition, `entering_correction`, and it is
            # frozen everywhere else. Without this, dropping it, rewriting it to name an uninvolved role,
            # or letting a later checkpoint drift it to `[]` would each let any role close primed.
            if not entering_correction and old.get("blocking_roles") != task.get("blocking_roles"):
                errors.append(f"{task['id']} blocking_roles cannot change except when a correction opens")
            if new_status == "parked" and old_status != "parked":
                parked_info = task.get("parked")
                if isinstance(parked_info, dict) and parked_info.get("from") != old_status:
                    errors.append(f"{task['id']} parked.from must record the status it parked from ({old_status})")
                # Parking clears the task's own review state: the round is unchanged, but nothing it carried from before is still current once the tree it was measured against is gone.
                if task.get("latest_verification"):
                    errors.append(f"{task['id']} parking must clear previous verification")
                # `pending -> parked` needs no restored-scope check: a pending task was never dispatched and holds no writes by construction. `implementing | correcting -> parked` is the one that can hold a partial write, and whether its content is actually restored needs the live worktree, which this function does not read -- `validate_external_state` makes that comparison and raises there. A task with no seal at all, or with one written before this correction (`worktree_fingerprint`'s diff-shaped fields rather than the per-path content digest, which cannot answer the restored-scope question either), is refused here instead; it never restores from a write-active status at all.
                old_seal = old.get("dispatch_scope_fingerprint")
                if old_status in {"implementing", "correcting"} and (not isinstance(old_seal, dict) or _is_legacy_dispatch_seal(old_seal)):
                    errors.append(f"{task['id']} cannot park from {old_status}: it was dispatched without a seal")
            # `diverged_paths` is written by `unpark` alone, from the park it drops, and only ever grows: any other transition keeps it exactly, and a withdrawal reads it from the predecessor, so a candidate cannot drop it and withdraw in one checkpoint.
            old_kept = old.get("diverged_paths")
            if old_status == "parked" and new_status == "pending":
                dropped_park = old.get("parked") or {}
                expected_kept = sorted(set(old_kept or []) | (set(dropped_park.get("diverged_paths") or []) if dropped_park.get("route") else set()))
                if (task.get("diverged_paths") or None) != (expected_kept or None):
                    errors.append(f"{task['id']} diverged_paths must carry what the dropped park left, and nothing else, when unparked")
            elif task.get("diverged_paths") != old_kept:
                errors.append(f"{task['id']} diverged_paths cannot change except when unparked")
            if new_status == "withdrawn" and old_kept:
                errors.append(f"{task['id']} cannot be withdrawn: its own work is in the tree at {', '.join(old_kept)}; finish it, or abort the run")
            if new_status == "withdrawn" and old_status == "parked" and isinstance((old.get("parked") or {}).get("route"), str):
                errors.append(f"{task['id']} cannot be withdrawn: its park left paths diverged from the dispatch seal ({', '.join((old['parked'].get('diverged_paths') or []))}), so its own work is in the tree; finish it, or abort the run")
            if new_status == "withdrawn" and old_status != "withdrawn":
                withdrawn_info = task.get("withdrawn")
                if isinstance(withdrawn_info, dict) and withdrawn_info.get("from") != old_status:
                    errors.append(f"{task['id']} withdrawn.from must record the status it withdrew from ({old_status})")
                if task.get("latest_verification"):
                    errors.append(f"{task['id']} withdrawing must clear previous verification")
            if old_status == "withdrawn" and new_status == "withdrawn" and old.get("withdrawn") != task.get("withdrawn"):
                errors.append(f"{task['id']} withdrawn record cannot change once withdrawn")
            # `parked -> parked` is the self-loop every status carries so a checkpoint that only moves other tasks can still restate this one unchanged; nothing legitimately rewrites what a park recorded while the task stays parked -- `unpark` drops the record entirely rather than editing it, and a later `park` only ever runs after that -- so the record is frozen here the same way `dispatch_scope_fingerprint` is frozen above except where a fresh dispatch or an unpark explicitly permits it to move.
            if old_status == "parked" and new_status == "parked" and old.get("parked") != task.get("parked"):
                errors.append(f"{task['id']} parked record cannot change while parked")
        # Tasks are written at once only where their scopes do not meet, and never ahead of an earlier task whose scope meets theirs (`_scope_collisions`). This is checked here, against the tasks this transition newly makes write-active -- a fresh dispatch (`pending -> implementing`) or a reopened correction (`accepted -> correcting`) -- rather than as a standing fact `validate_state` re-checks about every snapshot regardless of what changed: a task already write-active before this correction changed what an empty-parts scope entry (`.`, `./`, `""`) collides with -- everything now, where it used to collide with nothing -- is left exactly as it was, so a run in that shape is not stranded on every later checkpoint, including `abort`, over a rule that postdates it. `dispatch` runs this same check, so it refuses the same collisions before anything is written.
        if newly_active_ids and len(candidate_ids) == len(set(candidate_ids)):
            for collision in _scope_collisions(candidate_task_list, newly_active_ids):
                left, right = collision["tasks"]
                errors.append(f"{left} and {right} cannot both be under way: their scopes meet at {', '.join(collision['paths'])}")
        if candidate_phase in {"simplifying", "regression_verifying", "final_audit"} and any(
            isinstance(task, dict) and task.get("status") == "parked" for task in candidate_task_list
        ):
            errors.append(f"Cannot enter {candidate_phase} while a task is parked")
        previous_fingerprint = previous.get("worktree", {}).get("observed", {}).get("fingerprint")
        candidate_fingerprint = candidate.get("worktree", {}).get("observed", {}).get("fingerprint")
        fingerprint_changed = previous_fingerprint != candidate_fingerprint
        if previous_phase == "simplifying" and fingerprint_changed and candidate_phase != "regression_verifying":
            errors.append("Simplifier mutation must enter regression_verifying")
        if previous_phase == "final_audit" and fingerprint_changed:
            if candidate.get("final_audit"):
                errors.append("Post-audit mutation must clear final audit verdicts")
            if candidate_phase not in {"task", "regression_verifying"}:
                errors.append("Post-audit mutation must return to verification")
    previous_history = previous.get("final_audit_history") or []
    candidate_history = candidate.get("final_audit_history") or []
    if candidate.get("lifecycle") == "completed":
        if candidate_history != previous_history or ("final_audit_history" in candidate) != bool(previous_history):
            errors.append("Completion receipt must carry final_audit_history as the run held it, and only when it held one")
    elif candidate.get("lifecycle") in NONTERMINAL_LIFECYCLES and candidate_history[:len(previous_history)] != previous_history:
        errors.append("final_audit_history only grows: an earlier pass is never removed or rewritten")
    if candidate.get("lifecycle") == "completed":
        if any(task.get("status") not in {"accepted", "withdrawn"} for task in previous.get("tasks", [])):
            errors.append("Completion requires every task accepted or withdrawn")
        if not any(task.get("status") == "accepted" for task in previous.get("tasks", [])):
            errors.append("Completion requires at least one accepted task; a run that withdrew everything is aborted instead")
        # An amendment can move the run's input without unseating an already-accepted task, so a task
        # accepted under a superseded revision is not, on its own, evidence the amendment left it
        # untouched -- it is only evidence nobody has re-confirmed it yet. The run cannot complete while
        # one stands unconfirmed against the input this checkpoint is about to freeze.
        unconfirmed_ids = _unconfirmed_task_ids(previous)
        if unconfirmed_ids:
            errors.append(f"Completion requires every accepted task confirmed against the run's current input revision; unconfirmed: {', '.join(unconfirmed_ids)}")
        for key in ("primed", "max_rounds", "executor", "audit_by"):
            if previous.get(key) != candidate.get(key):
                errors.append(f"Completion receipt must carry {key} as the run held it")
        final_fingerprint = candidate.get("worktree", {}).get("final_fingerprint")
        expected_input = {
            "reference": previous.get("input", {}).get("reference"),
            "sha256": previous.get("input", {}).get("sha256"),
        }
        if previous.get("input", {}).get("amendments"):
            expected_input["amendments"] = previous["input"]["amendments"]
        if candidate.get("input") != expected_input:
            errors.append("Completed input must exactly project checkpointed input identity")
        if candidate.get("worktree", {}).get("root") != previous.get("worktree", {}).get("root"):
            errors.append("Completed worktree root must match the checkpointed canonical worktree")
        if final_fingerprint != previous.get("worktree", {}).get("observed", {}).get("fingerprint"):
            errors.append("Completion must retain the final audited fingerprint")
        failing_rules = _failing_audit_rules(previous, final_fingerprint)
        waiver = candidate.get("audit_waiver")
        # A waiver skips exactly the rules it names, and only when it names exactly the ones that fail: a receipt cannot claim a waiver it did not need, nor leave one unclaimed.
        waived_rules = frozenset(failing_rules) if isinstance(waiver, dict) and waiver.get("waived") == failing_rules and failing_rules else frozenset()
        if "audit_waiver" in candidate:
            if not waived_rules:
                errors.append(f"Completed audit_waiver must list exactly the final-audit rules the saved state fails ({', '.join(failing_rules) or 'none: nothing to waive'})")
            if previous.get("lifecycle") != "active" or previous.get("phase") not in AUDIT_WAIVER_PHASES:
                errors.append(f"Completion with an audit waiver requires an active run in the {', '.join(sorted(AUDIT_WAIVER_PHASES))} phase; this run is {previous.get('lifecycle')} in {previous.get('phase')}")
        if "final_audit_phase" in failing_rules and "final_audit_phase" not in waived_rules:
            errors.append(FINAL_AUDIT_PHASE_REFUSAL)
        previous_verification = previous.get("latest_verification", [])
        if not any(
            isinstance(item, dict) and item.get("exit_code") == 0
            and item.get("worktree_fingerprint") == final_fingerprint
            for item in previous_verification
        ):
            errors.append("Completion requires checkpointed final verification")
        previous_audit = previous.get("final_audit", [])
        if "final_audit_verdict" in failing_rules and "final_audit_verdict" not in waived_rules:
            errors.append(FINAL_AUDIT_VERDICT_REFUSAL)
        # A final-audit verdict binds to completion the same way an acceptance verdict binds to a task, and `_verdict_coherence` already derives that binding from a reviewer list and a finding list: `PASS` needs none of the role's own findings present, `REVISE` needs at least one and none that blocks, `BLOCK` needs one that does. Reusing it here, against the run-level `unresolved_findings` rather than a task's, is what lets the final audit's stopping rule (`review-contract.md`, "Final Audit") end a sequence on a `REVISE` that carries a non-blocking finding instead of relabelling it `PASS` to get past this gate. `BLOCK` still cannot complete: the check above already refuses any verdict word outside `{PASS, REVISE}`, and a blocking finding can never reach this point in `unresolved_findings` to begin with -- `validate_state` already refuses one at the final_audit phase.
        #
        # This duplicates the coherence check `validate_state` already ran on the candidate itself, at the top of this function (`errors = validate_state(candidate, ...)`), once the candidate's own `lifecycle` is `completed` (`_verdict_coherence(final_audit, payload.get("carried_findings"))` under the completed branch there): completion's own projection invariants below force `candidate.final_audit` to equal `previous_audit` and `candidate.carried_findings` to equal `previous.unresolved_findings`, so under those invariants the two calls read identical values and this one never disagrees with the other. The call stays anyway. It is what would still catch an incoherent verdict at the transition itself, before a receipt is ever produced, if the projection invariants below were ever loosened to let a completion candidate diverge from what it completes.
        errors.extend(_verdict_coherence(previous_audit, previous.get("unresolved_findings", [])))
        expected_tasks = [
            {**{key: task.get(key) for key in ACCEPTED_TASK_FIELDS - {"carried_findings"}},
             "carried_findings": task.get("unresolved_findings", []),
             **({"fixed_findings": task["acceptance"]["fixed"]} if isinstance(task.get("acceptance"), dict) and task["acceptance"].get("fixed") else {}),
             **({"lead_citations": task["lead_citations"]} if "lead_citations" in task else {}),
             **({"delegated_because": task["delegated_because"]} if "delegated_because" in task else {}),
             **({"worktree_lane": task["worktree_lane"]} if "worktree_lane" in task else {}),
             **({"skipped": task["acceptance"]["skipped"]} if isinstance(task.get("acceptance"), dict) and task["acceptance"].get("skipped") else {})}
            for task in previous.get("tasks", []) if task.get("status") == "accepted"
        ]
        if candidate.get("accepted_tasks") != expected_tasks:
            errors.append("Completed task summaries must exactly project accepted tasks and what each carries")
        expected_withdrawn = [
            {"id": task.get("id"), "title": task.get("title"), "reason": (task.get("withdrawn") or {}).get("reason"), "from": (task.get("withdrawn") or {}).get("from")}
            for task in previous.get("tasks", []) if task.get("status") == "withdrawn"
        ]
        if (candidate.get("withdrawn_tasks") or []) != expected_withdrawn or ("withdrawn_tasks" in candidate and not expected_withdrawn):
            errors.append("Completed withdrawn tasks must exactly project the withdrawn tasks, and appear only when there are some")
        if candidate.get("carried_findings") != previous.get("unresolved_findings", []):
            errors.append("Completed carried findings must exactly project the checkpointed whole-change findings")
        if candidate.get("final_verification") != previous_verification:
            errors.append("Completed verification must exactly match checkpointed final verification")
        if candidate.get("final_audit") != previous_audit:
            errors.append("Completed audit must exactly match checkpointed final audit")
    return errors


def _load(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError("State must be a JSON object")
    return value


def find_occupying_run(run_root: Path, worktree: Path, exclude: Optional[Path] = None) -> Optional[Path]:
    canonical, _ = canonical_worktree(worktree)
    excluded = exclude.resolve() if exclude is not None else None
    claim_path = _global_claim_path(canonical)
    try:
        recorded_path = Path(claim_path.read_text().strip()).resolve()
        if recorded_path != excluded:
            payload = _load(recorded_path)
            if payload.get("lifecycle") in NONTERMINAL_LIFECYCLES and Path(payload.get("worktree", {}).get("root", "")).resolve() == canonical:
                return recorded_path
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        pass
    for state_path in sorted(run_root.glob("execute/*/state.json")):
        if excluded is not None and state_path.resolve() == excluded:
            continue
        try:
            payload = _load(state_path)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
            continue
        if payload.get("lifecycle") in NONTERMINAL_LIFECYCLES:
            recorded = payload.get("worktree", {}).get("root")
            if isinstance(recorded, str) and Path(recorded).resolve() == canonical:
                return state_path
    return None


# What a command that leaves out its state path, its run root or its worktree gets instead.
# The answer is `ocs state-dir`'s, from the resolver script beside this plugin rather than from PATH or KEIN_ROOT: a check shim runs this file with neither, and a script-relative path cannot mix two harness trees.
# The order is that script's: KEIN_STATE_ROOT, then CLAUDE_PROJECT_DIR, then cwd's git top level, so cwd is not the first answer.
STATE_DIR_SCRIPT = Path(__file__).resolve().parents[3] / "libexec" / "ocs-state-dir"
DEFAULT_RUN_SUFFIX = (".agents", "kein", "runs", "execute")


def default_run_root() -> Path:
    """The execute run root, `ocs state-dir runs/execute`, which is created when it is missing, exactly as that command does."""
    result = subprocess.run(["sh", str(STATE_DIR_SCRIPT), "runs/execute"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
    answer = result.stdout.strip()
    if result.returncode != 0 or not answer:
        raise ValueError(f"could not resolve the run root from {STATE_DIR_SCRIPT}: {result.stderr.strip() or 'no answer'}")
    # The project is resolved and the tail is kept as the resolver gave it, so the scan names a run by the same path as the claim file does, a relative project such as `.` is absolute, and a state directory that is itself a symlink still shows the tail that marks a project.
    answer_path = Path(os.path.abspath(answer))
    project = default_project(answer_path)
    return answer_path if project is None else project.resolve().joinpath(*DEFAULT_RUN_SUFFIX)


def default_project(run_root: Path) -> Optional[Path]:
    """The project the run root belongs to, which is the run root without its trailing `.agents/kein/runs/execute`; none when the resolver fell back to the config home, whose path has no such tail."""
    parts = run_root.parts
    if len(parts) > len(DEFAULT_RUN_SUFFIX) and parts[-len(DEFAULT_RUN_SUFFIX):] == DEFAULT_RUN_SUFFIX:
        return Path(*parts[:-len(DEFAULT_RUN_SUFFIX)])
    return None


def default_worktree(run_root: Path, remedy: str) -> Path:
    """The canonical worktree of the default project, and a refusal naming `remedy` when there is no project or it is not a git worktree."""
    project = default_project(run_root)
    if project is None:
        raise ValueError(f"no worktree was resolved: there is no project here, so the run root {run_root} is in the config home; {remedy}")
    try:
        return canonical_worktree(project)[0]
    except (OSError, ValueError) as error:
        raise ValueError(f"no worktree was resolved: {project} is not a git worktree ({error}); {remedy}") from None


def _run_payload(state_path: Path) -> Optional[Dict[str, Any]]:
    try:
        return _load(state_path)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return None


def _recorded_worktree(payload: Dict[str, Any]) -> Optional[Path]:
    # A live state records the root under `worktree`; an aborted receipt keeps it as `worktree_root` and has no `worktree` key.
    worktree = payload.get("worktree")
    recorded = worktree.get("root") if isinstance(worktree, dict) else None
    if not isinstance(recorded, str):
        recorded = payload.get("worktree_root")
    return Path(recorded).resolve() if isinstance(recorded, str) else None


def find_live_runs(run_root: Path, canonical: Path) -> List[Path]:
    """Every nonterminal run for `canonical`, from the two places `find_occupying_run` reads: the claim file's record, which can point outside the run root, and a scan of `run_root/*/state.json`.
    `find_occupying_run` stops at the first match and keeps its behaviour; this is the same question asked for all of them, with a path that two sources name once.
    The claim comes first, as it does there, so that a run both sources name is printed by the resolved path `check-worktree` prints for it, also when the state directory is a symlink."""
    found: List[Path] = []
    seen = set()

    def take(path: Path, payload: Optional[Dict[str, Any]]) -> None:
        if payload is None or not isinstance(payload.get("lifecycle"), str) or payload["lifecycle"] not in NONTERMINAL_LIFECYCLES or _recorded_worktree(payload) != canonical:
            return
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            found.append(path)

    try:
        recorded = Path(_global_claim_path(canonical).read_text().strip())
    except (OSError, UnicodeError):
        recorded = None
    if recorded is not None and str(recorded):
        take(recorded, _run_payload(recorded))
    for state_path in sorted(run_root.glob("*/state.json")):
        take(state_path, _run_payload(state_path))
    return found


def resolve_default_state() -> Path:
    """The one live run of the default worktree, or a refusal that says why there is not exactly one and what to pass instead."""
    run_root = default_run_root()
    canonical = default_worktree(run_root, "pass the state path")
    live = find_live_runs(run_root, canonical)
    if len(live) == 1:
        return live[0]
    if len(live) > 1:
        paths = ", ".join(str(path) for path in live)
        raise ValueError(f"{len(live)} live runs hold {canonical}: {paths}; pass one state path explicitly, or end the extra one with /kein-legacy:cancel")
    message = f"no live run holds {canonical} under {run_root}; pass the state path"
    terminal: List[Tuple[Path, str]] = []
    elsewhere: List[Tuple[Path, Path]] = []
    for state_path in sorted(run_root.glob("*/state.json")):
        payload = _run_payload(state_path)
        recorded = _recorded_worktree(payload) if payload is not None else None
        if payload is None or recorded is None:
            continue
        lifecycle = payload.get("lifecycle")
        if not isinstance(lifecycle, str):
            continue
        if recorded == canonical and lifecycle in TERMINAL_LIFECYCLES:
            terminal.append((state_path, lifecycle))
        elif recorded != canonical and lifecycle in NONTERMINAL_LIFECYCLES:
            elsewhere.append((state_path, recorded))
    if terminal:
        path, lifecycle = terminal[-1]
        message += f"; the newest run for this worktree, {path}, is {lifecycle}"
    for path, recorded in elsewhere:
        message += f"; the live run {path} holds {recorded}, not this worktree"
    raise ValueError(message)


@contextmanager
def _worktree_claim(run_root: Path, worktree: Path):
    del run_root
    canonical, _ = canonical_worktree(worktree)
    lock_root = Path(tempfile.gettempdir()) / f"kein-execute-{os.getuid()}"
    lock_root.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(_global_claim_path(canonical), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield descriptor
    finally:
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def _global_claim_path(canonical: Path) -> Path:
    lock_root = Path(tempfile.gettempdir()) / f"kein-execute-{os.getuid()}"
    lock_root.mkdir(parents=True, exist_ok=True)
    return lock_root / (hashlib.sha256(str(canonical).encode("utf-8")).hexdigest() + ".lock")


def _record_claim(descriptor: int, state_path: Optional[Path]) -> None:
    value = b"" if state_path is None else str(state_path.resolve()).encode("utf-8") + b"\n"
    os.lseek(descriptor, 0, os.SEEK_SET)
    os.ftruncate(descriptor, 0)
    if value:
        os.write(descriptor, value)
    os.fsync(descriptor)


def _claimed_state(descriptor: int) -> Optional[Path]:
    os.lseek(descriptor, 0, os.SEEK_SET)
    value = os.read(descriptor, 65536).decode("utf-8").strip()
    return Path(value).resolve() if value else None


class Refusal(ValueError):
    """A refusal that keeps its messages and its hints apart until the outermost caller turns them into text, so a sentence a command adds goes after the messages and never after a `next: ` line."""

    def __init__(self, messages: Sequence[str], hints: Sequence[str] = (), after: str = "") -> None:
        self.messages, self.hints, self.after = list(messages), list(hints), after
        super().__init__(_refusal_text(self.messages, self.hints, after))


def _followed_by(error: ValueError, sentence: str) -> ValueError:
    """`error` with `sentence` ending its messages, as a refusal that still holds its hints apart."""
    if isinstance(error, Refusal):
        return Refusal(error.messages, error.hints, error.after + sentence)
    return ValueError(str(error) + sentence)


def _refusal_hints(destination: Path, candidate: Dict[str, Any], written_observed: Any, written_revision: Any) -> List[str]:
    """The next step for a refusal whose cause is a condition of the candidate itself and always refuses, so a hint never names a cause that is not present.
    `written_observed` and `written_revision` are the candidate's `worktree.observed` fingerprint and `revision` as they were written, before `_autofill` filled anything.
    It runs after the refusal is decided and only reads, and a hint that cannot be computed is dropped rather than raised, so the refusal reads as it would without it."""
    hints: List[str] = []
    try:
        if candidate.get("lifecycle") not in NONTERMINAL_LIFECYCLES:
            return hints
        worktree = candidate.get("worktree")
        root = worktree.get("root") if isinstance(worktree, dict) else None
        if isinstance(written_observed, str) and isinstance(root, str) and worktree_fingerprint(Path(root))["fingerprint"] != written_observed:
            hints.append("`worktree.observed` is the saved state's, not this tree's; leave `observed` out of `worktree`, or write `\"observed\": \"auto\"`, and checkpoint again")
        previous = _load(destination) if destination.exists() else None
        candidate_input = candidate.get("input")
        if previous is None or not isinstance(candidate_input, dict):
            return hints
        previous_input = previous.get("input")
        stale_input = candidate_input != previous_input and bool(_amendment_transition_errors(previous_input, candidate_input))
        stale_revision = type(written_revision) is int and written_revision != previous.get("revision", -1) + 1
        reference = candidate_input.get("reference")
        if (not stale_input and isinstance(reference, str) and Path(reference).is_file()
                and _sha256_bytes(Path(reference).read_bytes()) != candidate_input.get("sha256")):
            hints.append("the input file changed since the run hashed it: run `amend --reason <why>` if the change was authorized, otherwise block; then retry from the amended state")
        if stale_input or stale_revision:
            hints.append("the candidate was built from an older state, so its `revision` or `input` is not the current state's: rebuild the candidate from the current state with `\"revision\": \"auto\"`, or retry the command")
    except Exception:
        return []
    return hints


def _wl_removal_step(run_dir: Path, task: Dict[str, Any], child_state: Optional[Path]) -> str:
    lane = task["worktree_lane"]
    receipt = run_dir / "lanes" / f"{task['id']}.receipt.json"
    copy_step = f"copy the child's state to {receipt} (`cp {child_state} {receipt}`)" if child_state is not None and child_state != receipt else f"the child's receipt is at {receipt}" if receipt.exists() else "there is no child state to copy"
    return f"remove the lane under the removal rule: {copy_step}, `orca worktree rm {lane['worktree']}`, then `git branch -d {lane['branch']}` for a branch that remains"


def _wl_required_action(run_dir: Path, root: Path, state: Dict[str, Any], task: Dict[str, Any], child_state: Optional[Path], lifecycle: str) -> str:
    """The next step for one lane, from what is on disk: the task's status, the lane record, the child run, the `.toss` files, and the branch. Nothing here removes or creates anything, and every removal it names is under the removal rule."""
    lane, task_id, status = task["worktree_lane"], task["id"], task.get("status")
    lanes_dir = run_dir / "lanes"
    if not _wl_launched(task):
        toss_file, part_file = lanes_dir / f"{task_id}.toss", lanes_dir / f"{task_id}.toss.part"
        name = _wl_name(run_dir.name, task_id, _wl_plan_attempts(lanes_dir, task_id) + 1)
        command = _wl_toss_command(run_dir, task_id, root / lane["plan"], name, _review_mode(state))
        if toss_file.exists():
            try:
                printed = _parse_toss_output(toss_file.read_text())
            except (OSError, UnicodeError):
                printed = {}
            if printed.get("worktree") and printed.get("handle") and Path(printed["worktree"]).is_dir():
                return f"run `ocs state execute lane {task_id} --toss-output {toss_file}`; do not toss again"
        if toss_file.exists() or part_file.exists():
            partial = toss_file if toss_file.exists() else part_file
            return f"the toss for {task_id} failed or never finished ({partial.name}): remove the worktree named {name} when `git worktree list` shows it (nothing of it was merged), delete {partial}, and toss again: {command}"
        return f"toss the lane: {command}"
    worktree, branch = lane["worktree"], lane["branch"]
    stopped = lane.get("stopped")
    discard = isinstance(stopped, dict) and stopped.get("discard") is True
    present = _wl_present(root, lane)
    tip = _wl_tip(root, branch)
    safe = _wl_removal_safe(root, lane)
    removal = _wl_removal_step(run_dir, task, child_state)
    unmerged = ((f"its branch {branch} holds unmerged commits (tip {tip}): merge what it committed, for the final audit to read, or record `lane {task_id} --stopped --discard`; the lane is not removed until then" if stopped is not None else
                 f"its branch {branch} holds commits made after the task was accepted (tip {tip}): merge them, for the final audit to read; the lane is not removed until then") if tip else
                f"its branch {branch} cannot be found while the worktree {worktree} is present, so the child may have renamed it and holds commits: look at `git -C {worktree} branch`, merge or record `lane {task_id} --stopped --discard`; the lane is not removed until then")
    if status == "reviewing":
        return f"none: {task_id} is under review, so its worktree {worktree} and branch {branch} stay"
    if status == "parked":
        if discard and present:
            return f"{task_id} is parked and its lane discarded: {removal}"
        if not present:
            return f"{task_id} is parked and its lane is gone: unpark or withdraw may drop the record"
        return f"{task_id} is parked: keep the worktree {worktree} and branch {branch}; before unpark or withdraw, merge what it committed or record `lane {task_id} --stopped --discard`, and then remove the lane"
    if status == "accepted" or stopped is not None:
        if not present:
            return f"the lane's worktree and branch are gone; its record stays until {task_id} leaves the ledger"
        if not safe:
            return unmerged
        if lifecycle in {"active", "blocked", "interrupted", "unstarted"}:
            return f"the child run is {lifecycle} and its session may still be open in {worktree}: stop it first (abort its run with `ocs state execute abort {child_state or '<its state.json>'} --reason <text>` when it has one), then {removal}"
        return removal
    if lifecycle in {"unstarted", "active"}:
        return (f"the child is {lifecycle}: check its handle {lane['handle']} with `orca terminal list --json` and wait for its report while the terminal is alive; "
                f"if the terminal is gone and was not resumed, an active child's run is aborted with `ocs state execute abort {child_state or '<its state.json>'} --reason <text>` and then `lane {task_id} --stopped`, "
                f"and an unstarted child holding no commit beyond {lane['base_commit'][:12]} has its worktree removed under the removal rule, after which the lane reads missing and takes `lane {task_id} --stopped`; "
                f"an unstarted child whose terminal is gone but whose branch holds commits is merged and accepted, or has its worktree removed with --force once nothing in it is wanted")
    if lifecycle == "completed":
        branch_state = _wl_branch_state(root, lane)
        if branch_state == "merged":
            return f"the child completed and {branch} is merged: run {task_id}'s whole verification path on the merged tree and `submit` it, then `review {task_id}`"
        if branch_state in {"none-beyond-base", "missing"}:
            return _wl_unmerged_message(task_id, lane, branch_state)
        diff = _wl_git(root, ["diff", "--name-only", f"{lane['base_commit']}...refs/heads/{branch}"])
        changed = [line for line in diff.stdout.splitlines() if line] if diff is not None and diff.returncode == 0 else []
        outside = [path for path in changed if not any(_scopes_collide(path, entry) for entry in task.get("scope") or [])]
        if outside:
            return f"the child completed, but {branch} changes paths outside {task_id}'s scope: {', '.join(outside)}; record `lane {task_id} --stopped` and `park` the task naming those paths"
        return f"the child completed once its report arrived or its handle is gone: merge {branch} into this branch (never while another task sits between submit and acceptance), run {task_id}'s whole verification path on the merged tree and `submit` it, then `review {task_id}`"
    if lifecycle in {"blocked", "interrupted", "aborted"}:
        return f"the child run is {lifecycle}: answer it if it is blocked or interrupted; or merge what it committed ({branch}), or decide to discard it, then record `lane {task_id} --stopped` (with --discard for the latter)"
    return f"the child's worktree and run are gone: record `lane {task_id} --stopped`"


def _wl_entries(state_path: Path, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """One entry per task holding a `worktree_lane`, each read from disk and from git as they are now, and each with its own `required_action`; the run's own `required_action` is chosen as before. A child whose review mode differs from this run's has the mismatch named first."""
    run_dir = state_path.parent
    root = Path(payload["worktree"]["root"])
    mode = _review_mode(payload)
    entries: List[Dict[str, Any]] = []
    for task in payload.get("tasks") or []:
        if not isinstance(task, dict) or "worktree_lane" not in task:
            continue
        lane = task["worktree_lane"]
        child_state, lifecycle = _wl_child(run_dir, task)
        action = _wl_required_action(run_dir, root, payload, task, child_state, lifecycle)
        child_mode = _wl_child_review(child_state)
        if child_mode is not None and child_mode != mode:
            action = f"the child run is --review {child_mode} while this run is --review {mode}, so one change is judged under both modes; " + action
        entries.append({"task_id": task["id"], "worktree": lane.get("worktree"), "handle": lane.get("handle"), "child_state": str(child_state) if child_state is not None else None,
                        "child_lifecycle": lifecycle, "required_action": action})
    return entries


def reconcile(state_path: Path) -> Dict[str, Any]:
    payload = _load(state_path)
    errors = validate_state(payload, state_path, _legacy_findings(payload), existing_stamps=_existing_stamps(payload), existing_roles=_existing_roles(payload))
    if errors:
        return {"valid": False, "errors": _collapsed(errors), "input_matches": False, "worktree_matches": False, "required_action": "repair invalid state before resuming"}
    if payload["lifecycle"] in TERMINAL_LIFECYCLES:
        return {"valid": True, "errors": [], "input_matches": True, "worktree_matches": True, "required_action": "terminal receipt requires no resume action"}
    input_value = payload["input"]
    input_matches = True
    if input_value["reference"] is not None:
        input_path = Path(input_value["reference"])
        input_matches = input_path.is_file() and _sha256_bytes(input_path.read_bytes()) == input_value["sha256"]
    live_fingerprint: Optional[str] = None
    try:
        observed = worktree_fingerprint(Path(payload["worktree"]["root"]))
        live_fingerprint = observed["fingerprint"]
        worktree_matches = live_fingerprint == payload["worktree"]["observed"]["fingerprint"]
    except (OSError, ValueError):
        worktree_matches = False
    # An open audit was opened on one tree: the lanes read it and a verdict binds to its fingerprint, so a tree that has moved since refuses every lane still reading. The audit's own fingerprint is the run-level verification's, which `audit --verification` wrote when it opened.
    audit_moved = False
    if payload.get("phase") == "final_audit" and live_fingerprint is not None:
        opened = payload.get("latest_verification") or []
        opened_on = opened[0].get("worktree_fingerprint") if opened and isinstance(opened[0], dict) else None
        audit_moved = isinstance(opened_on, str) and opened_on != live_fingerprint
    moved_line = "the tree moved since the audit opened; the lanes now reading it will be refused. "
    if not input_matches:
        action = "the input changed under the run: `amend --reason` it if the change was authorized, otherwise block"
        if audit_moved:
            action = moved_line + "The input changed under the run too: `amend --reason` it if the change was authorized, otherwise block; then verify the current tree and open the audit again on it with `audit --verification <file>`"
    elif audit_moved:
        action = moved_line + "Verify the current tree, then open the audit again on it with `audit --verification <file>`; a pass already recorded stays in `final_audit_history` as voided"
    elif not worktree_matches:
        action = "inspect and verify partial worktree changes before choosing a safe continuation"
    else:
        action = payload["next_action"]
    result: Dict[str, Any] = {"valid": True, "errors": [], "input_matches": input_matches, "worktree_matches": worktree_matches, "required_action": action}
    # Present only when a task holds a lane, so a run without one reads exactly as it did; read from disk and git, never from a transcript or mail, and creating nothing.
    lane_entries = _wl_entries(state_path, payload)
    if lane_entries:
        result["lanes"] = lane_entries
    return result


AUTO = "auto"


def _autofill(candidate: Dict[str, Any], destination: Path, root: Optional[Path]) -> None:
    """Fill in the parts of a candidate that are derived rather than decided.

    Every value here is already computable from the predecessor and the worktree, and the checkpoint
    recomputes all of them to check the candidate anyway. Asking the author for them creates one way
    to be wrong per field and no way to be right that the file does not already determine -- and the
    combined fingerprint alone is repeated in the observed fingerprint, the latest verification, each
    task's verification and acceptance, every verdict, and the final audit.

    `revision` is filled from an unlocked read on purpose. If another run checkpoints before the lock
    is taken, the filled number is stale and `validate_transition` refuses it, which is exactly what
    the counter exists for. Re-deriving it under the lock would let content authored against an older
    state overwrite a newer one, which is the failure the counter was added to prevent.
    """
    if candidate.get("revision") == AUTO or "revision" not in candidate:
        previous = _load(destination) if destination.exists() else None
        candidate["revision"] = 0 if previous is None else previous.get("revision", -1) + 1
    # `review` is fixed for the run's life, so an omitted one is the predecessor's, as an omitted `revision` is the next number: no author can supply a right value but the one the run already holds. A key written explicitly is left alone and refused by `validate_transition` when it differs.
    if "review" not in candidate and destination.exists():
        held = _load(destination).get("review")
        if held is not None:
            candidate["review"] = held
    if root is None:
        return
    prints = worktree_fingerprint(root)
    worktree = candidate.get("worktree")
    if isinstance(worktree, dict):
        # A candidate that leaves `observed` out is read as `"auto"` while the run is live, as `revision` is: the field is derived and no author can supply a right value but the one the tree already gives. A completed receipt has no `observed` to fill, so a candidate for one is left as written. A fingerprint written explicitly is not touched here and is still refused when it is not this tree's.
        if worktree.get("observed") == AUTO or ("observed" not in worktree and candidate.get("lifecycle") in NONTERMINAL_LIFECYCLES):
            worktree["observed"] = prints
        # The baseline is what the run started against and must not move, so it fills only where there
        # is nothing to move away from. `"auto"` on any later checkpoint is refused rather than
        # silently re-derived, which would erase the drift the baseline exists to expose.
        if worktree.get("baseline") == AUTO and not destination.exists():
            worktree["baseline"] = prints
    combined = prints["fingerprint"]

    # A walk rather than a list of the places it appears: the set of sites grew with the schema and
    # would have to be maintained alongside it, and a site the list forgot fails as a bad candidate
    # rather than as a missing case.
    def fill(node: Any, value_for_auto: str) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in {"worktree_fingerprint", "final_fingerprint"} and value == AUTO:
                    node[key] = value_for_auto
                else:
                    fill(value, value_for_auto)
        elif isinstance(node, list):
            for item in node:
                fill(item, value_for_auto)

    # Inside a task, "auto" is the task's scope fingerprint: recomputed at every checkpoint while the task is open, sealed once it is accepted, and absent only on a task recorded before the field existed, where the whole tree stands in as it always did.
    tasks = candidate.get("tasks")
    if isinstance(tasks, list):
        previous_state = _load(destination) if destination.exists() else None
        previous_tasks = (previous_state or {}).get("tasks", [])
        sealed = {task.get("id") for task in previous_tasks
                  if isinstance(task, dict) and task.get("status") == "accepted"}
        previous_status = {task.get("id"): task.get("status") for task in previous_tasks
                            if isinstance(task, dict) and "id" in task}
        for task in tasks:
            if not isinstance(task, dict):
                continue
            scope = task.get("scope")
            scoped_ok = isinstance(scope, list) and scope and all(isinstance(entry, str) and entry for entry in scope)
            # Recomputed for every task the previous checkpoint had not accepted, which includes the one being accepted now: the acceptance binds to the scope as it is at this checkpoint, not as it was when the reviewer read it, and the two differing is the refusal.
            if task.get("id") not in sealed or task.get("scope_fingerprint") == AUTO:
                if scoped_ok:
                    task["scope_fingerprint"] = worktree_fingerprint(root, list(scope))
            # `dispatch_scope_fingerprint` fills from `_scope_content_digest`, read fresh from the worktree right now -- not from `scope_fingerprint`, which is a diff against HEAD and moves for reasons that have nothing to do with this task's own content. This is what makes `dispatch` a seal that happens before any executor is dispatched: the CLI command reads the worktree, writes the checkpoint, and only then is the executor told to start, so the value captured here is the task's content at that moment. `validate_external_state` re-derives it the same way at every `pending -> implementing` checkpoint and refuses a candidate whose literal value does not match, and `validate_transition` refuses any later candidate that tries to change it while the task stays write-active, so a stale `"auto"` re-derivation on an already-sealed task fails as a changed field rather than silently re-sealing over a partial write. It also fills a `pending -> implementing` candidate that never mentioned the field at all: Decision 2 means every fresh dispatch to seal, and `dispatch` is the documented route to it, but a hand-authored `checkpoint` reaching the same transition must not quietly produce a task that can never park -- only a task already `implementing` before this checkpoint, or one carrying a seal in the pre-correction shape, is treated as dispatched without a seal.
            seal = task.get("dispatch_scope_fingerprint")
            freshly_dispatched = previous_status.get(task.get("id")) == "pending" and task.get("status") == "implementing"
            if scoped_ok and (seal == AUTO or (freshly_dispatched and not isinstance(seal, dict))):
                task["dispatch_scope_fingerprint"] = _scope_content_digest(root, list(scope))
            # `parked.route` and `parked.diverged_paths` fill the same way the seal above does: `park` marks both `"auto"` on a park that leaves `implementing` or `correcting`, because the command itself never reads the worktree -- only this checkpoint, which already has `seal` and `scope` in hand from the fill just above, does. This is not the same read as the seal fill above, and on a park it is usually the only read `_autofill` makes: `seal` here is already a dict carried forward from dispatch, not `"auto"`, so the seal-fill block's own guard skips it, and this block runs its own fresh `_scope_content_digest` call to decide what to write. A scope that still hashes to its seal took the first route and needs neither field, so autofill drops them; a scope that has moved gets the second route's fields filled from that fresh call. A hand-authored candidate that leaves both fields unset entirely is filled the same way `dispatch_scope_fingerprint` is for a `checkpoint` that never mentions it -- a park reaching this transition must not quietly fail only because these two derived fields were left for the checkpoint to work out. `validate_external_state` is the one that then checks, against the live tree, that the route these name is actually true -- reading the tree a further time, independently, rather than trusting what this fill wrote -- so a tree that moved between the two reads is refused as a mismatch, not trusted to agree; counting the seal's own original read at dispatch, a park's route rests on three separate reads of the tree, never one shared computation.
            parked_info = task.get("parked")
            route_unresolved = isinstance(parked_info, dict) and (
                parked_info.get("route") == AUTO or parked_info.get("diverged_paths") == AUTO
                or ("route" not in parked_info and "diverged_paths" not in parked_info)
            )
            if (isinstance(parked_info, dict) and task.get("status") == "parked"
                    and previous_status.get(task.get("id")) in {"implementing", "correcting"}
                    and route_unresolved):
                if scoped_ok and isinstance(seal, dict) and not _is_legacy_dispatch_seal(seal):
                    differing = _scope_digest_diff(_scope_content_digest(root, list(scope)), seal)
                    if differing:
                        parked_info["route"] = "clean_against_head"
                        parked_info["diverged_paths"] = differing
                    else:
                        parked_info.pop("route", None)
                        parked_info.pop("diverged_paths", None)
                else:
                    parked_info.pop("route", None)
                    parked_info.pop("diverged_paths", None)
            # The roles that blocked when this correction round opened, read from the candidate's own `unresolved_findings` at exactly that transition -- so `--primed` can bind a primed verdict to the role that raised the round's `BLOCK` rather than any role at all.
            # Recomputed unconditionally whenever a correction newly opens, whatever the candidate wrote for it, because it needs nothing from outside the candidate's own findings to derive -- a stale value carried forward from an earlier round would otherwise bind primed acceptance to the wrong one's role, silently, on a lead who never thought to reset it.
            entering_correction_now = task.get("status") == "correcting" and previous_status.get(task.get("id")) != "correcting"
            if entering_correction_now:
                derived_roles = {
                    finding.get("reviewer_role") for finding in task.get("unresolved_findings", [])
                    if isinstance(finding, dict) and finding.get("blocks") is not None and isinstance(finding.get("reviewer_role"), str)
                }
                # Under `final` a role's `BLOCK` is closed only by an acceptance, so a correction opened from a task that is not accepted (a red re-run, a later round's `BLOCK` of another role) keeps the roles the earlier correction named; one opened from an accepted task (a red reconfirm) starts from its own findings, because an acceptance already closed what came before.
                if _review_mode(candidate) == "final" and previous_status.get(task.get("id")) not in {None, "accepted"}:
                    held = next((old for old in previous_tasks if isinstance(old, dict) and old.get("id") == task.get("id")), {})
                    derived_roles |= {role for role in held.get("blocking_roles") or [] if isinstance(role, str)}
                task["blocking_roles"] = sorted(derived_roles)
            # The input hash current at the moment of acceptance -- the plan revision this acceptance is
            # made under, and what a later `amend` moves away from underneath it. A task newly entering
            # `accepted` this checkpoint fills it even when the field is left out entirely, not only when
            # written `"auto"`, since nothing else documents that writing `"auto"` here is expected; a task
            # already `accepted` before this checkpoint is left alone, so a restated or legacy acceptance
            # already on record is never silently rewritten by a checkpoint that touches some other task.
            acceptance = task.get("acceptance")
            freshly_accepted = task.get("status") == "accepted" and previous_status.get(task.get("id")) != "accepted"
            if isinstance(acceptance, dict) and (
                acceptance.get("input_sha256") == AUTO
                or (freshly_accepted and "input_sha256" not in acceptance)
            ):
                input_value = candidate.get("input")
                if isinstance(input_value, dict) and isinstance(input_value.get("sha256"), str):
                    acceptance["input_sha256"] = input_value["sha256"]
            scoped = task.get("scope_fingerprint")
            fill(task, scoped["fingerprint"] if isinstance(scoped, dict) and _valid_hash(scoped.get("fingerprint")) else combined)
    fill(candidate, combined)


def checkpoint(destination: Path, candidate_path: Path) -> None:
    candidate = _load(candidate_path)
    # The waiver is `close --waive-audit`'s alone: a hook gates that flag's text, so a receipt that carried the waiver through here would need no flag text at all.
    if "audit_waiver" in candidate:
        raise ValueError("a waiver is written only by close --waive-audit")
    _promote(destination, candidate)


def _promote(destination: Path, candidate: Dict[str, Any]) -> None:
    # Read once, so every future-time check in this checkpoint reads the same instant rather than one
    # that moves between two calls a few milliseconds apart. Applied only to the candidate, and there
    # only to a stamp not already sitting on the predecessor -- see `validate_transition`. This first
    # predecessor read is the same unlocked, best-effort one `_autofill`'s own revision fill already
    # relies on below; `validate_current_transition` re-reads it fresh, under the worktree claim, for
    # the authoritative check.
    now = datetime.now().astimezone()
    _predecessor = _load(destination) if destination.exists() else None
    existing_stamps = _existing_stamps(_predecessor) if _predecessor is not None else frozenset()
    existing_roles = _existing_roles(_predecessor) if _predecessor is not None else frozenset()
    _root_value = candidate.get("worktree", {}).get("root") if isinstance(candidate.get("worktree"), dict) else candidate.get("worktree_root")
    _known_task_ids = {task.get("id") for task in _predecessor.get("tasks", [])} if _predecessor is not None else set()
    _refuse_unreadable_scope([task for task in candidate.get("tasks", []) if isinstance(task, dict) and task.get("id") not in _known_task_ids])
    _worktree_as_written = candidate.get("worktree")
    _observed_as_written = _worktree_as_written.get("observed") if isinstance(_worktree_as_written, dict) else None
    written_observed = _observed_as_written.get("fingerprint") if isinstance(_observed_as_written, dict) else None
    written_revision = candidate.get("revision")

    def hints() -> List[str]:
        return _refusal_hints(destination, candidate, written_observed, written_revision)

    _autofill(candidate, destination, Path(_root_value) if isinstance(_root_value, str) else None)
    candidate_errors = validate_state(candidate, destination, _legacy_findings(_predecessor) if _predecessor is not None else frozenset(), now, existing_stamps, existing_roles)
    if candidate_errors:
        raise Refusal(candidate_errors, hints())
    lifecycle = candidate["lifecycle"]
    root_value = candidate.get("worktree", {}).get("root") if isinstance(candidate.get("worktree"), dict) else candidate.get("worktree_root")
    root = Path(root_value) if isinstance(root_value, str) else None
    run_root = destination.parent.parent.parent if destination.parent.parent.name == "execute" else destination.parent

    def validate_external_state() -> None:
        if lifecycle in NONTERMINAL_LIFECYCLES:
            assert root is not None
            actual_root, actual_common = canonical_worktree(root)
            if str(actual_root) != candidate["worktree"]["root"] or str(actual_common) != candidate["worktree"]["git_common_dir"]:
                raise ValueError("Candidate does not match the canonical worktree")
            actual = worktree_fingerprint(root)
            if actual != candidate["worktree"]["observed"]:
                raise ValueError("Candidate observed fingerprint does not match the worktree")
            reference = candidate["input"]["reference"]
            if reference is not None:
                path = Path(reference)
                if not path.is_file() or _sha256_bytes(path.read_bytes()) != candidate["input"]["sha256"]:
                    raise ValueError("Candidate input hash does not match")
            occupant = find_occupying_run(run_root, root, exclude=destination)
            if occupant is not None:
                raise ValueError(f"Canonical worktree is occupied by {occupant}")
            # Two checks that need the live worktree, which `validate_transition` never reads because it is a pure function over two JSON payloads. Both re-derive `_scope_content_digest` the same way `_autofill` does, so a legitimate candidate (built through `dispatch` or `park`, or copied forward unchanged) always agrees with what is read here, and only a hand-authored value that does not match the actual tree is refused.
            previous_for_scope = _load(destination) if destination.exists() else None
            citation_errors = _new_instruction_citation_errors(previous_for_scope, candidate, root)
            if citation_errors:
                raise Refusal(citation_errors)
            previous_tasks_by_id = {t["id"]: t for t in (previous_for_scope or {}).get("tasks", []) if isinstance(t, dict) and "id" in t}
            for task in candidate.get("tasks", []):
                if not isinstance(task, dict):
                    continue
                old_task = previous_tasks_by_id.get(task.get("id"))
                if old_task is None:
                    continue
                old_status, new_status, scope = old_task.get("status"), task.get("status"), task.get("scope")
                if not isinstance(scope, list):
                    continue
                # A worktree lane is accepted only with its branch merged, or stopped, and the exemption that takes `submit`'s own run needs the child finished as well; a lane is dropped from the record only once its worktree and branch are gone.
                if new_status == "accepted" and old_status != "accepted" and _wl_unstopped(task):
                    lane_branch = _wl_branch_state(root, task["worktree_lane"])
                    if lane_branch != "merged":
                        raise ValueError(_wl_unmerged_message(task["id"], task["worktree_lane"], lane_branch))
                    if _review_mode(candidate) == "final" and task.get("round") == 0 and task.get("latest_verification") == old_task.get("latest_verification"):
                        _, child_lifecycle = _wl_child(destination.parent, task)
                        if child_lifecycle != "completed":
                            raise ValueError(f"{task['id']} takes the lane's submitted verification as its re-run, which needs the child run completed, and it is {child_lifecycle}: re-run the verification path on the merged tree and accept with --verification, or record `lane {task['id']} --stopped`")
                if _wl_launched(old_task) and "worktree_lane" not in task and _wl_present(root, old_task["worktree_lane"]):
                    raise ValueError(f"{task['id']} drops its worktree lane while the lane's worktree {old_task['worktree_lane']['worktree']} or branch {old_task['worktree_lane']['branch']} is present: remove it first, under the removal rule")
                # A toss that succeeded and was never recorded is a child running in a worktree no state names, so a task holding only the intent record does not leave `implementing` (park, submit) while its `.toss` carries the worktree and the handle: the launch is recorded first.
                if old_status == "implementing" and new_status != "implementing" and isinstance(task.get("worktree_lane"), dict) and not _wl_launched(task):
                    toss_path = destination.parent / "lanes" / f"{task['id']}.toss"
                    try:
                        printed = _parse_toss_output(toss_path.read_text()) if toss_path.is_file() else {}
                    except (OSError, UnicodeError):
                        printed = {}
                    if printed.get("worktree") and printed.get("handle") and Path(printed["worktree"]).is_dir():
                        raise ValueError(f"{task['id']} cannot leave implementing while {toss_path.name} records a launched child ({printed['handle']} in {printed['worktree']}) that the state does not: run `lane {task['id']} --toss-output {toss_path}` first")
                # A stop records what the child's run was when the lead gave the lane up, and a hand checkpoint is held to the reading the command takes: never over a child still `active` or not yet started, and never naming another lifecycle than the one on disk.
                if _wl_launched(task) and _wl_launched(old_task) and "stopped" in task["worktree_lane"] and "stopped" not in old_task["worktree_lane"]:
                    _, live_lifecycle = _wl_child(destination.parent, task)
                    recorded = task["worktree_lane"]["stopped"].get("child_lifecycle")
                    if live_lifecycle in {"active", "unstarted"} or live_lifecycle != recorded:
                        raise ValueError(f"{task['id']} records a stop with child_lifecycle {recorded!r} while the child run reads {live_lifecycle!r}: a lane is stopped once its child is no longer active or unstarted, with the lifecycle on disk")
                    live_tip = _wl_tip(root, task["worktree_lane"]["branch"])
                    if task["worktree_lane"]["stopped"].get("branch_tip") != live_tip:
                        raise ValueError(f"{task['id']} records a stop with branch_tip {task['worktree_lane']['stopped'].get('branch_tip')!r} while the branch is at {live_tip!r}: the stop names the commit that was left unmerged")
                # A `reconfirm --verification` entry is a run on the scope as it stands now, so the fingerprint it names is the live one; an accepted task's own scope fingerprint stays sealed at its acceptance, which a later commit moves past.
                if old_status == "accepted" and new_status == "accepted" and isinstance(task.get("acceptance"), dict) and isinstance(old_task.get("acceptance"), dict):
                    held = old_task["acceptance"].get("reconfirmed") if isinstance(old_task["acceptance"].get("reconfirmed"), list) else []
                    now_entries = task["acceptance"].get("reconfirmed") if isinstance(task["acceptance"].get("reconfirmed"), list) else []
                    if len(now_entries) > len(held) and now_entries[:len(held)] == held:
                        live_scope = worktree_fingerprint(root, list(scope))["fingerprint"]
                        for entry in now_entries[len(held):]:
                            stale = [item.get("command") for item in (entry.get("verification") if isinstance(entry, dict) and isinstance(entry.get("verification"), list) else []) if isinstance(item, dict) and item.get("worktree_fingerprint") != live_scope]
                            if stale:
                                raise ValueError(f"{task['id']} reconfirmed entry names a fingerprint other than the scope's current one for {', '.join(map(str, stale))}; run the verification on the tree as it stands")
                # `_autofill` already seals a fresh `dispatch_scope_fingerprint` on every `pending -> implementing` candidate that leaves the field unset, so by the time a candidate reaches here it always carries one; this only re-checks a value the candidate supplied explicitly, and it must be exactly what this checkpoint computes -- nothing else -- so a candidate cannot forge a seal or carry one held over from a stale read. A task carrying no seal at all is a different fact about a *later* checkpoint: case (c) is a task already `implementing` in a state written before the field existed, which cannot park from a write-active status, not a task dispatching now.
                if old_status == "pending" and new_status == "implementing" and task.get("dispatch_scope_fingerprint") is not None:
                    fresh = _scope_content_digest(root, scope)
                    if fresh != task["dispatch_scope_fingerprint"]:
                        raise ValueError(f"{task['id']} dispatch_scope_fingerprint does not match the scope's content at this checkpoint")
                # A line citation needs the file itself, and the line must fall inside the content as it is now. For a path in the scope the seal check above has just tied that content to the sealed one; a tracked path outside the scope has no seal, and is read only as it stands at this checkpoint. A symlink has no lines of its own to cite.
                if old_status == "pending" and new_status == "implementing" and isinstance(task.get("lead_citations"), list):
                    dispatched_seal = task.get("dispatch_scope_fingerprint")
                    for citation in task["lead_citations"]:
                        cited_path, cited_line = _split_citation(citation) if isinstance(citation, str) else ("", None)
                        # A citation records what the lead read and not what it changes, so a file outside the scope is cited when git tracks it and the worktree still holds it; one inside the scope is a key of the seal, which already tells it from a directory and from an ignored file. An untracked file outside the scope is not the repository's, and a path that is not a file has no content to have read.
                        if isinstance(dispatched_seal, dict) and cited_path not in dispatched_seal:
                            cited_on_disk = root / cited_path
                            tracked = _git_bytes(root, ["ls-files", "--cached", "-z", "--", f":(literal){cited_path}"]) == cited_path.encode() + b"\0"
                            if not tracked or not (cited_on_disk.is_file() or cited_on_disk.is_symlink()):
                                raise ValueError(f"{task['id']} citation {citation!r} is neither a file inside the task's scope nor a file git tracks in the worktree; a directory, an ignored or untracked file outside the scope, and a file that does not exist cannot be cited")
                        if cited_line is None:
                            continue
                        cited_file = root / cited_path
                        if cited_file.is_symlink():
                            raise ValueError(f"{task['id']} citation {citation!r} names a symlink, which has no lines to cite")
                        if not cited_file.is_file():
                            raise ValueError(f"{task['id']} citation {citation!r} names a file that does not exist")
                        lines = _line_count(cited_file.read_bytes())
                        if not 1 <= cited_line <= lines:
                            raise ValueError(f"{task['id']} citation {citation!r} is outside the file's {lines} lines")
                # `implementing | correcting -> parked` leaves on either of two routes; `validate_transition` already refused a task with no seal, or a legacy-shaped one, to compare against. The first route -- the scope's actual content matches what `dispatch` sealed everywhere -- needs nothing from HEAD at all, so it is checked first and stays cheap: when it holds, `parked.route` and `parked.diverged_paths` must not appear either, since a scope that matches its seal outright never diverged from anything to report and a candidate carrying them anyway is claiming a route it never took. Only once the seal comparison fails somewhere does the second route get asked, and it is asked per path, not of the whole scope: the seal answers "this task did not write here" and `_scope_head_status` (whose docstring carries the argument for why HEAD-clean is a sound second answer) answers "whatever is here is already accepted", and either answer clears a path on its own -- a path is evidence of unaccepted work only where it fails both. That is why an untracked path the seal already holds unchanged -- present at dispatch, never touched since -- never blocks: it clears on the seal answer alone and the HEAD question is never asked of it. `route` still carries only the one value even though the check is now per path, because there is still only one further question a failed seal comparison can raise -- clean against HEAD -- asked over however many paths did not clear the seal; nothing about answering it per path adds a second kind of route, only a narrower set of paths the question is asked over. Neither route holding is the only refusal, and it names only the paths that actually block -- diverging from the seal and not clean against HEAD -- not every path that merely diverges, and, since a plain `git diff` stays silent over a new untracked file, which of those blocking paths are untracked rather than modified.
                if new_status == "parked" and old_status in {"implementing", "correcting"}:
                    dispatched_scope = old_task.get("dispatch_scope_fingerprint")
                    if isinstance(dispatched_scope, dict) and not _is_legacy_dispatch_seal(dispatched_scope):
                        differing = _scope_digest_diff(_scope_content_digest(root, scope), dispatched_scope)
                        parked_info = task.get("parked")
                        recorded_route = parked_info.get("route") if isinstance(parked_info, dict) else None
                        recorded_diverged = parked_info.get("diverged_paths") if isinstance(parked_info, dict) else None
                        if differing:
                            # `_scope_head_status` is still read over the whole scope -- it has no notion of "the paths that diverged" to read it over -- but what blocks is only the intersection with `differing`: a path outside `differing` still matches its sealed content, so whatever `git` says about it answers a question this park is not asking.
                            modified_now, untracked_now = _scope_head_status(root, scope)
                            blocking_modified = sorted(set(differing) & set(modified_now))
                            blocking_untracked = sorted(set(differing) & set(untracked_now))
                            if blocking_modified or blocking_untracked:
                                blocking = sorted(set(blocking_modified) | set(blocking_untracked))
                                detail = (
                                    f"{task['id']} cannot park from {old_status}: {', '.join(blocking)} still differs "
                                    f"from its dispatch content, and is not clean against HEAD either"
                                )
                                if blocking_untracked:
                                    detail += f" ({', '.join(blocking_untracked)} untracked)"
                                raise ValueError(detail)
                            # The second route held: no path that diverged from the seal is still dirty against HEAD. `parked.route` and `parked.diverged_paths` must name it and every path this checkpoint's own fresh read of the tree just found diverging -- not merely the ones that were briefly dirty and are now committed clean -- so a hand-authored candidate can neither claim this route over a seal it did not actually clear nor forge which paths it names.
                            if recorded_route != "clean_against_head" or recorded_diverged != differing:
                                raise ValueError(
                                    f"{task['id']} parks clean against HEAD but its parked.route and parked.diverged_paths "
                                    f"do not record that route and {', '.join(differing)}"
                                )
                        # The seal matched outright: nothing diverged from it, so `parked.route` and `parked.diverged_paths` have nothing to report and a candidate carrying either one is forging a second route it never needed and never took.
                        elif recorded_route is not None or recorded_diverged is not None:
                            raise ValueError(
                                f"{task['id']} parks with its scope matching its dispatch seal outright; "
                                f"parked.route and parked.diverged_paths must not appear"
                            )
        elif lifecycle == "completed":
            assert root is not None
            actual = worktree_fingerprint(root)["fingerprint"]
            if actual != candidate["worktree"]["final_fingerprint"]:
                raise ValueError(FINGERPRINT_MISMATCH)

    def atomic_write() -> None:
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

    def validate_current_transition() -> None:
        # Read fresh, under the worktree claim below, rather than reusing the pre-lock `_predecessor`:
        # that earlier read is what the revision counter exists to guard against relying on, and a stale
        # `existing_stamps` or `existing_roles` derived from it would carry the same staleness.
        # `existing_roles` is left to auto-compute inside `validate_transition` from this fresh read.
        previous = _load(destination) if destination.exists() else None
        errors = validate_transition(previous, candidate, now)
        if errors:
            raise Refusal(errors)

    def with_hints(check: Callable[[], None]) -> None:
        # The hints are read after `check` has refused, so they are never computed for a candidate that is accepted.
        try:
            check()
        except ValueError as error:
            raise Refusal(error.messages if isinstance(error, Refusal) else [str(error)], hints()) from None

    if root is not None:
        with _worktree_claim(run_root, root) as claim:
            claimed = _claimed_state(claim)
            if claimed is not None and claimed != destination.resolve():
                try:
                    claimed_payload = _load(claimed)
                    claimed_active = claimed_payload.get("lifecycle") in NONTERMINAL_LIFECYCLES
                except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
                    claimed_active = False
                if claimed_active:
                    raise ValueError(f"Canonical worktree is occupied by {claimed}")
            with_hints(validate_current_transition)
            with_hints(validate_external_state)
            atomic_write()
            _record_claim(claim, destination if lifecycle in NONTERMINAL_LIFECYCLES else None)
    else:
        with_hints(validate_current_transition)
        with_hints(validate_external_state)
        atomic_write()


SLUG_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


def mint_run_dir(run_root: Path, slug: str) -> Path:
    """Build the run directory name so the caller does not have to read a clock.

    `run_id` is the directory name, so the lead was left assembling `<YYMMDD-HHMMSS>-<slug>` in
    the shell -- which is a compound command, and a worktree-isolated session refuses those.
    """
    if not SLUG_PATTERN.match(slug):
        raise ValueError("Slug must start alphanumeric and hold only letters, digits, dot, dash, underscore")
    return run_root / f"{datetime.now().astimezone():%y%m%d-%H%M%S}-{slug}"


def _resolve_start_destination(args: Any) -> Path:
    minted = args.run_root is not None or args.slug is not None
    if args.destination is not None and minted:
        raise ValueError("Pass a state.json path or --run-root with --slug, not both")
    if not minted:
        if args.destination is None:
            raise ValueError("start needs a state.json path, or --slug (with --run-root, or alone for the default run root)")
        return args.destination
    if args.slug is None:
        raise ValueError("--run-root and --slug are used together")
    run_root = args.run_root if args.run_root is not None else default_run_root()
    return mint_run_dir(run_root, args.slug) / "state.json"


TASK_AUTHORED_FIELDS = frozenset({
    "id", "title", "scope", "completion_condition", "verification_path", "rationale",
})


def _plan_header_values(text: str, key: str) -> List[str]:
    """The values of every `<key>:` line above the plan's first `## ` heading, in order: the routing lines `toss.sh` writes sit there, and a line of the same name below the heading is plan content."""
    values: List[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            break
        if line.startswith(f"{key}:"):
            values.append(line[len(key) + 1:].strip())
    return values


def _lane_marker_problem(text: str, reference: Path, destination: Path) -> Optional[str]:
    """Why a plan that carries a `final-audit:` line cannot be a worktree lane's plan, or None when it can: the one value is `parent`, the plan names a live `report-to:` (a value starting with `none` is the toss script's word for no waiting session), and its path lies under `<run root>/<X>/lanes/` for a run id `X` other than the one being started, which is where `toss.sh` leaves the parent's `lanes/<task>.md` once it copies it to the same repository-relative path in the child."""
    values = _plan_header_values(text, AUDIT_MARKER_KEY)
    if values != ["parent"]:
        return f"`{AUDIT_MARKER_KEY}:` takes the one value parent and appears once above the plan's first `## ` heading, and this plan has {values!r}"
    report_to = _plan_header_values(text, "report-to")
    if not report_to or not report_to[0] or report_to[0].startswith("none"):
        return f"`{AUDIT_MARKER_KEY}: parent` needs a live `report-to:` line, since the parent waits on this run's report, and this plan has {'report-to: ' + report_to[0] if report_to else 'none'}"
    run_root = destination.parent.parent.resolve()
    try:
        relative = reference.resolve().relative_to(run_root)
    except ValueError:
        return f"`{AUDIT_MARKER_KEY}: parent` is honoured only for a plan under {run_root}/<parent run id>/lanes/, and {reference} is not under {run_root}"
    parts = relative.parts
    if len(parts) < 3 or parts[1] != "lanes":
        return f"`{AUDIT_MARKER_KEY}: parent` is honoured only for a plan under {run_root}/<parent run id>/lanes/, and {reference} is at {'/'.join(parts)}"
    if parts[0] == destination.parent.name:
        return f"`{AUDIT_MARKER_KEY}: parent` names another run as the parent, and {reference} is under this run's own id {parts[0]}"
    return None


def _load_tasks(path: Path) -> List[Dict[str, Any]]:
    """The ledger the lead writes, and the five fields per task it does not.

    `task-ledger-template.md` shows an eleven-field task, six of which are the lead's and five of
    which are a run's opening position -- pending, round zero, no verification, no findings, no
    acceptance. Copying those five per task was the shape a first checkpoint had to get exactly
    right before anything else could happen.
    """
    payload = json.loads(path.read_text())
    if isinstance(payload, dict) and "tasks" in payload:
        payload = payload["tasks"]
    if not isinstance(payload, list) or not payload:
        raise ValueError("Tasks must be a non-empty JSON array, or an object carrying one under `tasks`")
    tasks: List[Dict[str, Any]] = []
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise ValueError(f"Task {index} must be an object")
        missing = sorted(TASK_AUTHORED_FIELDS - set(item))
        unexpected = sorted(set(item) - TASK_AUTHORED_FIELDS)
        if missing or unexpected:
            raise ValueError(
                f"Task {item.get('id', index)} must carry exactly {sorted(TASK_AUTHORED_FIELDS)}"
                + (f"; missing {missing}" if missing else "")
                + (f"; unexpected {unexpected}" if unexpected else "")
            )
        tasks.append({**item, "status": "pending", "round": 0,
                      "latest_verification": [], "unresolved_findings": [], "acceptance": None,
                      "scope_fingerprint": AUTO})
    return tasks


def start(destination: Path, kind: str, reference: Optional[Path], summary: Optional[str],
          declared_status: Optional[str], worktree: Path, tasks_path: Path,
          next_action: Optional[str], primed: bool = False, max_rounds: Optional[int] = None,
          flow: Optional[Dict[str, Any]] = None, executor: Optional[str] = None,
          review: str = "final") -> None:
    if review not in REVIEW_MODES:
        raise ValueError(f"--review takes one of {', '.join(REVIEW_MODES)}, not {review!r}")
    if destination.exists():
        raise ValueError(f"{destination} already exists; a run is started once")
    root, common = canonical_worktree(worktree)
    audit_by: Optional[str] = None
    if kind == "plan":
        if reference is None:
            raise ValueError("A plan input needs --input <path>")
        if summary is not None:
            raise ValueError("A plan input carries no --summary; the reference is the input")
        plan_bytes = reference.read_bytes()
        digest = _sha256_bytes(plan_bytes)
        reference_value: Optional[str] = str(reference)
        summary_value: Optional[str] = None
        plan_text = plan_bytes.decode("utf-8", errors="replace")
        if _plan_header_values(plan_text, AUDIT_MARKER_KEY):
            problem = _lane_marker_problem(plan_text, reference, destination)
            if problem is not None:
                raise ValueError(problem)
            audit_by = "parent"
    else:
        if summary is None:
            raise ValueError("A brief input needs --summary <text>")
        if reference is not None:
            raise ValueError("A brief input carries no --input; the summary is the input")
        digest = _sha256_bytes(summary.encode("utf-8"))
        reference_value, summary_value = None, summary
    tasks = _load_tasks(tasks_path)
    candidate = {
        "schema_version": SCHEMA_VERSION,
        "revision": AUTO,
        "workflow": "execute",
        "run_id": destination.parent.name,
        "lifecycle": "active",
        "input": {"kind": kind, "reference": reference_value, "summary": summary_value,
                  "sha256": digest, "declared_status": declared_status},
        "worktree": {"root": str(root), "git_common_dir": str(common),
                     "baseline": AUTO, "observed": AUTO},
        "phase": "initializing",
        "tasks": tasks,
        "current_task_id": tasks[0]["id"],
        "current_round": 0,
        "latest_verification": [],
        "unresolved_findings": [],
        "final_audit": [],
        "next_action": next_action or f"dispatch {tasks[0]['id']} to an Executor",
    }
    if primed:
        candidate["primed"] = True
    if max_rounds is not None:
        candidate["max_rounds"] = max_rounds
    if executor is not None:
        candidate["executor"] = executor
    candidate["review"] = review
    if audit_by is not None:
        candidate["audit_by"] = audit_by
    if flow is not None:
        candidate["flow"] = flow
    _promote(destination, candidate)


def amend(destination: Path, reason: str, summary: Optional[str], next_action: Optional[str]) -> None:
    from datetime import datetime
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if not reason.strip():
        raise ValueError("An amendment needs a reason")
    input_value = state.get("input", {})
    candidate = copy.deepcopy(state)
    if input_value.get("kind") == "plan":
        if summary is not None:
            raise ValueError("A plan input is amended by editing the plan; there is no --summary")
        reference = Path(input_value["reference"])
        if not reference.is_file():
            raise ValueError(f"Plan input {reference} is not a file")
        plan_bytes = reference.read_bytes()
        digest = _sha256_bytes(plan_bytes)
        # The marker is read once, at `start`, and fixed for the run, so an amendment that adds it to a run that has none, or takes it from one that has it, would leave the plan and the run disagreeing about who audits.
        marked = bool(_plan_header_values(plan_bytes.decode("utf-8", errors="replace"), AUDIT_MARKER_KEY))
        if marked != ("audit_by" in state):
            raise ValueError(f"The amended plan {'carries' if marked else 'no longer carries'} the `{AUDIT_MARKER_KEY}:` marker, and this run {'does not hold' if marked else 'holds'} audit_by, which is fixed at start: put the marker back as it was, or start another run")
    else:
        if summary is None:
            raise ValueError("A brief input is amended with --summary <new text>")
        digest = _sha256_bytes(summary.encode("utf-8"))
        candidate["input"]["summary"] = summary
    if digest == input_value.get("sha256"):
        raise ValueError("Input is unchanged; nothing to amend")
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    candidate["input"]["sha256"] = digest
    candidate["input"]["amendments"] = list(input_value.get("amendments") or []) + [{
        "at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "reason": reason.strip(),
        "from": input_value.get("sha256"),
        "to": digest,
    }]
    accepted_ids = sorted(
        task.get("id") for task in candidate.get("tasks", [])
        if isinstance(task, dict) and task.get("status") == "accepted"
    )
    if accepted_ids and _review_mode(state) == "final":
        default_next = f"re-confirm {', '.join(accepted_ids)} against the amended plan: re-run each task's verification path and record it with reconfirm <task> --verification <file>, or dispatch one fresh independent lane and record it with reconfirm --lanes"
    elif accepted_ids:
        default_next = f"re-confirm {', '.join(accepted_ids)} against the amended plan: one fresh independent lane, recorded with reconfirm"
    else:
        default_next = "reassess the remaining tasks against the amended input, then continue"
    candidate["next_action"] = next_action or default_next
    _promote(destination, candidate)


def _named_tasks(state: Dict[str, Any], task_ids: List[str]) -> Dict[str, Dict[str, Any]]:
    by_id = {task["id"]: task for task in state.get("tasks", []) if isinstance(task, dict) and "id" in task}
    unknown = [task_id for task_id in task_ids if task_id not in by_id]
    if unknown:
        raise ValueError(f"no such task: {', '.join(unknown)}")
    if len(set(task_ids)) != len(task_ids):
        raise ValueError("a task is named twice")
    return by_id


DELEGATION_REFUSAL = ("this run was started with --executor lead, so the lead implements a task itself (`dispatch <task> --lead --cite <path>`); "
                      "delegate it to a native executor only when its scope is disjoint from other work that runs at the same time, "
                      "and say what runs beside it with `--delegated-because <reason>`")


# The statuses in which a task's scope is actually being written. `verifying` and `reviewing` are write-active for scope collisions, but nothing is written in them: a task waiting for its re-run or its reviewers is no partner for a delegation.
BEING_WRITTEN_STATUSES = frozenset({"implementing", "correcting"})


def _refuse_sequential_delegation(state: Dict[str, Any], task_ids: List[str]) -> None:
    """A delegation on a lead run pays only through concurrency, so one is refused unless something is written beside it.

    That holds when the dispatch names two or more tasks, or when another task is being written (`implementing` or `correcting`): the lead's own task or another delegate in flight. A task waiting in `verifying` or `reviewing` does not count, or a lead could pipeline one delegation per task by accepting each task only after dispatching the next. Whether the scopes meet is the checkpoint's collision check, which runs after this and names the paths. A task that merely could run beside it does not count, since a lead could then delegate every task of a disjoint plan one at a time; and a forecast that the task would crowd the lead's context is not a ground, because nothing can check it and every large task can claim it.
    """
    if len(task_ids) > 1:
        return
    if any(task.get("status") in BEING_WRITTEN_STATUSES and task.get("id") not in task_ids for task in state.get("tasks", []) if isinstance(task, dict)):
        return
    raise ValueError(f"nothing is being written beside {task_ids[0]}: no other task is implementing or correcting and the dispatch names one task. "
                     f"A delegation on a --executor lead run is for concurrent work only, so implement it with `dispatch {task_ids[0]} --lead --cite <path>`, "
                     f"or dispatch the task you will write beside it first, or name two disjoint tasks in one delegated dispatch")


def _lane_plan_checks(destination: Path, state: Dict[str, Any], task_ids: List[str], lead: bool, delegated_because: Optional[str]) -> None:
    """What `dispatch --lane-plan` refuses before it reads anything else: a lane is a delegated task of a lead run, one at a time, whose child reports back to this terminal, and a child's own run opens no lanes."""
    if lead:
        raise ValueError("--lane-plan hands the task to a child session, so the task is delegated: drop --lead")
    if state.get("executor") != "lead":
        raise ValueError("this run was not started with --executor lead, so there is no lane to hand a task to: --lane-plan is for a lead run")
    if "audit_by" in state:
        raise ValueError("this run is itself a worktree lane (audit_by), and lanes do not nest: --lane-plan is refused")
    if len(task_ids) != 1:
        raise ValueError("--lane-plan takes exactly one task, since one lane plan is one child")
    if not (delegated_because or "").strip():
        raise ValueError("--lane-plan needs --delegated-because <reason>: a lane is a delegated task, and the reason is what the receipt keeps")
    if not os.environ.get("ORCA_TERMINAL_HANDLE", "").strip():
        raise ValueError("ORCA_TERMINAL_HANDLE is not set, so this session is not an Orca terminal and the child's report would reach no one: run the lead inside an Orca terminal")


def _lane_plan_prepare(destination: Path, state: Dict[str, Any], task_id: str, lane_plan: Path) -> Dict[str, Any]:
    """Read the lane plan `dispatch --lane-plan` names and everything the checkpoint and its next action depend on, writing nothing: the record `{plan, plan_sha256}`, the files a re-dispatch moves aside, the notices, and the toss command with the next worktree name.
    The plan is a file directly under `<run dir>/lanes/`, inside the run's worktree at a path `toss.sh` accepts (it goes into a one-line prompt), carrying `final-audit: parent` above its first `## ` heading."""
    run_dir = destination.parent.resolve()
    lanes_dir = run_dir / "lanes"
    resolved = lane_plan.resolve()
    if resolved.parent != lanes_dir:
        raise ValueError(f"the lane plan must be a file directly under {lanes_dir}/, and {lane_plan} is not; the child reads it from there and the run's fingerprint never sees it")
    if not resolved.is_file():
        raise ValueError(f"the lane plan {lane_plan} is not a file")
    root = Path(state["worktree"]["root"])
    try:
        relative = resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        raise ValueError(f"the lane plan {resolved} is not inside the run's worktree {root}, and toss.sh copies a document by its repository-relative path") from None
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", relative):
        raise ValueError(f"toss.sh refuses the lane plan's repository-relative path {relative!r}: it must be plain ASCII without spaces, since it goes into a one-line prompt")
    plan_bytes = resolved.read_bytes()
    if _plan_header_values(plan_bytes.decode("utf-8", errors="replace"), AUDIT_MARKER_KEY) != ["parent"]:
        raise ValueError(f"the lane plan {lane_plan} carries no `{AUDIT_MARKER_KEY}: parent` line above its first `## ` heading, so its run would not know its final audit is this run's")
    existing = [name for name in (f"{task_id}.toss", f"{task_id}.toss.part") if (lanes_dir / name).exists()]
    attempts = _wl_plan_attempts(lanes_dir, task_id)
    k = attempts + 1 if existing else attempts
    name = _wl_name(destination.parent.name, task_id, k + 1)
    notices: List[str] = []
    status = _wl_git(root, ["status", "--porcelain", "--untracked-files=no"])
    changed = [line[3:] for line in status.stdout.splitlines()] if status is not None and status.returncode == 0 else []
    if changed:
        notices.append(f"notice: the child starts from the last commit, so these tracked paths with uncommitted changes are not in it: {', '.join(changed)}")
    ignored = _wl_git(root, ["check-ignore", "-q", str(run_dir / "state.json")])
    if ignored is not None and ignored.returncode == 1:
        notices.append(f"notice: git does not ignore {run_dir}, so a commit in the child must stage only the task's scope paths and never .agents/kein/runs/")
    return {"record": {"plan": relative, "plan_sha256": _sha256_bytes(plan_bytes)}, "moves": [(lanes_dir / n, lanes_dir / f"{n}.superseded-{k}") for n in existing], "notices": notices, "name": name,
            "command": _wl_toss_command(run_dir, task_id, resolved, name, _review_mode(state)), "lanes_dir": lanes_dir}


def dispatch(destination: Path, task_ids: List[str], next_action: Optional[str], lead: bool = False, cites: Optional[List[str]] = None, delegated_because: Optional[str] = None, lane_plan: Optional[Path] = None) -> None:
    """`pending -> implementing`, sealing `dispatch_scope_fingerprint` before any executor is dispatched.

    This command is the seal: it reads the worktree and writes the checkpoint synchronously, and only once it has returned does the lead tell an executor to start writing that task's scope. Nothing else orders those two events, so a lead that dispatches the executor first and runs this afterward has already broken the guarantee -- the ledger contract states the order because the state machine cannot enforce it from here.

    `lead` takes one task the lead implements itself, on a run started with `--executor lead`, and records `cites` on it as `lead_citations`; whether each citation is a file inside the task's scope or one git tracks in the worktree is the checkpoint's validation, which this builder runs.

    On a run started with `--executor lead` a task dispatched without `--lead` is delegated, and `delegated_because` is the reason, required there and stored on the task; on any other run it is refused, as `--lead` is. A delegation there is refused unless it names two or more tasks or another task is being written (`_refuse_sequential_delegation`).
    """
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if lane_plan is not None:
        _lane_plan_checks(destination, state, task_ids, lead, delegated_because)
    citations: List[str] = []
    if cites and not lead:
        raise ValueError("--cite is only for a task dispatched with --lead")
    reason = None
    if delegated_because is not None:
        if lead:
            raise ValueError("--delegated-because is for a delegated task, not one the lead implements with --lead")
        if state.get("executor") != "lead":
            raise ValueError("this run was not started with --executor lead, so there is no default to delegate against: dispatch without --delegated-because")
        reason = delegated_because.strip()
    if not lead and state.get("executor") == "lead" and not reason:
        raise ValueError(DELEGATION_REFUSAL)
    if lead:
        if len(task_ids) != 1:
            raise ValueError("--lead takes exactly one task, so the citations bind to that task")
        if state.get("executor") != "lead":
            raise ValueError("this run was not started with --executor lead, so the task is delegated: dispatch it without --lead")
        if not cites:
            raise ValueError("--lead needs at least one --cite <path[:line]> of a file you read, in the task's scope or tracked in the worktree; with none, delegate the task instead")
        for cite in cites:
            while cite.startswith("./"):
                cite = cite[2:]
            if not cite.strip():
                raise ValueError("a --cite must not be empty")
            if cite in citations:
                raise ValueError(f"--cite {cite!r} is given twice")
            citations.append(cite)
    by_id = _named_tasks(state, task_ids)
    for task_id in task_ids:
        status = by_id[task_id].get("status")
        if status != "pending":
            raise ValueError(f"{task_id} is {status}; only a pending task can be dispatched")
    _refuse_unreadable_scope([by_id[task_id] for task_id in task_ids])
    if reason:
        _refuse_sequential_delegation(state, task_ids)
    root = Path(state["worktree"]["root"])
    prepared = _lane_plan_prepare(destination, state, task_ids[0], lane_plan) if lane_plan is not None else None
    for task_id in task_ids:
        for entry in by_id[task_id]["scope"]:
            if not _scope_parts(entry):
                continue
            if not _git_bytes(root, ["ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", f":(literal){entry}"]).strip(b"\0"):
                print(f"warning: {task_id} scope entry {entry!r} matches no tracked or untracked path yet; fine if the task creates it, otherwise the scope fingerprint will not move", file=sys.stderr)
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    if candidate.get("phase") == "initializing":
        candidate["phase"] = "task"
    for task in candidate["tasks"]:
        if task.get("id") in task_ids:
            task["status"] = "implementing"
            task["dispatch_scope_fingerprint"] = AUTO
            task.pop("lead_citations", None)
            task.pop("delegated_because", None)
            task.pop("worktree_lane", None)
            if citations:
                task["lead_citations"] = citations
            if reason:
                task["delegated_because"] = reason
            if prepared is not None:
                task["worktree_lane"] = prepared["record"]
    if prepared is not None:
        default_next = (f"toss the lane, then record it and end the turn: {prepared['command']}; then `ocs state execute lane {task_ids[0]} --toss-output {prepared['lanes_dir'] / (task_ids[0] + '.toss')}`; "
                        f"when the child reports, take reconcile's action for the lane")
    else:
        default_next = f"await verification for {', '.join(task_ids)}"
    candidate["next_action"] = next_action or default_next
    _promote(destination, candidate)
    if prepared is not None:
        # Moved aside only once the checkpoint is written, so a refused dispatch leaves an earlier toss where it was.
        for source, target in prepared["moves"]:
            os.replace(source, target)
        for notice in prepared["notices"]:
            print(notice, file=sys.stderr)


def _parse_toss_output(text: str) -> Dict[str, str]:
    """The `worktree:`, `handle:`, `report-to:` and `document:` lines `toss.sh` prints, the first of each."""
    found: Dict[str, str] = {}
    for line in text.splitlines():
        key, separator, value = line.partition(":")
        if separator and key in {"worktree", "handle", "report-to", "document"} and key not in found:
            found[key] = value.strip()
    return found


def lane_record(destination: Path, task_id: str, toss_output: Optional[Path], stopped: bool, reason: Optional[str], discard: bool, next_action: Optional[str]) -> None:
    """The two records a worktree lane gets after `dispatch --lane-plan`, each its own checkpoint that changes nothing else on the task.
    `--toss-output <file>` is the launch: the file `ocs toss` printed, from which `worktree:`, `handle:` and `report-to:` are read, and the branch of the new worktree and the commit the child started from are read from git. It is taken once, on an implementing task that holds the intent record and no launch yet, and refuses a `report-to:` that starts with `none`, since a child that reports to no one leaves the parent waiting for good.
    `--stopped --reason <text> [--discard]` records that the lane's work will not be merged as it stands: `{at, reason, child_lifecycle, branch_tip}` on an implementing or correcting task, with `discard: true` when the lead means to drop what it committed. It is refused while the child run is `active` or `unstarted`, read as reconcile reads it, since a child still working has to be waited on or aborted first. A stopped lane, parked or accepted, takes the command again only to add `--discard`."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if state.get("lifecycle") != "active":
        raise ValueError(f"The run's lifecycle is {state.get('lifecycle')}, and lane needs an active one: clear it with a hand-written checkpoint first")
    if (toss_output is None) == (not stopped):
        raise ValueError("lane takes exactly one of --toss-output <file> (record the launch) and --stopped --reason <text> (record that the lane's work will not be merged)")
    if not stopped and (reason is not None or discard):
        raise ValueError("--reason and --discard go with --stopped")
    task = _named_tasks(state, [task_id])[task_id]
    lane = task.get("worktree_lane")
    if not isinstance(lane, dict):
        raise ValueError(f"{task_id} holds no worktree lane: record the intent with `dispatch {task_id} --delegated-because <reason> --lane-plan <path>` first")
    root = Path(state["worktree"]["root"])
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    target = next(item for item in candidate["tasks"] if item.get("id") == task_id)
    if toss_output is not None:
        if _wl_launched(task):
            raise ValueError(f"{task_id}'s lane is already launched into {lane['worktree']}; the launch is recorded once")
        if task.get("status") != "implementing":
            raise ValueError(f"{task_id} is {task.get('status')}; a launch is recorded on an implementing task")
        printed = _parse_toss_output(toss_output.read_text())
        for key in ("worktree", "handle", "report-to"):
            if not printed.get(key):
                raise ValueError(f"{toss_output} has no `{key}:` line: it is not the output of a toss that exited 0")
        if printed.get("document") and printed["document"] != lane["plan"]:
            raise ValueError(f"the toss output is for {printed['document']}, not {task_id}'s lane plan {lane['plan']}: record the output of the toss this dispatch named")
        if printed["report-to"].startswith("none"):
            raise ValueError(f"the toss reports to {printed['report-to']!r}, so the child's report would reach no one: toss from an Orca terminal (ORCA_TERMINAL_HANDLE) and record the new output")
        worktree = Path(printed["worktree"])
        if not worktree.is_dir():
            raise ValueError(f"the toss output names the worktree {worktree}, which is not a directory")
        branch_result = _wl_git(worktree, ["branch", "--show-current"])
        branch = branch_result.stdout.strip() if branch_result is not None and branch_result.returncode == 0 else ""
        if not branch:
            raise ValueError(f"{worktree} has no branch checked out, so there is no lane branch to merge")
        base_result = _wl_git(root, ["merge-base", "HEAD", f"refs/heads/{branch}"])
        base_commit = base_result.stdout.strip() if base_result is not None and base_result.returncode == 0 else ""
        if not _valid_oid(base_commit):
            raise ValueError(f"cannot find the commit the lane branch {branch} started from in {root}")
        target["worktree_lane"] = {**lane, "worktree": str(worktree.resolve()), "branch": branch, "base_commit": base_commit, "handle": printed["handle"],
                                   "tossed_at": datetime.now().astimezone().isoformat(timespec="seconds")}
        candidate["next_action"] = next_action or f"{task_id}'s child was launched as {printed['handle']} in {worktree}: end the turn and wait for its report, taking reconcile's action for the lane when it arrives or the handle is gone"
        _promote(destination, candidate)
        return
    if not _wl_launched(task):
        raise ValueError(f"{task_id}'s lane is not launched, so there is nothing to stop: record the launch with `lane {task_id} --toss-output <file>`, or withdraw the task")
    existing = lane.get("stopped")
    if existing is not None:
        if not discard or existing.get("discard") is True:
            raise ValueError(f"{task_id}'s lane is already stopped" + ("" if discard else ": it takes the command again only to add --discard"))
        target["worktree_lane"] = {**lane, "stopped": {**existing, "discard": True}}
        candidate["next_action"] = next_action or f"{task_id}'s lane is discarded: remove it (copy the child's receipt, `orca worktree rm`, `git branch -d`) and continue"
        _promote(destination, candidate)
        return
    if not (reason or "").strip():
        raise ValueError("--stopped needs --reason <text>")
    if task.get("status") not in {"implementing", "correcting"}:
        raise ValueError(f"{task_id} is {task.get('status')}; a lane is stopped on an implementing or correcting task")
    _, lifecycle = _wl_child(destination.parent, task)
    if lifecycle in {"active", "unstarted"}:
        wait = "wait for its report, or abort its run with `ocs state execute abort <child state.json> --reason <text>` once its terminal is gone" if lifecycle == "active" else "wait for it to start, or when its terminal is gone and its branch holds no commit beyond the base, remove the worktree, after which the lane reads missing"
        raise ValueError(f"{task_id}'s child is {lifecycle}, so its lane is not stopped yet: {wait}")
    record: Dict[str, Any] = {"at": datetime.now().astimezone().isoformat(timespec="seconds"), "reason": reason.strip(), "child_lifecycle": lifecycle, "branch_tip": _wl_tip(root, lane["branch"])}
    if discard:
        record["discard"] = True
    target["worktree_lane"] = {**lane, "stopped": record}
    candidate["next_action"] = next_action or f"{task_id}'s lane is stopped ({lifecycle}): park the task, or correct it with a native executor; an acceptance then needs --verification"
    _promote(destination, candidate)


def park(destination: Path, task_ids: List[str], question: str, ref: Optional[str], next_action: Optional[str]) -> None:
    """`pending | implementing | correcting -> parked`. A write-active task parks once every path in its scope is either restored to its dispatch content or, for whichever paths are not, clean against HEAD -- no staged or unstaged modification, and nothing untracked sitting there either. This command does not read the worktree to tell which route applies, or which paths hold either answer; `checkpoint`'s external-state check does that live comparison per path and names the paths still blocking, and both routes, when neither holds for some path."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if not question.strip():
        raise ValueError("park needs --question <text>")
    by_id = _named_tasks(state, task_ids)
    for task_id in task_ids:
        status = by_id[task_id].get("status")
        if status not in {"pending", "implementing", "correcting"}:
            raise ValueError(f"{task_id} is {status}; only a pending, implementing, or correcting task can park")
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    for task in candidate["tasks"]:
        if task.get("id") in task_ids:
            from_status = by_id[task["id"]]["status"]
            task["status"] = "parked"
            parked_record = {"question": question.strip(), "from": from_status, "decision_ref": ref, "at": at}
            # `route` and `diverged_paths` are marked `"auto"` only where a seal comparison could apply at all -- a park leaving `implementing` or `correcting`. This command has no worktree open to read which route the scope will resolve to, or whether either does; `_autofill` fills both from the live tree at the checkpoint that actually promotes this candidate, and drops them again if the scope turns out to match its seal outright.
            if from_status in {"implementing", "correcting"}:
                parked_record["route"] = AUTO
                parked_record["diverged_paths"] = AUTO
            task["parked"] = parked_record
            task["latest_verification"] = []
            task["acceptance"] = None
    candidate["next_action"] = next_action or f"blocked on {ref or question.strip()}: {', '.join(task_ids)} parked"
    _promote(destination, candidate)


def _refuse_lane_present(state: Dict[str, Any], by_id: Dict[str, Dict[str, Any]], task_ids: List[str], verb: str) -> None:
    """`unpark` and `withdraw` of a task whose lane is launched are refused while the lane's worktree or branch is present, so a lane stays on record until its worktree is gone. The refusal names the removal step: remove it when the removal rule holds, otherwise merge what it committed or record the discard first."""
    root = Path(state["worktree"]["root"])
    for task_id in task_ids:
        task = by_id[task_id]
        if not _wl_launched(task):
            continue
        lane = task["worktree_lane"]
        if not _wl_present(root, lane):
            continue
        if _wl_removal_safe(root, lane):
            step = f"remove the lane first: copy the child's receipt to <run dir>/lanes/{task_id}.receipt.json, `orca worktree rm` {lane['worktree']}, then `git branch -d {lane['branch']}` for a branch that remains"
        else:
            step = f"its branch {lane['branch']} holds commits that are not merged: merge what it committed, or record `lane {task_id} --stopped --discard`, then remove the lane (receipt copied, `orca worktree rm`, `git branch -d`)"
        raise ValueError(f"{task_id} cannot be {verb} while its worktree lane is present at {lane['worktree']}: {step}")


def unpark(destination: Path, task_ids: List[str], next_action: Optional[str]) -> None:
    """`parked -> pending`. Drops `parked` and the stale `dispatch_scope_fingerprint`; the task is dispatched again in the ordinary way, so no verification or review is skipped, and its next `dispatch` seals a fresh value rather than carrying one held over from before it parked."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    by_id = _named_tasks(state, task_ids)
    for task_id in task_ids:
        status = by_id[task_id].get("status")
        if status != "parked":
            raise ValueError(f"{task_id} is {status}; only a parked task can be unparked")
    _refuse_lane_present(state, by_id, task_ids, "unparked")
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    for task in candidate["tasks"]:
        if task.get("id") in task_ids:
            # A park that took the second route is the one record that its own work is in the tree; keep what it names before the record goes, so a later withdrawal can see it.
            dropped = task.get("parked") or {}
            if dropped.get("route"):
                task["diverged_paths"] = sorted(set(task.get("diverged_paths") or []) | set(dropped.get("diverged_paths") or []))
            task["status"] = "pending"
            task.pop("parked", None)
            task.pop("dispatch_scope_fingerprint", None)
            task.pop("lead_citations", None)
            task.pop("delegated_because", None)
            task.pop("worktree_lane", None)
    candidate["next_action"] = next_action or f"dispatch {', '.join(task_ids)}"
    _promote(destination, candidate)


def withdraw(destination: Path, task_ids: List[str], reason: str, next_action: Optional[str]) -> None:
    """`pending | parked -> withdrawn`, the terminal end of a task that will never run: one a decision superseded, or one whose work is being re-sequenced behind a task appended after it. The ledger never removes or reorders a task, and `parked` leads only back to `pending`, so without this a task that is never to be dispatched occupies its scope against every task listed after it, and keeps the run from completing, for good.
    Only a task that holds no writes may be withdrawn, which is why `implementing`, `verifying`, `reviewing` and `correcting` are refused: park such a task first. A park has two routes, and only the first leaves nothing behind: a scope that matches its dispatch seal outright was restored, while `parked.route` records a scope that reads clean against HEAD only because the task's own write was committed. A task parked by that second route holds its work in the tree and is refused, since withdrawing it would leave the work in place and drop the record of it; `unpark` keeps that fact on the task as `diverged_paths`, so unparking first does not get around the refusal, and such a task is finished or the run is aborted. The refusal is the checkpoint's own validation, which this builder runs, so a hand-authored candidate meets the same rule. A withdrawn task occupies no scope, counts as done for completion, and is named with its reason in the completed receipt. Its `parked` record, seal and findings-by-verification are dropped, as `unpark` drops them. To keep the work and run it later, append a replacement task at the end of the ledger."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if not reason.strip():
        raise ValueError("withdraw needs --reason <text>")
    by_id = _named_tasks(state, task_ids)
    for task_id in task_ids:
        status = by_id[task_id].get("status")
        if status not in WITHDRAWN_FROM_VALUES:
            raise ValueError(f"{task_id} is {status}; only a pending or parked task can be withdrawn (park a task under way first)")
    _refuse_lane_present(state, by_id, task_ids, "withdrawn")
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    for task in candidate["tasks"]:
        if task.get("id") in task_ids:
            from_status = by_id[task["id"]]["status"]
            task["status"] = "withdrawn"
            task["withdrawn"] = {"reason": reason.strip(), "from": from_status, "at": at}
            task.pop("parked", None)
            task.pop("dispatch_scope_fingerprint", None)
            task.pop("lead_citations", None)
            task.pop("delegated_because", None)
            task.pop("worktree_lane", None)
            task["latest_verification"] = []
            task["acceptance"] = None
    candidate["next_action"] = next_action or f"{', '.join(task_ids)} withdrawn: {reason.strip()}"
    _promote(destination, candidate)


def _load_submitted_verification(path: Path, allow_skipped: bool = False) -> List[Dict[str, Any]]:
    """The commands a lead ran and the exit code of each, as `submit` takes them: a non-empty JSON array of objects with `command` and `exit_code` and nothing else. Everything else a verification record carries is derived by the checkpoint, so the lead types none of it.
    `allow_skipped` is `review --verification` and `reconfirm --verification` on a final run: there an entry may also be `{skipped, reason}`, a `verification_path` entry the lead could not run and why. Anywhere else a skipped record is refused as the wrong shape."""
    payload = json.loads(path.read_text())
    if not isinstance(payload, list) or not payload:
        raise ValueError("The verification file must be a non-empty JSON array of {command, exit_code}")
    for index, item in enumerate(payload):
        if allow_skipped and isinstance(item, dict) and "skipped" in item:
            if set(item) != {"skipped", "reason"}:
                raise ValueError(_field_set_error(f"Verification {index} must carry exactly skipped and reason", item, frozenset({"skipped", "reason"})))
            if not isinstance(item["skipped"], str) or not item["skipped"].strip():
                raise ValueError(f"Verification {index} requires a non-empty skipped entry")
            if not isinstance(item["reason"], str) or not item["reason"].strip():
                raise ValueError(f"Verification {index} skips {item['skipped']!r} with a blank reason; a skipped entry needs the reason it was not run")
            continue
        if not isinstance(item, dict) or set(item) != {"command", "exit_code"}:
            raise ValueError(_field_set_error(f"Verification {index} must carry exactly command and exit_code", item, frozenset({"command", "exit_code"})))
        if not isinstance(item["command"], str) or not item["command"].strip():
            raise ValueError(f"Verification {index} requires a non-empty command")
        if type(item["exit_code"]) is not int:
            raise ValueError(f"Verification {index} requires an integer exit_code")
    return payload


def submit(destination: Path, task_id: str, verification_path: Path, next_action: Optional[str]) -> None:
    """`implementing | correcting | verifying -> verifying -> reviewing` for one task, recording the verification that opens the review, as two checkpoints inside one command.
    The two stay two on purpose: one revision from `implementing` or `correcting` straight to `reviewing` would need edges `TASK_TRANSITIONS` does not have, and a hand-written checkpoint could use them to skip verification. Both go through `_promote`, so the second is refused unless the first left a passing, current verification, which is also what any hand-written checkpoint into `reviewing` is held to in `validate_transition`.
    Each entry written gets `observed_at` read here, when the checkpoint is made, the task's own round, and `"auto"` for the fingerprint, which the checkpoint fills with the task's scope fingerprint at that moment. The run-level `latest_verification` is left as it was: `validate_state` holds a non-empty one to the whole tree's current fingerprint at every nonterminal checkpoint, so one written here would go stale on the next write anywhere in the tree and refuse it. `current_task_id`, `current_round` and `phase` are set, and `next_action` defaults to the instruction `reconcile` will return word for word: await the review of this task and this round.
    A task already `verifying` is accepted so a verification that failed can be submitted again; its self-loop is the edge that allows it. A red result, any non-zero `exit_code` (a negative one included), records the task in `verifying` and stops there: the review is not opened, no correction round opens, and the command exits non-zero saying so. A task in any other status is refused before anything is written.
    `--next` is recorded where the run rests: on a red result at the first checkpoint, on a green one only at the second. The first checkpoint of a green submit always carries `submit <task> again: ...`, so a second checkpoint that is refused leaves a `next_action` that tells the lead to submit again and not the `--next` text meant for a review that never opened.
    What `submit` leaves alone is what the checkpoints it runs then hold the state to. It touches no run-level `latest_verification` and no `final_audit` verdicts, and no finding except at the last round `--max-rounds` allows, where the second checkpoint drops the task's blocking findings (the previous round's correction brief, which the validator would otherwise refuse on a `reviewing` task at the bound) and names each on stderr; it sets `phase` to `task` without touching `lifecycle`. So a run-level `latest_verification` that no longer matches the tree, retained `final_audit` verdicts, or a `blocked` or `interrupted` lifecycle makes a checkpoint refuse with the validator's own message ('Verification does not match the current worktree fingerprint', 'Post-audit mutation must clear final audit verdicts', 'Blocked lifecycle requires blocked phase', 'Interrupted lifecycle requires interrupted phase'). A hand-written checkpoint clears those first. When it is the second checkpoint that is refused, the task stays `verifying` with its green verification and the saved `next_action` says to submit again; when it is the first, nothing is written."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    by_id = _named_tasks(state, [task_id])
    status = by_id[task_id].get("status")
    if status not in {"implementing", "verifying", "correcting"}:
        raise ValueError(f"{task_id} is {status}; only an implementing, verifying, or correcting task can be submitted")
    commands = _load_submitted_verification(verification_path)
    round_number = by_id[task_id].get("round")
    at = datetime.now().astimezone().isoformat(timespec="seconds")

    def entries() -> List[Dict[str, Any]]:
        return [{"command": item["command"], "exit_code": item["exit_code"], "observed_at": at, "round": round_number, "worktree_fingerprint": AUTO} for item in commands]

    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    candidate["phase"] = "task"
    candidate["current_task_id"] = task_id
    candidate["current_round"] = round_number
    for task in candidate["tasks"]:
        if task.get("id") == task_id:
            task["status"] = "verifying"
            task["latest_verification"] = entries()
    failed = [item for item in commands if item["exit_code"] != 0]
    again = f"submit {task_id} again: its verification at round {round_number} did not open a review"
    candidate["next_action"] = (next_action if failed else None) or again
    _promote(destination, candidate)
    if failed:
        raise ValueError(f"{task_id} verification failed ({len(failed)} of {len(commands)} commands exited non-zero); recorded in verifying, reviewing was not opened")
    # Built from what the first checkpoint saved, with the revision named rather than left to `"auto"`, so a checkpoint that lands after this read makes the second one stale and refused instead of written over it; one that landed before it and moved the task out of `verifying` is refused here, since there is no verification of its own left to open a review on.
    saved = _load(destination)
    saved_task = next((task for task in saved.get("tasks") or [] if isinstance(task, dict) and task.get("id") == task_id), None)
    if saved_task is None or saved_task.get("status") != "verifying" or not saved_task.get("latest_verification"):
        raise ValueError(f"{task_id} is no longer verifying: a checkpoint landed after the one that recorded its verification, so reviewing was not opened")
    candidate = copy.deepcopy(saved)
    candidate["revision"] = saved["revision"] + 1
    candidate["worktree"]["observed"] = AUTO
    # The last allowed round under `--max-rounds` opens carrying the previous round's blocking findings as its correction brief, and the validator refuses a `reviewing` task with a blocking finding at the bound unless the run is blocked, which no command can leave. The brief has done its work by now (`blocking_roles` was sealed when the round opened, and `review` drops these findings on every round, accepting or not), so the last round's review is opened without them rather than through a hand-written checkpoint. They stay in the previous round's reports.
    cleared: List[Dict[str, Any]] = []
    for task in candidate["tasks"]:
        if task.get("id") == task_id:
            task["status"] = "reviewing"
            max_rounds = saved.get("max_rounds")
            if type(max_rounds) is int and _review_mode(saved) == "task" and round_number + 1 >= max_rounds:
                findings = task.get("unresolved_findings") or []
                cleared = [finding for finding in findings if isinstance(finding, dict) and finding.get("blocks") is not None]
                task["unresolved_findings"] = [finding for finding in findings if not (isinstance(finding, dict) and finding.get("blocks") is not None)]
    if _review_mode(saved) == "final":
        if _wl_unstopped(saved_task) and _lead_produced_round(saved, saved_task):
            default_next = f"review {task_id} to accept on your verification of the merged tree once its child run is completed, or with --verification"
        elif _lead_produced_round(saved, saved_task):
            default_next = f"review {task_id} to accept on your own verification"
        else:
            default_next = f"re-run the verification path and accept with review {task_id} --verification <file>"
    else:
        default_next = f"await independent review of {task_id} round {round_number}"
    candidate["next_action"] = next_action or default_next
    _promote(destination, candidate)
    for finding in cleared:
        print(f"correction brief left the task as its last allowed round opened: {_finding_label(finding)}", file=sys.stderr)


def _load_review_lanes(path: Path, root: Path, extra_fields: frozenset = frozenset(), one_per_role: bool = True) -> List[Dict[str, Any]]:
    """The lanes file at `path`, checked by `_check_review_lanes`."""
    return _check_review_lanes(json.loads(path.read_text()), root, extra_fields, one_per_role)


def _check_review_lanes(payload: Any, root: Path, extra_fields: frozenset = frozenset(), one_per_role: bool = True) -> List[Dict[str, Any]]:
    """One lane's output per entry, as `review` takes it: a non-empty JSON array of lanes carrying exactly `role`, `verdict`, `fresh`, `independent` and `findings`, each finding carrying exactly the lane's seven finding keys plus optionally `carried_because` and `fixed: true`. A finding whose `blocks` reads `instruction: ` must quote an instruction file, resolved against `root`, the run's worktree (`_instruction_citation_error`). Everything else a verdict or finding record carries is derived by `_lane_records`, so the lead types none of it. Two lanes whose normalized roles are equal are refused, because the coherence check judges a role's verdict against all of that role's findings. `reconfirm` names its own extra keys and passes `one_per_role=False`, because its entries are one per task and a role may answer for several."""
    lane_fields = frozenset({"role", "verdict", "fresh", "independent", "findings"}) | extra_fields
    finding_fields = FINDING_FIELDS - {"reviewer_role"}
    finding_optional = FINDING_OPTIONAL | {"fixed"}
    if not isinstance(payload, list) or not payload:
        raise ValueError("The lanes file must be a non-empty JSON array of lanes")
    roles: Dict[str, int] = {}
    for index, lane in enumerate(payload):
        if not isinstance(lane, dict) or set(lane) != lane_fields:
            raise ValueError(_field_set_error(f"Lane {index} must carry exactly role, verdict, fresh, independent and findings" + "".join(f" and {name}" for name in sorted(extra_fields)), lane, lane_fields))
        for key in sorted(extra_fields):
            if not isinstance(lane[key], str) or not lane[key].strip():
                raise ValueError(f"Lane {index} requires {key} to be a non-empty string")
        if not isinstance(lane["role"], str) or not lane["role"].strip():
            raise ValueError(f"Lane {index} requires a non-empty role")
        if not isinstance(lane["verdict"], str) or lane["verdict"] not in VERDICT_VALUES:
            raise ValueError(f"Lane {index} ({lane['role']}) verdict must be one of {', '.join(sorted(VERDICT_VALUES))}")
        for key in ("fresh", "independent"):
            if type(lane[key]) is not bool:
                raise ValueError(f"Lane {index} ({lane['role']}) requires {key} to be true or false, stated and not defaulted")
        if not isinstance(lane["findings"], list):
            raise ValueError(f"Lane {index} ({lane['role']}) findings must be a list, empty for a clean lane")
        for number, finding in enumerate(lane["findings"]):
            if not isinstance(finding, dict) or set(finding) - finding_optional != finding_fields:
                raise ValueError(_field_set_error(f"Lane {index} ({lane['role']}) finding {number} must carry exactly the lane finding keys", finding, finding_fields, finding_optional))
            if not isinstance(finding["severity"], str):
                raise ValueError(f"Lane {index} ({lane['role']}) finding {number} severity must be a string")
            if not _is_rung(finding["confidence"]):
                raise ValueError(f"Lane {index} ({lane['role']}) finding {number} confidence must be a rung from 1 to 5, an integer (references/review-contract.md)")
            if finding["blocks"] is not None and not isinstance(finding["blocks"], str):
                raise ValueError(f"Lane {index} ({lane['role']}) finding {number} blocks must be null or a string")
            citation = _instruction_citation_error(finding["blocks"], root)
            if citation is not None:
                raise ValueError(f"Lane {index} ({lane['role']}) finding {number} blocks {citation} (references/review-contract.md)")
            if "fixed" in finding and finding["fixed"] is not True:
                raise ValueError(f"Lane {index} ({lane['role']}) finding {number} fixed must be true when present")
        role = _normalize_role(lane["role"])
        if one_per_role and role in roles:
            raise ValueError(f"Lanes {roles[role]} and {index} are both the role {role}; give one result per role")
        roles[role] = index
    return payload


def _lane_records(lanes: List[Dict[str, Any]], task_id: str, round_number: int, fingerprint: str, at: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """The verdict and finding records of a round of lanes, with what the lead did not type filled in: each verdict gets the target's `task_id`, `round`, `worktree_fingerprint` and `reviewed_at`, and each finding gets `reviewer_role` from its lane as typed. Takes the target as arguments, so a final audit can reuse it with its own task id, round, fingerprint and time. A finding keeps any `fixed` marker the lane file carried; the caller decides what it means."""
    verdicts: List[Dict[str, Any]] = []
    findings: List[Dict[str, Any]] = []
    for lane in lanes:
        verdicts.append({
            "reviewer_role": lane["role"], "verdict": lane["verdict"], "task_id": task_id, "round": round_number,
            "worktree_fingerprint": fingerprint, "reviewed_at": at, "fresh": lane["fresh"], "independent": lane["independent"],
        })
        findings.extend({"reviewer_role": lane["role"], **copy.deepcopy(finding)} for finding in lane["findings"])
    return verdicts, findings


def _finding_label(finding: Dict[str, Any]) -> str:
    return f"{finding.get('reviewer_role')} {finding.get('severity')}: {finding.get('claim')}"


# A review lane files its report with `file-report`, which writes only the report; `review --roles` reads the task's reports for its round when no lead-written lanes file is given.
REPORT_FIELDS = frozenset({"verdict", "worktree_fingerprint", "findings", "uncertainty"})
# The lead's dispositions, which a lane's report may not carry: they are added by reference with `review --fixed` and `--carried`, never typed into a lane's words.
DISPOSITION_FIELDS = ("fixed", "carried_because")
# What a stored report holds: the lanes entry `review` reads, with the fingerprint and uncertainty the lane filed.
STORED_REPORT_FIELDS = frozenset({"role", "verdict", "fresh", "independent", "findings", "worktree_fingerprint", "uncertainty"})
SEVERITIES = ("critical", "important", "minor")


def _task_round_dir(destination: Path, task_id: str, round_number: Any) -> Path:
    return _lane_reports.reports_dir(destination.parent) / _lane_reports.encode_component(task_id) / f"round-{round_number}"


def _reviewing_task(destination: Path, task_id: str, what: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """The state and the named task of a run that can take a lane's report: active, the task `reviewing`."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if state.get("lifecycle") != "active":
        raise ValueError(f"The run's lifecycle is {state.get('lifecycle')}, and {what} needs an active one: clear it with a hand-written checkpoint first")
    task = _named_tasks(state, [task_id])[task_id]
    if task.get("status") != "reviewing":
        raise ValueError(f"{task_id} is {task.get('status')}; only a reviewing task takes a lane's report")
    return state, task


def _verified_fingerprint(task: Dict[str, Any]) -> Optional[str]:
    verification = task.get("latest_verification")
    value = verification[0].get("worktree_fingerprint") if isinstance(verification, list) and verification and isinstance(verification[0], dict) else None
    return value if isinstance(value, str) and value else None


def _role_of(role: Any) -> str:
    if not isinstance(role, str) or not role.strip():
        raise ValueError("--role must be a non-empty reviewer role")
    if _role_base(role) not in _known_roles():
        raise ValueError(f"--role {role!r} is not in plugins/kein-legacy/agents.json")
    return role


def _summary_line(role: str, verdict: str, findings: List[Dict[str, Any]]) -> str:
    counts = " ".join(
        f"{severity}={sum(1 for item in findings if item['severity'] == severity)}/{sum(1 for item in findings if item['severity'] == severity and item['blocks'] is not None)}"
        for severity in SEVERITIES
    )
    return f"{role} {verdict} {counts}"


def file_report(destination: Path, task_id: str, role: str, text: str, primed: bool = False) -> str:
    """Validate a lane's report with the checks `review` runs, write it beside the run, and return the one summary line.

    Nothing here writes `state.json`, so concurrent lanes never contend for a state write. The lane's words are stored as written, with `role`, `fresh` and `independent` filled in: `fresh` is false under `primed`, and a lane that needs another value of either writes a `--lanes` file.
    A `fixed` or `carried_because` is the lead's disposition, added by `review --fixed` and `--carried`, and is refused here. What depends on other lanes, such as a `PASS` over a finding of the same role from an earlier round, stays `review`'s check.
    """
    state, task = _reviewing_task(destination, task_id, "file-report")
    _role_of(role)
    report = _lane_reports.extract_report(text)
    if set(report) != REPORT_FIELDS:
        raise ValueError(_field_set_error("The report must carry exactly verdict, worktree_fingerprint, findings and uncertainty", report, REPORT_FIELDS))
    if not isinstance(report["verdict"], str) or report["verdict"] not in VERDICT_VALUES:
        raise ValueError(f"verdict must be one of {', '.join(sorted(VERDICT_VALUES))}")
    expected = _verified_fingerprint(task)
    if expected is None:
        raise ValueError(f"{task_id} has no latest_verification to bind the report to")
    if report["worktree_fingerprint"] != expected:
        raise Refusal(
            ["the worktree changed since the lane read it: worktree_fingerprint is not the one this round's verification recorded; do not copy the fingerprint from state.json, the lane read another tree and the lead re-dispatches it"],
            ["the tree moved since submit; re-dispatch the lane over the current round"],
        )
    uncertainty = report["uncertainty"]
    if not isinstance(uncertainty, list) or not all(isinstance(item, str) for item in uncertainty):
        raise ValueError("uncertainty must be a list of strings")
    findings = report["findings"]
    if not isinstance(findings, list):
        raise ValueError("Findings must be a list")
    for index, item in enumerate(findings):
        for key in DISPOSITION_FIELDS:
            if isinstance(item, dict) and key in item:
                raise ValueError(f"Finding {index} carries {key}: that is the lead's disposition, added with `review --fixed` or `--carried`, and a lane does not file one")
    lane = {"role": role, "verdict": report["verdict"], "fresh": not primed, "independent": True, "findings": findings}
    _check_review_lanes([lane], Path(state["worktree"]["root"]))
    stamped = [{"reviewer_role": role, **item} for item in findings]
    errors = _validate_findings(stamped, task.get("completion_condition"))
    if not errors:
        errors = _verdict_coherence([{"reviewer_role": role, "verdict": report["verdict"]}], stamped)
    if errors:
        raise Refusal(errors)
    stored = {**lane, "worktree_fingerprint": report["worktree_fingerprint"], "uncertainty": uncertainty}
    path = _lane_reports.report_path(_task_round_dir(destination, task_id, task["round"]), _normalize_role(role))
    _lane_reports.write_new(path, json.dumps(stored, indent=2) + "\n")
    return _summary_line(role, report["verdict"], findings)


def reopen_lane(destination: Path, task_id: str, role: str) -> None:
    """Move the role's current report for the task's round aside, so the lane can file again."""
    _, task = _reviewing_task(destination, task_id, "reopen-lane")
    _role_of(role)
    _lane_reports.reopen(_lane_reports.report_path(_task_round_dir(destination, task_id, task["round"]), _normalize_role(role)))


def _filed_lanes(destination: Path, task_id: str, task: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """The task's current-round reports, by normalized role: each is a lanes entry `{role, verdict, fresh, independent, findings}` plus the `worktree_fingerprint` and `uncertainty` the lane filed."""
    filed: Dict[str, Dict[str, Any]] = {}
    for path in _lane_reports.current_reports(_task_round_dir(destination, task_id, task["round"])):
        try:
            report = json.loads(path.read_text())
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"The filed report {path} could not be read as JSON: {error}") from None
        if not isinstance(report, dict) or not isinstance(report.get("role"), str) or not STORED_REPORT_FIELDS <= set(report):
            raise ValueError(f"The filed report {path} is not a lane's report: it lacks {', '.join(sorted(STORED_REPORT_FIELDS - set(report) if isinstance(report, dict) else STORED_REPORT_FIELDS))}")
        filed[_normalize_role(report["role"])] = report
    return filed


def lanes(destination: Path, task_id: str) -> List[str]:
    """The lines `ocs state execute lanes` prints: one per role that has filed a report for the task's current round, in the form `file-report` printed when the lane filed.

    Read-only, and what it knows is what was filed: state does not record which roles were dispatched, so a lane that never filed is absent here and not named as missing, and the lead compares the list with the roles it dispatched before `review --roles`. Any task status is read, since a round's reports stay on disk after the round closes; a task with none filed for its round gets one line saying so.
    """
    state = _load(destination)
    task = _named_tasks(state, [task_id])[task_id]
    filed = _filed_lanes(destination, task_id, task)
    if not filed:
        return [f"no lane has filed for {task_id} round {task.get('round')}"]
    return [_summary_line(report["role"], report["verdict"], report["findings"]) for report in filed.values()]


def _split_reference(reference: str, flag: str) -> Tuple[str, int]:
    role, separator, index = reference.rpartition("#")
    if not separator or not role or not index.isdigit():
        raise ValueError(f"{flag} {reference!r} is not <role>#<index>")
    return _normalize_role(role), int(index)


def _lanes_from_reports(destination: Path, task_id: str, task: Dict[str, Any], fingerprint: str, roles: List[str], fixed: Sequence[str], carried: Sequence[str]) -> List[Dict[str, Any]]:
    """The lanes entries of the task's filed reports for `roles`, the lead's dispositions added to the findings they name. Refused before anything is built when a dispatched role has not filed, a filed role was not dispatched, or a report was read at another tree."""
    round_number = task["round"]
    filed = _filed_lanes(destination, task_id, task)
    named = [_normalize_role(role) for role in roles]
    if not filed:
        raise Refusal([f"no lane has filed for {task_id} round {round_number}"], ["have the lanes run file-report, or pass --lanes with the lanes you wrote"])
    if len(set(named)) != len(named):
        raise ValueError("--roles names a role twice")
    problems = [f"{role} was dispatched and has not filed for {task_id} round {round_number}" for role, key in zip(roles, named) if key not in filed]
    problems += [f"{key} filed for {task_id} round {round_number} and is not in --roles" for key in filed if key not in named]
    if problems:
        raise Refusal(problems)
    stale = [key for key in named if filed[key].get("worktree_fingerprint") != fingerprint]
    if stale:
        raise Refusal([f"{key}'s report was read at another tree: the worktree changed since the lane read it" for key in stale], ["the tree moved since the lane filed; re-dispatch the lane over the current round"])
    lanes = [{key: filed[name][key] for key in ("role", "verdict", "fresh", "independent", "findings")} for name in named]
    by_role = {name: lane for name, lane in zip(named, lanes)}
    marked: Dict[Tuple[str, int], str] = {}
    for flag, items in (("--fixed", fixed), ("--carried", carried)):
        for item in items:
            reference, separator, reason = item.partition("=") if flag == "--carried" else (item, "", "")
            if flag == "--carried" and (not separator or not reason.strip()):
                raise ValueError(f"--carried {item!r} is not <role>#<index>=<reason>, with a reason")
            role, index = _split_reference(reference, flag)
            if role not in by_role or index >= len(by_role[role]["findings"]):
                raise ValueError(f"{flag} {reference} names no filed finding")
            if (role, index) in marked:
                raise ValueError(f"{reference} is dispositioned twice, by {marked[(role, index)]} and {flag}")
            marked[(role, index)] = flag
            finding = by_role[role]["findings"][index]
            if flag == "--fixed":
                finding["fixed"] = True
            else:
                finding["carried_because"] = reason
    return lanes


def review(destination: Path, task_id: str, lanes_path: Optional[Path], verification_path: Optional[Path], next_action: Optional[str],
           roles: Optional[List[str]] = None, fixed: Sequence[str] = (), carried: Sequence[str] = ()) -> bool:
    """`reviewing -> accepted | correcting`, recording the round's reviewer verdicts and findings from a lanes file, or from the reports the lanes filed when `roles` names them, as one checkpoint. Returns False when the task did not advance: the blocked route below, or, on a final run, a red re-run that opened a correction.
    The route is decided by the words alone: any lane returning `BLOCK` sends the task to correction, because the validator refuses an acceptance that retains one. Verdicts and findings are built by `_lane_records` from the fingerprint in the task's saved `latest_verification[0]`, which `submit` recorded at the tree the lanes were handed, and `reviewed_at` is read once, here, at the start.
    The findings standing from earlier rounds are the saved list's non-blocking ones whose normalized role is not among the roles of this round's lanes stating `fresh` and `independent`: a later fresh independent judgement of a role supersedes that role's earlier findings, and a role that did not run again keeps them. The saved list's blocking findings are dropped on every accepting route, since the validator requires none retained, and what was superseded or dropped is printed on stderr.
    An accepting round writes the standing findings and this round's unmarked findings as `unresolved_findings`, moves each finding marked `fixed: true` into `acceptance.fixed` with the marker removed, and with `--verification` replaces the task's `latest_verification` with entries stamped here, the task's round and `"auto"`. A correcting round writes `correcting` at round r+1 with verification cleared, acceptance null and the standing findings plus all of this round's as the correction brief; the verdict words are taken as returned and neither `_validate_verdict` nor `_verdict_coherence` runs on this route. At the `--max-rounds` bound (r+1 not below `max_rounds`) the validator refuses a correcting candidate and refuses a reviewing task left with an open BLOCK unless the run is blocked, so the blocked checkpoint is written instead: `lifecycle` and `phase` `blocked`, the task still `reviewing` at round r with the same list.
    On a final run (`--review final`) the round is one of three classes, decided in this order: a BLOCK lane (a red `--verification` file beside it is admitted and named, a green one is refused), a red re-run (a correction at round r+1 that keeps the blocking findings of the roles still in `blocking_roles`, returning False), and the accepting call. Only the accepting call is bound by the re-run, stamp, coverage, reviewerless-route and blocking-role rules, and its re-run is stored with any `{skipped, reason}` entries under `acceptance.skipped`; the exemption is a round-0 task the lead produced (`lead_citations`), or a worktree lane at round 0 that is launched and not stopped, which also needs its branch merged and, to take `submit`'s run without `--verification`, its child run completed. With neither `--lanes` nor `--roles`, the lanes are whatever was filed, which may be none, and the per-task `--max-rounds` bound is not applied.
    Refused before writing, and only for what cannot be built without or contradicts the round itself: a terminal run, a lifecycle other than `active`, an unknown task or one not `reviewing`, a lanes file, lane or finding of the wrong shape, two lanes of one normalized role, an empty `latest_verification[0]`, a malformed `--verification` (and, on a task run, a red one), and `fixed` or `--verification` on a BLOCK round of a task run. Every verdict-coherence refusal on the accepting route is the validator's own message, with a sentence appended to two of them."""
    state = _load(destination)
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if state.get("lifecycle") != "active":
        raise ValueError(f"The run's lifecycle is {state.get('lifecycle')}, and review needs an active one: clear it with a hand-written checkpoint first")
    task = _named_tasks(state, [task_id])[task_id]
    if task.get("status") != "reviewing":
        raise ValueError(f"{task_id} is {task.get('status')}; only a reviewing task can be reviewed")
    saved_verification = task.get("latest_verification")
    fingerprint = saved_verification[0].get("worktree_fingerprint") if isinstance(saved_verification, list) and saved_verification and isinstance(saved_verification[0], dict) else None
    if not isinstance(fingerprint, str) or not fingerprint:
        raise ValueError(f"{task_id} has no latest_verification to bind the verdicts to; the lanes' fingerprint is the one submit recorded")
    root = Path(state["worktree"]["root"])
    if lanes_path is not None and roles is not None:
        raise ValueError("pass --lanes with a lanes file, or --roles with the roles whose reports are filed, not both")
    final = _review_mode(state) == "final"
    reviewerless = lanes_path is None and roles is None
    if reviewerless and not final:
        raise ValueError("review needs the round's lanes: --lanes with a lanes file, or --roles with the roles that filed their reports")
    if lanes_path is not None:
        if (fixed or carried):
            raise ValueError("--fixed and --carried refer to filed reports, so they go with --roles; with --lanes, mark the finding in the file")
        if _filed_lanes(destination, task_id, task):
            raise Refusal([f"{task_id} has reports filed for round {task['round']}, and --lanes would replace what the lanes filed"], ["drop --lanes; the filed reports are this round's lanes"])
        try:
            lanes = _load_review_lanes(lanes_path, root)
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"The lanes file {lanes_path} could not be read as JSON: {error}") from None
    elif roles is not None:
        lanes = _check_review_lanes(_lanes_from_reports(destination, task_id, task, fingerprint, roles, fixed, carried), root)
    else:
        # The reviewerless route of a final run: the round's lanes are whatever was filed, and there may be none.
        if fixed or carried:
            raise ValueError("--fixed and --carried refer to filed reports, so they go with --roles")
        filed = _filed_lanes(destination, task_id, task)
        lanes = _check_review_lanes(_lanes_from_reports(destination, task_id, task, fingerprint, [report["role"] for report in filed.values()], (), ()), root) if filed else []
    try:
        submitted = _load_submitted_verification(verification_path, allow_skipped=final) if verification_path is not None else None
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"The verification file {verification_path} could not be read as JSON: {error}") from None
    ran_items = [item for item in submitted if "skipped" not in item] if submitted is not None else None
    skipped_items = [{"entry": item["skipped"], "reason": item["reason"]} for item in submitted if "skipped" in item] if submitted is not None else []
    red_items = [item for item in ran_items or [] if item["exit_code"] != 0]
    if submitted is not None and not final:
        red = [item["command"] for item in submitted if item["exit_code"] != 0]
        if red:
            raise ValueError(f"--verification has {len(red)} red command(s), {', '.join(red)}; a red verification does not support an acceptance")
    round_number = task["round"]
    verdicts, findings = _lane_records(lanes, task_id, round_number, fingerprint, at)
    blocked_round = any(verdict["verdict"] == "BLOCK" for verdict in verdicts)
    if blocked_round and any("fixed" in finding for finding in findings):
        raise ValueError("A finding marked fixed contradicts a BLOCK round, which opens a correction; a correction clears what was fixed")
    # Under `final` a round is one of three classes, decided here and in this order: a `BLOCK` lane (a correction as today, a red file beside it admitted and its commands named), a red re-run with no `BLOCK` lane (a correction at any round, with or without a filed lane), and an accepting call. A green file beside a `BLOCK` lane is refused as it always was.
    if blocked_round and submitted is not None and not (final and red_items):
        raise ValueError("--verification contradicts a BLOCK round: a correction clears the verification, and submit records the next one")
    ran = {_normalize_role(verdict["reviewer_role"]) for verdict in verdicts if verdict["fresh"] and verdict["independent"]}
    saved_findings = [finding for finding in task.get("unresolved_findings") or [] if isinstance(finding, dict)]
    standing = [finding for finding in saved_findings if finding.get("blocks") is None and _normalize_role(finding.get("reviewer_role")) not in ran]
    superseded = [finding for finding in saved_findings if finding.get("blocks") is None and _normalize_role(finding.get("reviewer_role")) in ran]
    dropped = [finding for finding in saved_findings if finding.get("blocks") is not None]
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    candidate["phase"] = "task"
    candidate["current_task_id"] = task_id
    candidate["current_round"] = round_number
    target = next(item for item in candidate["tasks"] if item.get("id") == task_id)
    max_rounds = state.get("max_rounds")
    if blocked_round or (final and red_items):
        red_commands = "; ".join(item["command"] for item in red_items)
        if blocked_round:
            target["unresolved_findings"] = standing + findings
            for verdict in verdicts:
                if verdict["verdict"] == "BLOCK" and not any(_normalize_role(finding["reviewer_role"]) == _normalize_role(verdict["reviewer_role"]) and finding.get("blocks") is not None for finding in findings):
                    print(f"warning: {verdict['reviewer_role']} returned BLOCK with no blocking finding of its own, so the round it opens has nothing from that role to close", file=sys.stderr)
            for finding in findings:
                if finding.get("severity") in {"critical", "important"} and finding.get("blocks") is None and not finding.get("carried_because"):
                    print(f"warning: {_finding_label(finding)} is important or critical, not blocking and has no carried_because, and one cannot be added in a later round", file=sys.stderr)
        else:
            if any("fixed" in finding for finding in findings):
                raise ValueError("A finding marked fixed contradicts a red re-run, which opens a correction; a correction clears what was fixed")
            # The brief of a red re-run: what stands, this round's findings, and the blocking findings of every role still blocking the task, which an earlier reviewer's `BLOCK` would otherwise lose with the re-run.
            still_blocking = {_normalize_role(role) for role in task.get("blocking_roles") or [] if isinstance(role, str)}
            target["unresolved_findings"] = standing + findings + [finding for finding in dropped if _normalize_role(finding.get("reviewer_role")) in still_blocking]
        if type(max_rounds) is int and not final and round_number + 1 >= max_rounds:
            candidate["lifecycle"] = "blocked"
            candidate["phase"] = "blocked"
            candidate["next_action"] = next_action or f"report the open findings of {task_id}: its BLOCK at round {round_number} is past --max-rounds {max_rounds}"
            _promote(destination, candidate)
            print(f"{task_id} BLOCK at round {round_number} is past what --max-rounds {max_rounds} allows; the findings are on the task and the run is blocked", file=sys.stderr)
            return False
        target["status"] = "correcting"
        target["round"] = round_number + 1
        target["latest_verification"] = []
        target["acceptance"] = None
        candidate["current_round"] = round_number + 1
        default_next = f"correct {task_id} at round {round_number + 1}: re-run failed: {red_commands}" if red_items else f"correct {task_id} at round {round_number + 1}, then submit"
        candidate["next_action"] = next_action or default_next
        _promote(destination, candidate)
        for item in red_items:
            print(f"re-run failed: {item['command']} (exit {item['exit_code']})", file=sys.stderr)
        if blocked_round:
            print(f"{task_id} blocked at round {round_number}; correcting at round {round_number + 1}", file=sys.stderr)
        else:
            print(f"{task_id} re-run failed at round {round_number}; correcting at round {round_number + 1}", file=sys.stderr)
        return not red_items
    # No task is accepted with its child's work neither merged nor stopped, on any route and in either mode; a round that opens a correction above did not need the merge.
    if _wl_unstopped(task):
        lane_branch = _wl_branch_state(root, task["worktree_lane"])
        if lane_branch != "merged":
            raise ValueError(_wl_unmerged_message(task_id, task["worktree_lane"], lane_branch))
    if final:
        if reviewerless and lanes:
            raise Refusal([f"{task_id} has reports filed for round {round_number}, and an accepting call with none named would leave them out"], ["pass --roles with every role that filed, so the filed reports are this round's lanes"])
        # A role that blocked an earlier round of this task is closed only by a reviewer of that role, whichever route accepts.
        blocking = sorted({_normalize_role(role) for role in task.get("blocking_roles") or [] if isinstance(role, str)})
        if blocking and round_number > 0:
            closers = {_normalize_role(verdict["reviewer_role"]) for verdict in verdicts if verdict["verdict"] in {"PASS", "REVISE"} and verdict["independent"]}
            missing_roles = [role for role in blocking if role not in closers]
            if missing_roles:
                raise ValueError(f"blocking roles still missing: {', '.join(missing_roles)}")
        saved_items = [item for item in saved_verification if isinstance(item, dict)]
        saved_commands = [item["command"] for item in saved_items if isinstance(item.get("command"), str)]
        exempt = _lead_produced_round(state, task)
        if submitted is None:
            if not exempt:
                raise ValueError(f"{task_id} is accepted on a final run on the lead's re-run of its verification: pass --verification with the task's verification path run again on the current tree")
            gaps = _verification_gaps(task, saved_commands, None)
            if gaps:
                raise ValueError(f"The verification submit recorded does not cover {task_id}'s verification_path: {'; '.join(gaps)}; pass --verification with a command that ran it or a skipped record with a reason")
            if _wl_unstopped(task):
                _, child_lifecycle = _wl_child(destination.parent, task)
                if child_lifecycle != "completed":
                    raise ValueError(f"{task_id}'s child run is {child_lifecycle}, not completed, so the lead's submit alone does not accept the lane: wait for the child to finish or answer it, pass --verification with the verification path run on the merged tree, or record `lane {task_id} --stopped`")
        else:
            ran_commands = {item["command"] for item in ran_items}
            absent = [command for command in saved_commands if command not in ran_commands]
            if absent:
                raise ValueError(f"--verification must name every command of the verification submit recorded; missing: {'; '.join(absent)}")
            unknown = [record["entry"] for record in skipped_items if record["entry"] not in task.get("verification_path", [])]
            if unknown:
                raise ValueError(f"--verification skips what {task_id}'s verification_path does not hold: {'; '.join(unknown)}")
            gaps = _verification_gaps(task, ran_commands, skipped_items)
            if gaps:
                raise ValueError(f"--verification does not cover {task_id}'s verification_path: {'; '.join(gaps)}; name the command or add a skipped record with a reason")
            if not exempt:
                stamps = [item.get("observed_at") for item in saved_items]
                if not _later_than(at, stamps):
                    raise ValueError(f"--verification is stamped {at}, not later than the submitted verification's {max((stamp for stamp in stamps if isinstance(stamp, str)), default='?')}; run the verification again once that second has passed")
    fixed = [{key: value for key, value in finding.items() if key != "fixed"} for finding in findings if "fixed" in finding]
    target["unresolved_findings"] = standing + [finding for finding in findings if "fixed" not in finding]
    target["status"] = "accepted"
    target["acceptance"] = {"round": round_number, "worktree_fingerprint": AUTO, "reviewers": verdicts}
    if fixed:
        target["acceptance"]["fixed"] = fixed
    if skipped_items:
        target["acceptance"]["skipped"] = skipped_items
    if submitted is not None:
        target["latest_verification"] = [{"command": item["command"], "exit_code": item["exit_code"], "observed_at": at, "round": round_number, "worktree_fingerprint": AUTO} for item in ran_items]
    candidate["next_action"] = next_action or f"{task_id} accepted at round {round_number}; continue with the next task or finalization"
    try:
        _promote(destination, candidate)
    except ValueError as error:
        message = str(error)
        if "Accepted task requires current-round verification" in message:
            if final and not verdicts:
                error = _followed_by(error, ". The tree changed after the verification that was run; run the task's verification path again on the current tree and pass it as --verification.")
            else:
                error = _followed_by(error, ". The tree changed after submit; that is cured by a finding marked fixed: true plus --verification run on the corrected tree, or by a new round, which only a BLOCK opens, and never by --verification alone, because the verdicts keep the old fingerprint.")
        if "returned PASS over its own recorded finding" in message:
            error = _followed_by(error, ". A finding of that role stands from an earlier round or is marked fixed or carried in this file; a lane that saw it must answer REVISE.")
        raise error from None
    for finding in superseded:
        print(f"superseded by a later fresh independent lane of its role: {_finding_label(finding)}", file=sys.stderr)
    for finding in dropped:
        print(f"dropped, a blocking finding of an accepted task: {_finding_label(finding)}", file=sys.stderr)
    print(f"{task_id} accepted at round {round_number}", file=sys.stderr)
    return True


def _voided_history_entry(state: Dict[str, Any], at: str) -> Dict[str, Any]:
    """The `voided` entry for the standing final audit, written when the audit is reopened on a new tree.

    Its findings are those on the run-level list that the standing verdicts' roles raised and no earlier entry holds, since the list does not say which pass raised which finding.
    """
    verdicts = copy.deepcopy(state.get("final_audit") or [])
    roles = {_normalize_role(verdict.get("reviewer_role")) for verdict in verdicts if isinstance(verdict, dict)}
    held = [finding for entry in state.get("final_audit_history") or [] for finding in entry.get("findings") or []]
    findings = [finding for finding in state.get("unresolved_findings") or []
                if isinstance(finding, dict) and _normalize_role(finding.get("reviewer_role")) in roles and finding not in held]
    saved = state.get("latest_verification")
    fingerprint = saved[0].get("worktree_fingerprint") if isinstance(saved, list) and saved and isinstance(saved[0], dict) else None
    return {"at": at, "round": state.get("current_round"), "worktree_fingerprint": fingerprint, "outcome": "voided", "verdicts": verdicts, "findings": copy.deepcopy(findings)}


def audit(destination: Path, verification_path: Optional[Path], lanes_path: Optional[Path], next_action: Optional[str]) -> bool:
    """The final audit's two checkpoints, so the lead writes no run-level verification and no whole-change verdict by hand. `--verification` opens the audit on the tree as it is now, and `--lanes` records a pass of lanes that read that tree.
    `--verification` takes a file of `[{"command": ..., "exit_code": n}]`, all green, and writes the run-level `latest_verification` stamped here, at the run's `current_round` and `"auto"`, which the checkpoint fills with the whole tree's fingerprint, and enters `final_audit` with no verdicts. A run already in `final_audit` first leaves it for `task` with its verdicts and verification cleared, as the state requires once the tree has moved, and the findings standing on the run-level list stay: the next pass receives them. That is two checkpoints inside one command, the way `submit` is, and the second is refused with the first left written when the validator refuses the final-audit phase itself (a parked task, a simplifier mutation not yet through `regression_verifying`).
    `--lanes` takes the file `review` takes, `[{role, verdict, fresh, independent, findings}]`, one lane per role, and appends a verdict for each with `task_id` `whole-change`, the run's `current_round`, the fingerprint of the saved verification and `reviewed_at` stamped here, which is when the lead recorded the pass and not when the lane judged. A lane's findings join the run-level `unresolved_findings` beside the ones already there, a finding identical to a standing one is not written twice, and a role that ran again at this tree has its earlier verdict replaced by the new one, so one verdict per role stands. Nothing here supersedes a finding: a role whose finding stands answers `REVISE` and not `PASS`, and that is checked here, with the validator's own coherence message, because the validator holds a final-audit verdict to it only at `close`, where a refusal costs a run.
    Refused before writing: a terminal run, a lifecycle other than `active`, neither or both of the two flags, a red or malformed `--verification`, `--lanes` on a run not in `final_audit` or with no verification, `--lanes` once the tree has moved from the verified one (open the audit again), a lanes file or lane of the wrong shape, a lane marked `fixed`, and a verdict that disagrees with the findings. A `BLOCK` or a blocking finding is not refused: a blocking finding cannot sit at `final_audit`, so the pass is appended to `final_audit_history` as `blocked`, with the verdicts then standing for the same audit and the pass's findings, its non-blocking findings join the run-level list, and the run leaves `final_audit` for `task` with its verdicts and verification cleared. The lead fixes what it found and opens the audit again with `audit --verification`, which moves a standing audit that was not blocked into the history as `voided` before clearing it.
    On a final run with `--max-rounds n`, the pass that brings the `blocked` entries of the history to n instead writes `lifecycle` and `phase` `blocked`, prints that the bound is reached and returns False, which is exit 1; the validator refuses such a run in any phase but `blocked` or `interrupted`, so its exit is `abort`."""
    if (verification_path is None) == (lanes_path is None):
        raise ValueError("audit takes exactly one of --verification (open the final audit on the tree as it is now) and --lanes (record a pass of lanes that read it)")
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if lanes_path is not None and "audit_by" in state:
        raise ValueError("This run's final audit is its parent's (audit_by), so it records no lanes: open the audit with `audit --verification`, then close")
    if state.get("lifecycle") != "active":
        raise ValueError(f"The run's lifecycle is {state.get('lifecycle')}, and audit needs an active one: clear it with a hand-written checkpoint first")
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    round_number = state.get("current_round")
    if verification_path is not None:
        try:
            commands = _load_submitted_verification(verification_path)
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"The verification file {verification_path} could not be read as JSON: {error}") from None
        red = [item["command"] for item in commands if item["exit_code"] != 0]
        if red:
            raise ValueError(f"--verification has {len(red)} red command(s), {', '.join(red)}; a red verification does not open the final audit")
        if state.get("phase") == "final_audit":
            leaving = copy.deepcopy(state)
            leaving["revision"] = AUTO
            leaving["worktree"]["observed"] = AUTO
            leaving["phase"] = "task"
            if state.get("final_audit"):
                # The standing pass is voided by reopening the audit, so it is moved into the history before its verdicts are cleared rather than lost with them.
                leaving["final_audit_history"] = (state.get("final_audit_history") or []) + [_voided_history_entry(state, at)]
            leaving["final_audit"] = []
            leaving["latest_verification"] = []
            leaving["next_action"] = "open the final audit again with `audit --verification`"
            _promote(destination, leaving)
            state = _load(destination)
        candidate = copy.deepcopy(state)
        candidate["revision"] = AUTO
        candidate["worktree"]["observed"] = AUTO
        candidate["phase"] = "final_audit"
        candidate["final_audit"] = []
        candidate["latest_verification"] = [{"command": item["command"], "exit_code": item["exit_code"], "observed_at": at, "round": round_number, "worktree_fingerprint": AUTO} for item in commands]
        if "audit_by" in state:
            default_next = "close the run with `ocs state execute close`; its final audit is the parent's, and this run never pushes or merges its branch: the parent run merges it"
        else:
            default_next = "dispatch the final audit lanes over this tree, then record them with `audit --lanes`"
        candidate["next_action"] = next_action or default_next
        _promote(destination, candidate)
        return True
    if state.get("phase") != "final_audit":
        raise ValueError(f"The run is in {state.get('phase')}, not final_audit; open the final audit on the tree the lanes will read with `audit --verification` first")
    saved_verification = state.get("latest_verification")
    fingerprint = saved_verification[0].get("worktree_fingerprint") if isinstance(saved_verification, list) and saved_verification and isinstance(saved_verification[0], dict) else None
    if not isinstance(fingerprint, str) or not fingerprint:
        raise ValueError("The run has no saved final verification to bind the lanes to; open the final audit with `audit --verification` first")
    if worktree_fingerprint(Path(state["worktree"]["root"]))["fingerprint"] != fingerprint:
        raise ValueError("The tree has moved since the final verification the lanes were to read; open the final audit again with `audit --verification` on the tree as it is now")
    try:
        lanes = _load_review_lanes(lanes_path, Path(state["worktree"]["root"]))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"The lanes file {lanes_path} could not be read as JSON: {error}") from None
    verdicts, findings = _lane_records(lanes, "whole-change", round_number, fingerprint, at)
    if any("fixed" in finding for finding in findings):
        raise ValueError("A finding marked fixed has no place in a final audit pass: the run-level list holds what stands, and a fixed finding is left to the lane's own report")
    ran = {_normalize_role(verdict["reviewer_role"]) for verdict in verdicts}
    merged_verdicts = [verdict for verdict in state.get("final_audit") or [] if _normalize_role(verdict.get("reviewer_role")) not in ran] + verdicts
    standing = [finding for finding in state.get("unresolved_findings") or []]
    if any(verdict["verdict"] == "BLOCK" for verdict in verdicts) or _blocking(findings):
        # A blocking finding cannot sit at `final_audit`, so the pass goes into the history and the run leaves the phase for `task`, where the lead fixes it and opens the audit again. The pass's own lanes are held to coherence against the run-level list and the pass's findings, as a pass without a block is, and the verdicts of other roles that stand from earlier in the audit are not asked again.
        coherence = _verdict_coherence(verdicts, standing + [finding for finding in findings if finding not in standing])
        if coherence:
            raise ValueError("; ".join(coherence))
        candidate = copy.deepcopy(state)
        candidate["revision"] = AUTO
        candidate["worktree"]["observed"] = AUTO
        candidate["phase"] = "task"
        candidate["final_audit"] = []
        candidate["latest_verification"] = []
        candidate["unresolved_findings"] = standing + [finding for finding in findings if finding.get("blocks") is None and finding not in standing]
        candidate["final_audit_history"] = (state.get("final_audit_history") or []) + [
            {"at": at, "round": round_number, "worktree_fingerprint": fingerprint, "outcome": "blocked", "verdicts": merged_verdicts, "findings": findings}
        ]
        candidate["next_action"] = next_action or "the pass blocked and is recorded in final_audit_history: fix what it found, verify again, then open the final audit on the new tree with `audit --verification`"
        max_rounds = state.get("max_rounds")
        blocked_passes = sum(1 for entry in candidate["final_audit_history"] if entry.get("outcome") == "blocked")
        if _review_mode(state) == "final" and type(max_rounds) is int and blocked_passes >= max_rounds:
            # The bounded pass: the run rests in `blocked` and the way out is `abort`, since the history only grows and the validator refuses `task` from here.
            candidate["lifecycle"] = "blocked"
            candidate["phase"] = "blocked"
            candidate["next_action"] = next_action or f"final audit blocked at --max-rounds {max_rounds}: abort the run"
            _promote(destination, candidate)
            print(f"final audit pass {blocked_passes} blocked, which is what --max-rounds {max_rounds} allows; the findings are on record and the run is blocked", file=sys.stderr)
            return False
        _promote(destination, candidate)
        return True
    merged_findings = standing + [finding for finding in findings if finding not in standing]
    coherence = _verdict_coherence(merged_verdicts, merged_findings)
    if coherence:
        raise ValueError("; ".join(coherence))
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    candidate["final_audit"] = merged_verdicts
    candidate["unresolved_findings"] = merged_findings
    candidate["next_action"] = next_action or "run `ocs state execute close` before committing, or fix what a pass found and open the audit again with `audit --verification`"
    _promote(destination, candidate)
    return True


def _reconfirm_by_verification(destination: Path, state: Dict[str, Any], task_id: Optional[str], verification_path: Path, next_action: Optional[str], at: str) -> bool:
    """`accepted -> accepted | correcting` for one task an amendment left waiting, on the lead's re-run of its verification path instead of a lane, on a final run only.
    The file is `review --verification`'s: `{command, exit_code}` entries and `{skipped, reason}` records, which must name every command of the task's `latest_verification` and cover every `verification_path` entry, by a command or a skipped record. Green, it appends one `{at, input_sha256, verification, skipped?}` entry to `acceptance.reconfirmed`, each verification entry stamped here with the task's round and the literal scope fingerprint read now, and moves `acceptance.input_sha256` to the current input hash; `latest_verification`, the reviewers, the round, the acceptance fingerprint, `fixed`, the findings and `blocking_roles` stay as they were. Red, the task goes `accepted -> correcting` at the acceptance round + 1 with its own findings kept, which is a correction opened from an accepted task, so `blocking_roles` is derived from those alone, and each red command is printed; returns False, which is exit 1."""
    if _review_mode(state) != "final":
        raise ValueError("reconfirm --verification is taken only on a final run; this run reviews per task, so dispatch one fresh independent lane and record it with reconfirm --lanes")
    if task_id is None:
        raise ValueError("reconfirm --verification names the task it re-runs: reconfirm <task-id> --verification <file>")
    task = _named_tasks(state, [task_id])[task_id]
    if task.get("status") != "accepted":
        raise ValueError(f"{task_id} is {task.get('status')}; only an accepted task can be re-confirmed")
    awaiting = _unconfirmed_task_ids(state)
    if task_id not in awaiting:
        raise ValueError(f"{task_id} is not waiting for a re-confirmation: its acceptance already stands over the run's current input; awaiting: {', '.join(awaiting) or 'none'}")
    try:
        submitted = _load_submitted_verification(verification_path, allow_skipped=True)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"The verification file {verification_path} could not be read as JSON: {error}") from None
    ran_items = [item for item in submitted if "skipped" not in item]
    skipped_items = [{"entry": item["skipped"], "reason": item["reason"]} for item in submitted if "skipped" in item]
    red_items = [item for item in ran_items if item["exit_code"] != 0]
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    target = next(item for item in candidate["tasks"] if item.get("id") == task_id)
    acceptance = target["acceptance"]
    if red_items:
        red_commands = "; ".join(item["command"] for item in red_items)
        target["status"] = "correcting"
        target["round"] = task["round"] + 1
        target["latest_verification"] = []
        target["acceptance"] = None
        candidate["phase"] = "task"
        candidate["current_task_id"] = task_id
        candidate["current_round"] = target["round"]
        candidate["next_action"] = next_action or f"correct {task_id} at round {target['round']}: re-run failed: {red_commands}"
        _promote(destination, candidate)
        for item in red_items:
            print(f"re-run failed: {item['command']} (exit {item['exit_code']})", file=sys.stderr)
        print(f"{task_id} re-run failed against the amended plan; correcting at round {target['round']}", file=sys.stderr)
        return False
    ran_commands = {item["command"] for item in ran_items}
    saved_commands = [item["command"] for item in task.get("latest_verification") or [] if isinstance(item, dict) and isinstance(item.get("command"), str)]
    absent = [command for command in saved_commands if command not in ran_commands]
    if absent:
        raise ValueError(f"--verification must name every command of {task_id}'s latest_verification; missing: {'; '.join(absent)}")
    unknown = [record["entry"] for record in skipped_items if record["entry"] not in task.get("verification_path", [])]
    if unknown:
        raise ValueError(f"--verification skips what {task_id}'s verification_path does not hold: {'; '.join(unknown)}")
    gaps = _verification_gaps(task, ran_commands, skipped_items)
    if gaps:
        raise ValueError(f"--verification does not cover {task_id}'s verification_path: {'; '.join(gaps)}; name the command or add a skipped record with a reason")
    current_hash = state.get("input", {}).get("sha256")
    fingerprint = worktree_fingerprint(Path(state["worktree"]["root"]), list(task["scope"]))["fingerprint"]
    entry: Dict[str, Any] = {
        "at": at,
        "input_sha256": current_hash,
        "verification": [{"command": item["command"], "exit_code": item["exit_code"], "observed_at": at, "round": acceptance["round"], "worktree_fingerprint": fingerprint} for item in ran_items],
    }
    if skipped_items:
        entry["skipped"] = skipped_items
    acceptance["reconfirmed"] = list(acceptance.get("reconfirmed") or []) + [entry]
    acceptance["input_sha256"] = current_hash
    remaining = _unconfirmed_task_ids(candidate)
    if remaining:
        default_next = f"re-run the verification path of {', '.join(remaining)} and record each with reconfirm <task> --verification <file>"
    else:
        default_next = "every accepted task is confirmed against the amended plan; continue with the next task or finalization"
    candidate["next_action"] = next_action or default_next
    _promote(destination, candidate)
    return True


def reconfirm(destination: Path, lanes_path: Optional[Path], next_action: Optional[str], task_id: Optional[str] = None, verification_path: Optional[Path] = None) -> bool:
    """`accepted -> accepted | correcting` for the tasks an amendment left waiting for a re-confirmation lane, recording each lane's verdict from a lanes file as one checkpoint, so the lead writes no verdict into the ledger by hand.
    The command takes `--lanes <file>`, or on a final run `<task-id> --verification <file>` (`_reconfirm_by_verification`), never both. It returns False when the task did not stay accepted on the second route, which is exit 1.
    The file is a non-empty JSON array with one entry per task, each `{task_id, role, verdict, fresh, independent, input_sha256, findings}`, validated by `_load_review_lanes`. `input_sha256` is the hash of the amended input the lane judged and must equal the run's current one: staleness is read from content, never from time. The verdict record is built by `_lane_records` with the acceptance's own round and `worktree_fingerprint` and a `reviewed_at` read here, once.
    An entry confirms its task when its verdict is `PASS` with no findings, or `REVISE` with findings none of which blocks: the verdict is appended to `acceptance.reviewers`, `acceptance.input_sha256` moves to the current input hash, and a `REVISE`'s findings join the findings standing from other roles as the task's `unresolved_findings`, which the validator holds to its carried-finding rules. This is what a hand-written candidate for the same route carries and what the validator holds to its re-confirmation rule, including that a `fixed` finding does not stop the lane's role answering `PASS`. A `REVISE` supersedes the role's earlier verdicts for the coherence read, which stay on record, so a role that passed the task before can record a finding; a `PASS` supersedes nothing, and a `PASS` over the role's standing finding is still refused. A `BLOCK`, or any finding that blocks, opens a correction: the task goes `accepted -> correcting` at round r+1 with verification and acceptance cleared and the lane's findings joined to the non-blocking ones standing from roles that did not answer again, the same edge `review` takes on a BLOCK; the `--max-rounds` bound, scope collisions and the rest of that transition are the validator's own refusals.
    Refused before writing: a terminal run, a lifecycle other than `active`, a task that is not accepted or is not in `_unconfirmed_task_ids` (the set completion refuses on), one named twice, an entry with `fresh` or `independent` false, a stale `input_sha256` (naming the task and both hashes), a `PASS` that carries findings, a non-`PASS` that carries none, and a finding marked `fixed`. A `PASS` over a role that already has a standing finding is the validator's refusal, with a hint appended."""
    state = _load(destination)
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if state.get("lifecycle") != "active":
        raise ValueError(f"The run's lifecycle is {state.get('lifecycle')}, and reconfirm needs an active one: clear it with a hand-written checkpoint first")
    if lanes_path is not None and (verification_path is not None or task_id is not None):
        raise ValueError("reconfirm takes --lanes <file> or <task-id> --verification <file>, never both")
    if lanes_path is None and verification_path is None:
        raise ValueError("reconfirm needs --lanes <file>, or on a final run <task-id> --verification <file>")
    if verification_path is not None:
        return _reconfirm_by_verification(destination, state, task_id, verification_path, next_action, at)
    try:
        entries = _load_review_lanes(lanes_path, Path(state["worktree"]["root"]), extra_fields=frozenset({"task_id", "input_sha256"}), one_per_role=False)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"The lanes file {lanes_path} could not be read as JSON: {error}") from None
    awaiting = _unconfirmed_task_ids(state)
    current_hash = state.get("input", {}).get("sha256")
    final = _review_mode(state) == "final"
    tasks = _named_tasks(state, [entry["task_id"] for entry in entries])
    candidate = copy.deepcopy(state)
    candidate["revision"] = AUTO
    candidate["worktree"]["observed"] = AUTO
    targets = {task["id"]: task for task in candidate["tasks"] if isinstance(task, dict)}
    corrected: List[str] = []
    for entry in entries:
        task_id = entry["task_id"]
        if tasks[task_id].get("status") != "accepted":
            raise ValueError(f"{task_id} is {tasks[task_id].get('status')}; only an accepted task can be re-confirmed")
        if task_id not in awaiting:
            raise ValueError(f"{task_id} is not waiting for a re-confirmation: its acceptance already stands over the run's current input; awaiting: {', '.join(awaiting) or 'none'}")
        if entry["fresh"] is not True or entry["independent"] is not True:
            raise ValueError(f"{task_id} entry is not fresh and independent; only a fresh independent lane re-confirms a task, so dispatch one")
        if entry["input_sha256"] != current_hash:
            raise ValueError(f"{task_id} was judged against input {entry['input_sha256']} but the run's current input is {current_hash}; dispatch the lane again against the amended plan")
        task = targets[task_id]
        findings = entry["findings"]
        if any("fixed" in finding for finding in findings):
            raise ValueError(f"{task_id} entry marks a finding fixed; a re-confirmation lane judges the tree as accepted and fixes nothing")
        verdict_word = entry["verdict"]
        if verdict_word == "PASS" and findings:
            raise ValueError(f"{task_id} entry returned PASS over its own findings; a lane that has findings answers REVISE or BLOCK")
        if verdict_word != "PASS" and not findings:
            raise ValueError(f"{task_id} entry returned {verdict_word} with no findings; a {verdict_word} needs the findings it stands on")
        ran = _normalize_role(entry["role"])
        if verdict_word != "BLOCK" and all(finding["blocks"] is None for finding in findings):
            acceptance = task["acceptance"]
            verdicts, lane_findings = _lane_records([entry], task_id, acceptance["round"], acceptance["worktree_fingerprint"], at)
            acceptance["reviewers"] = list(acceptance["reviewers"]) + verdicts
            acceptance["input_sha256"] = current_hash
            if lane_findings:
                standing = [finding for finding in task.get("unresolved_findings") or [] if isinstance(finding, dict) and _normalize_role(finding.get("reviewer_role")) != ran]
                task["unresolved_findings"] = standing + lane_findings
            continue
        _, lane_findings = _lane_records([entry], task_id, task["round"], "", at)
        standing = [finding for finding in task.get("unresolved_findings") or [] if isinstance(finding, dict) and finding.get("blocks") is None and _normalize_role(finding.get("reviewer_role")) != ran]
        task["unresolved_findings"] = standing + lane_findings
        task["status"] = "correcting"
        task["round"] += 1
        task["latest_verification"] = []
        task["acceptance"] = None
        corrected.append(task_id)
    if corrected:
        candidate["phase"] = "task"
        candidate["current_task_id"] = corrected[0]
        candidate["current_round"] = targets[corrected[0]]["round"]
    remaining = _unconfirmed_task_ids(candidate)
    if corrected:
        default_next = f"correct {', '.join(corrected)}, then submit; the amended plan no longer holds for them as accepted"
    elif remaining and final:
        default_next = f"re-run the verification path of {', '.join(remaining)} and record each with reconfirm <task> --verification <file>, or dispatch one fresh independent lane and record it with reconfirm --lanes"
    elif remaining:
        default_next = f"dispatch one fresh independent re-confirmation lane against the amended plan for: {', '.join(remaining)}"
    else:
        default_next = "every accepted task is confirmed against the amended plan; continue with the next task or finalization"
    candidate["next_action"] = next_action or default_next
    try:
        _promote(destination, candidate)
    except ValueError as error:
        if "returned PASS over its own recorded finding" in str(error):
            error = _followed_by(error, ". A finding of that role stands on the task; a lane that saw it must answer REVISE.")
        raise error from None
    return True


def abort(destination: Path, reason: str) -> None:
    """`nonterminal -> aborted`, the terminal end of a run that stops without completing. The receipt is built from the saved state alone, so the lead hand-builds no candidate: identity (`schema_version`, `workflow`, `run_id`) and `worktree_root` come from the state, `revision` is filled by the checkpoint, and `aborted_at` is read here, when the checkpoint is made.
    An empty or blank `reason` is refused by the receipt's own non-empty `reason` rule. A run that is already terminal is refused here, before any candidate is built, with the validator's wording, `Terminal state cannot transition`. An aborted receipt has no `worktree` key, so a candidate built from one fails candidate validation first with `Aborted receipt requires non-empty worktree_root`, which is why abort refuses a terminal run itself with the validator's wording. The checkpoint records no occupant for the worktree afterwards, so a new run may claim it.
    A run that launched worktree lanes lists each one that was not discarded, as `{task_id, worktree, branch, handle}` with its `stopped` record when it has one, on stderr and as the receipt's `lanes`: aborting cancels the parent and stops no child, so the children and their unmerged work have to stay findable."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    candidate = {
        "schema_version": state.get("schema_version"),
        "revision": AUTO,
        "workflow": state.get("workflow"),
        "run_id": state.get("run_id"),
        "lifecycle": "aborted",
        "aborted_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "worktree_root": (state.get("worktree") or {}).get("root"),
        "reason": reason.strip(),
    }
    if "review" in state:
        candidate["review"] = state["review"]
    if "flow" in state:
        candidate["flow"] = copy.deepcopy(state["flow"])
    if "audit_by" in state:
        candidate["input_reference"] = (state.get("input") or {}).get("reference")
    lanes_left = _abort_lanes(state)
    if lanes_left:
        candidate["lanes"] = lanes_left
    _promote(destination, candidate)
    # Printed once the receipt is written, so a refused abort names no lane it did not record.
    for entry in lanes_left:
        print(f"lane: {json.dumps(entry, sort_keys=True)}", file=sys.stderr)


def _close_refusal_sentences(state: Dict[str, Any], errors: List[str], current: Optional[Dict[str, str]]) -> List[str]:
    """The sentences `close` appends to a refusal so the lead can tell a tree that moved from a checkpoint that is missing, each without its closing period.
    `current` is the tree's fingerprint as read just now, or `None` when it could not be read, and then there is nothing to say about the tree and today's refusal stands.
    A moved tree (`current` differs from the observed fingerprint) gets the sentence naming the HEADs, or `HEAD <x> unchanged` and the component that moved, what the old fingerprint was (the final audit's, or only the one the run last checkpointed when no audit was recorded), and that the verification and the final audit have to run again on this tree.
    When the final-audit phase rule or the final-audit verdict rule also failed, a second sentence follows the moved-tree one, and on an unmoved tree that sentence is the only one: it says the tree is the one the run last checkpointed, and that an audit which already passed there needs only its checkpoint."""
    observed = (state.get("worktree") or {}).get("observed") or {}
    moved = current is not None and current.get("fingerprint") != observed.get("fingerprint")
    audit_unchecked = FINAL_AUDIT_PHASE_REFUSAL in errors or FINAL_AUDIT_VERDICT_REFUSAL in errors
    sentences: List[str] = []
    if moved:
        assert current is not None
        old_head, new_head = str(observed.get("head"))[:12], current["head"][:12]
        if old_head != new_head:
            head_clause = f"HEAD {old_head} -> {new_head}"
        else:
            components = [label for key, label in (("index_sha256", "staged changes"), ("tracked_diff_sha256", "unstaged changes"), ("untracked_sha256", "untracked content")) if current.get(key) != observed.get(key)]
            head_clause = f"HEAD {old_head} unchanged, but its {' and '.join(components)} changed"
        old = "the final audit's fingerprint" if state.get("final_audit") else "the fingerprint the run last checkpointed"
        sentences.append(f"The tree no longer matches {old}: {head_clause}. Undo the change, or run verification and the final audit again on this tree; close before committing, and rebase before the final audit")
        if audit_unchecked:
            sentences.append("The final audit is also not checkpointed in the final_audit phase, so the audit of this tree has to be checkpointed into it before closing")
    elif audit_unchecked and current is not None:
        sentences.append(f"The tree is the one the run last checkpointed (HEAD {str(observed.get('head'))[:12]}). If an audit ran on it and returned PASS or coherent REVISE, only its checkpoint is missing: checkpoint the verdict into the final_audit phase and close again. Otherwise the final audit has not run on it")
    return sentences


def close(destination: Path, waive_audit: Optional[str] = None) -> None:
    """`final_audit -> completed`, the terminal end of a run that finished. The receipt is built from the saved state alone, so the lead hand-builds no candidate: every field is projected from the state exactly as `validate_transition` requires, `revision` is filled by the checkpoint, and `completed_at` is read here, when the checkpoint is made.
    The projection is not checked by this builder, but the validator's transition check is run over it before the checkpoint, because the checkpoint validates the candidate's own shape first and a receipt projected from a run that broke a completion rule would be refused for its shape (`Completed receipt requires accepted task summaries`) and never reach the rule's own message. A run that breaks a completion rule (a task not accepted or withdrawn, nothing accepted, a phase other than `final_audit`, an accepted task unconfirmed against the current input, a final audit or verification that does not stand) is therefore refused with that rule's own validator message, joined after any shape messages, and writes nothing. A run that is already terminal is refused here, before any candidate is built, with the validator's wording, `Terminal state cannot transition`, because a terminal receipt carries no `worktree.observed` to project from and an aborted one no `worktree` at all.
    `waive_audit` is the reason for `--waive-audit`: when the final-audit phase rule or the final-audit verdict rule would refuse the saved state, the receipt carries `audit_waiver` naming exactly the rules that failed, and `validate_transition` skips those and no others.
    A blank reason is refused up front, and so is a waiver when neither rule fails, because a receipt must never claim a waiver it did not need; that refusal comes last, after every other rule and the tree read, so a moved tree is reported as a moved tree.
    Every other completion rule still applies, the final verification bound to the final fingerprint included, and so does the fingerprint check at the checkpoint; a blocked or interrupted run is refused as it is without the waiver.
    The tree is read before any refusal, and when the saved state's own rules or the tree's fingerprint refuse the close, the message carries `_close_refusal_sentences`: whether the tree moved (`HEAD <old> -> <new>`, or `HEAD <x> unchanged` and the component that moved) or only a checkpoint is missing, the moved-tree sentence first when both apply.
    `worktree.final_fingerprint` is the saved state's own observed fingerprint, so any change the fingerprint reads after the final audit (HEAD, the staged or unstaged diff, untracked files outside the run ledger), a commit included, is refused at the checkpoint as `Completed fingerprint does not match the worktree`. That refusal gets the sentence naming the cause and the recovery, since closing is the step a lead takes after committing out of habit; the refusal of any other rule is passed through as it is, with the sentences above only when they apply."""
    state = _load(destination)
    if state.get("lifecycle") in TERMINAL_LIFECYCLES:
        raise ValueError("Terminal state cannot transition")
    if waive_audit is not None and not waive_audit.strip():
        raise ValueError("--waive-audit requires a non-empty reason")
    state_input = state.get("input") or {}
    state_worktree = state.get("worktree") or {}
    tasks = [task for task in state.get("tasks") or [] if isinstance(task, dict)]
    input_receipt = {"reference": state_input.get("reference"), "sha256": state_input.get("sha256")}
    if state_input.get("amendments"):
        input_receipt["amendments"] = state_input["amendments"]
    candidate = {
        "schema_version": state.get("schema_version"),
        "revision": AUTO,
        "workflow": state.get("workflow"),
        "run_id": state.get("run_id"),
        "lifecycle": "completed",
        "completed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "input": input_receipt,
        "worktree": {"root": state_worktree.get("root"), "final_fingerprint": (state_worktree.get("observed") or {}).get("fingerprint")},
        # The same projection `validate_transition` requires.
        # The validator refuses a drifted one.
        "accepted_tasks": [
            {**{key: task.get(key) for key in ACCEPTED_TASK_FIELDS - {"carried_findings"}},
             "carried_findings": task.get("unresolved_findings", []),
             **({"fixed_findings": task["acceptance"]["fixed"]} if isinstance(task.get("acceptance"), dict) and task["acceptance"].get("fixed") else {}),
             **({"lead_citations": task["lead_citations"]} if "lead_citations" in task else {}),
             **({"delegated_because": task["delegated_because"]} if "delegated_because" in task else {}),
             **({"worktree_lane": task["worktree_lane"]} if "worktree_lane" in task else {}),
             **({"skipped": task["acceptance"]["skipped"]} if isinstance(task.get("acceptance"), dict) and task["acceptance"].get("skipped") else {})}
            for task in tasks if task.get("status") == "accepted"
        ],
        "final_verification": state.get("latest_verification", []),
        "final_audit": state.get("final_audit", []),
        "carried_findings": state.get("unresolved_findings", []),
    }
    for key in ("primed", "max_rounds", "executor", "review", "audit_by", "flow", "final_audit_history"):
        if key in state:
            candidate[key] = state[key]
    withdrawn = [
        {"id": task.get("id"), "title": task.get("title"), "reason": (task.get("withdrawn") or {}).get("reason"), "from": (task.get("withdrawn") or {}).get("from")}
        for task in tasks if task.get("status") == "withdrawn"
    ]
    if withdrawn:
        candidate["withdrawn_tasks"] = withdrawn
    # A waiver is attached only when a final-audit rule fails; with none failing the candidate is the plain one, so every other refusal and the tree read speak first and "nothing to waive" is said only of a close that would otherwise have succeeded.
    nothing_to_waive = False
    if waive_audit is not None:
        failing = _failing_audit_rules(state, candidate["worktree"]["final_fingerprint"])
        if failing:
            candidate["audit_waiver"] = {"reason": waive_audit.strip(), "waived": failing}
        else:
            nothing_to_waive = True
    # This makes the same call `_promote` makes under the claim: the same revision, a fresh `now`, and the stamps and roles derived from the predecessor.
    # It runs first so the completion rules' own messages are not hidden by the receipt-shape messages, and it raises before `_promote` so nothing is written.
    transition_errors = validate_transition(state, {**copy.deepcopy(candidate), "revision": state.get("revision", -1) + 1}, datetime.now().astimezone())
    # The tree is read here, before anything is refused, so a refusal can name whether it moved even when a completion rule failed first; a tree that cannot be read leaves the refusal as it was.
    try:
        current = worktree_fingerprint(Path(state_worktree.get("root")))
    except (OSError, ValueError, TypeError):
        current = None
    sentences = _close_refusal_sentences(state, transition_errors, current)
    if sentences:
        raise ValueError(". ".join([_refusal_text(transition_errors) or FINGERPRINT_MISMATCH, *sentences]) + ".")
    if transition_errors:
        raise Refusal(transition_errors)
    if nothing_to_waive:
        raise ValueError("nothing to waive; close without --waive-audit")
    try:
        _promote(destination, candidate)
    except ValueError as error:
        if str(error) == FINGERPRINT_MISMATCH:
            raise ValueError(f"{error}. The worktree no longer matches the tree the final audit saw: any change the fingerprint reads (HEAD, the staged or unstaged diff, untracked files outside the run ledger) after the final audit, a commit included, produces this refusal, so close before committing. Undo the change, or run verification and the final audit again.") from None
        raise


def _close_summary(receipt: Dict[str, Any]) -> str:
    """The one stderr line `close` prints after it succeeded, from the completed receipt it just wrote.
    N is the receipt's own `revision`, which is zero-based and ends at the close itself, so it is the number of checkpoints made after the first; it is not `revision + 1`, because the figure has to stay comparable with the measurement of completed runs.
    M is the number of accepted tasks, so withdrawn tasks are not counted, and the ratio N / M is shown to one decimal, rounded half up from the exact quotient.
    The rounding runs on integers, because a float's `:.1f` rounds a tie to even and reads the float's binary value, so 17 / 4 would print 4.2 and 23 / 20 would print 1.1."""
    checkpoints = receipt["revision"]
    tasks = len(receipt["accepted_tasks"])
    tenths = (20 * checkpoints + tasks) // (2 * tasks)
    line = f"ocs: execute run closed after {checkpoints} checkpoints for {tasks} tasks ({tenths // 10}.{tenths % 10} per task)"
    return f"{line}, final audit waived" if "audit_waiver" in receipt else line


STATE_OPERAND_HELP = "the run's state.json; left out, the one live run of the default worktree (the `ocs state-dir` project, not cwd)"
TASK_ID_HELP = "the task id(s) to act on; a first operand ending in .json is taken as the state path, so a task id that ends so needs the state named before it"
# What each command takes after its state: the least and the most task ids, `None` for no most.
TASK_ARITY = {"dispatch": (1, None), "lane": (1, 1), "park": (1, None), "unpark": (1, None), "withdraw": (1, None), "submit": (1, 1), "review": (1, 1), "file-report": (1, 1), "reopen-lane": (1, 1), "lanes": (1, 1), "reconfirm": (0, 1)}
PER_RUN_COMMANDS = frozenset({"validate", "reconcile", "amend", "dispatch", "lane", "park", "unpark", "withdraw", "submit", "review", "file-report", "reopen-lane", "lanes", "reconfirm", "audit", "abort", "close", "checkpoint"})
# The state path is the first operand of every per-run command and may be left out; argparse then fails on a missing operand, and the command is parsed again with this placeholder in front, which is the old grammar with its first operand given.
# Everything the old grammar refused, in whatever order the operands and options came, is refused here in the same words, because the first parse is the old parse.
STATE_LEFT_OUT = "<state-left-out>"


class _Usage(Exception):
    """A usage error, held so that the command can be parsed once more before it is reported."""

    def __init__(self, parser: argparse.ArgumentParser, message: str) -> None:
        super().__init__(message)
        self.parser = parser
        self.message = message
        # The error of the parse with the placeholder in front, when there was one and it failed as well.
        self.retry: Optional["_Usage"] = None


class _OperandParser(argparse.ArgumentParser):
    def error(self, message: str) -> Any:
        raise _Usage(self, message)


def _usage_exit(usage: _Usage) -> None:
    """What `ArgumentParser.error` would have printed, minus the state path from a list of missing operands, since the state is the operand a command may leave out.
    A list that is empty once the state is taken out was a state-only complaint, and the parse with the placeholder in front says what else was wrong."""
    message = usage.message
    prefix = "the following arguments are required: "
    if message.startswith(prefix):
        names = [name for name in message[len(prefix):].split(", ") if name != "state.json"]
        if names:
            message = prefix + ", ".join(names)
        elif usage.retry is not None:
            usage = usage.retry
            message = usage.message
    argparse.ArgumentParser.error(usage.parser, message)


def main() -> int:
    parser = _OperandParser()
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_OperandParser)
    # The usage lines are written out, so that `--help` shows the state as optional while the grammar underneath is the old one, with the state required.
    validate_parser = commands.add_parser("validate", usage="%(prog)s [-h] [state.json]", help="check a state against the schema")
    validate_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    reconcile_parser = commands.add_parser("reconcile", usage="%(prog)s [-h] [state.json]", help="check a state against its input and tree")
    reconcile_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    worktree_parser = commands.add_parser("check-worktree", usage="%(prog)s [-h] [run_root [worktree]]", help="name the run that holds a worktree")
    worktree_parser.add_argument("run_root", type=Path, nargs="?", default=None, help="the directory holding the execute/ run directories, `ocs state-dir runs` when left out")
    worktree_parser.add_argument("worktree", type=Path, nargs="?", default=None, help="any path inside the worktree to ask about, the project `ocs state-dir` resolves when left out")
    start_parser = commands.add_parser("start", help="first checkpoint of a run")
    start_parser.add_argument("destination", type=Path, nargs="?",
                              help="state.json path; omit and pass --slug (with --run-root, or alone) to have one named for you")
    start_parser.add_argument("--run-root", type=Path, default=None,
                              help="mint <run-root>/<YYMMDD-HHMMSS>-<slug>/state.json instead of naming it; used with --slug")
    start_parser.add_argument("--slug", default=None, help="run slug, which mints the state path under --run-root, or under `ocs state-dir runs/execute` without it")
    start_parser.add_argument("--kind", choices=("plan", "brief"), required=True)
    start_parser.add_argument("--input", type=Path, default=None, dest="reference", help="plan path")
    start_parser.add_argument("--summary", default=None, help="brief text")
    start_parser.add_argument("--declared-status", default=None, help="the plan's own status, when it has one")
    start_parser.add_argument("--worktree", type=Path, default=None, help="any path inside the canonical worktree, the project `ocs state-dir` resolves when left out")
    start_parser.add_argument("--tasks", type=Path, required=True, dest="tasks_path",
                              help="JSON array of tasks, each with id, title, scope, completion_condition, verification_path, rationale")
    start_parser.add_argument("--primed", action="store_true",
                              help="under --review task, after a BLOCK correction, the reviewer that raised it may review the whole result again, with the earlier findings and the lead's change summary as history, never as what to check, and its verdict counts; recorded and inert under --review final")
    start_parser.add_argument("--executor", choices=("lead",), default=None,
                              help="the lead may implement a task itself, citing at dispatch the files it read, in its scope or tracked in the worktree; fixed for the run's whole life")
    start_parser.add_argument("--lead", action="store_true",
                              help="shorthand for --executor lead; an --executor naming another value is refused")
    start_parser.add_argument("--max-rounds", type=int, default=None, dest="max_rounds",
                              help="under --review task, at most n rounds per task, round 0 through n-1; stops a task blocked, unapproved, when a BLOCK is still open past the last of them; under --review final, at most n blocked final-audit passes")
    start_parser.add_argument("--review", choices=REVIEW_MODES, default="final",
                              help="per-task acceptance on the lead's re-run with optional reviewers (final, the default), or a fresh independent reviewer per task and correction (task); fixed for the run's whole life")
    flow_group = start_parser.add_mutually_exclusive_group()
    flow_group.add_argument("--flow", type=str, default=None, metavar="FSD_STATE",
                            help="join this fsd run (its state.json) instead of detecting one")
    flow_group.add_argument("--no-flow", action="store_true", dest="no_flow", help="do not join an fsd run")
    start_parser.add_argument("--next", dest="next_action", default=None)

    amend_parser = commands.add_parser("amend", usage="%(prog)s [-h] --reason REASON [--summary SUMMARY] [--next NEXT_ACTION] [state.json]", help="the input changed: re-hash it and record why")
    amend_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    amend_parser.add_argument("--reason", required=True, help="what changed and who ruled it")
    amend_parser.add_argument("--summary", default=None, help="the new text, for a brief input; a plan input is re-read from its path")
    amend_parser.add_argument("--next", dest="next_action", default=None)

    dispatch_parser = commands.add_parser("dispatch", usage="%(prog)s [-h] [--lead] [--cite PATH[:LINE]] [--delegated-because REASON] [--lane-plan PATH] [--next NEXT_ACTION] [state.json] task-id [task-id ...]", help="pending -> implementing, sealing the scope")
    dispatch_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    dispatch_parser.add_argument("task_ids", nargs="+", metavar="task-id", help=TASK_ID_HELP)
    dispatch_parser.add_argument("--lead", action="store_true", help="the lead implements this one task itself; needs a run started with --executor lead and at least one --cite")
    dispatch_parser.add_argument("--cite", action="append", default=None, metavar="PATH[:LINE]", help="a repository-relative path of a file the lead read, repeatable; only with --lead: one inside the task's scope, or any file git tracks in the worktree")
    dispatch_parser.add_argument("--delegated-because", dest="delegated_because", default=None, metavar="REASON", help="why the lead delegates this task instead of implementing it; required on a run started with --executor lead for a task dispatched without --lead, refused on any other run")
    dispatch_parser.add_argument("--lane-plan", dest="lane_plan", type=Path, default=None, metavar="PATH", help="hand this one delegated task to a child session in a worktree of its own: the lane plan is a file under <run dir>/lanes/ carrying `final-audit: parent`; records the intent, and the next action is the toss command (see lanes.md)")
    dispatch_parser.add_argument("--next", dest="next_action", default=None)

    lane_parser = commands.add_parser("lane", usage="%(prog)s [-h] (--toss-output FILE | --stopped --reason REASON [--discard]) [--next NEXT_ACTION] [state.json] task-id", help="record a worktree lane's launch, or that its work will not be merged")
    lane_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    lane_parser.add_argument("task_id", metavar="task-id", help=TASK_ID_HELP)
    lane_parser.add_argument("--toss-output", dest="toss_output", type=Path, default=None, metavar="FILE", help="the output of the `ocs toss` that launched the child, once, on an implementing task that holds the intent record")
    lane_parser.add_argument("--stopped", action="store_true", help="the lane's work will not be merged as it stands; refused while the child run is active or unstarted")
    lane_parser.add_argument("--reason", default=None, help="why the lane is stopped, with --stopped")
    lane_parser.add_argument("--discard", action="store_true", help="with --stopped, or again on a stopped lane: what the child committed is dropped, so the lane may be removed")
    lane_parser.add_argument("--next", dest="next_action", default=None)

    park_parser = commands.add_parser("park", usage="%(prog)s [-h] --question QUESTION [--ref REF] [--next NEXT_ACTION] [state.json] task-id [task-id ...]", help="pending|implementing|correcting -> parked")
    park_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    park_parser.add_argument("task_ids", nargs="+", metavar="task-id", help=TASK_ID_HELP)
    park_parser.add_argument("--question", required=True, help="the decision, as asked")
    park_parser.add_argument("--ref", default=None, help="the caller's id for the decision, e.g. Q1")
    park_parser.add_argument("--next", dest="next_action", default=None)

    unpark_parser = commands.add_parser("unpark", usage="%(prog)s [-h] [--next NEXT_ACTION] [state.json] task-id [task-id ...]", help="parked -> pending")
    unpark_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    unpark_parser.add_argument("task_ids", nargs="+", metavar="task-id", help=TASK_ID_HELP)
    unpark_parser.add_argument("--next", dest="next_action", default=None)

    withdraw_parser = commands.add_parser("withdraw", usage="%(prog)s [-h] --reason REASON [--next NEXT_ACTION] [state.json] task-id [task-id ...]", help="pending|parked -> withdrawn; done, holds no scope")
    withdraw_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    withdraw_parser.add_argument("task_ids", nargs="+", metavar="task-id", help=TASK_ID_HELP)
    withdraw_parser.add_argument("--reason", required=True, help="why the task will not run, recorded in the completed receipt")
    withdraw_parser.add_argument("--next", dest="next_action", default=None)

    submit_parser = commands.add_parser("submit", usage="%(prog)s [-h] --verification VERIFICATION [--next NEXT_ACTION] [state.json] task-id", help="implementing|correcting|verifying -> reviewing")
    submit_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    submit_parser.add_argument("task_id", metavar="task-id", help=TASK_ID_HELP)
    submit_parser.add_argument("--verification", type=Path, required=True, help="JSON array of {command, exit_code}, one entry per command that was run")
    submit_parser.add_argument("--next", dest="next_action", default=None)

    review_parser = commands.add_parser("review", usage="%(prog)s [-h] [--lanes LANES | --roles ROLES [--fixed ROLE#N] [--carried ROLE#N=REASON]] [--verification VERIFICATION] [--next NEXT_ACTION] [state.json] task-id", help="reviewing -> accepted | correcting, on the lead's re-run or the lanes")
    review_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    review_parser.add_argument("task_id", metavar="task-id", help=TASK_ID_HELP)
    review_parser.add_argument("--lanes", type=Path, default=None, help="JSON array of lanes, each {role, verdict, fresh, independent, findings}, one lane per role")
    review_parser.add_argument("--roles", default=None, help="the roles dispatched, comma-separated: the lanes are the reports they filed with file-report for this round, in this order")
    review_parser.add_argument("--fixed", action="append", default=[], metavar="ROLE#N", help="with --roles: finding N (from 0) of that role's report is fixed, as `fixed: true` in a lanes file; repeatable")
    review_parser.add_argument("--carried", action="append", default=[], metavar="ROLE#N=REASON", help="with --roles: finding N of that role's report is carried for REASON, as `carried_because` in a lanes file; repeatable")
    review_parser.add_argument("--verification", type=Path, default=None, help="the lead's re-run of the task's verification on the current tree, a JSON array of {command, exit_code} (or {skipped, reason} for a verification_path entry that cannot be run); required to accept on a final run, except round 0 of the lead's own task; under task, run on the corrected tree")
    review_parser.add_argument("--next", dest="next_action", default=None)

    file_parser = commands.add_parser("file-report", usage="%(prog)s [-h] --role ROLE [--primed] [--file FILE] [state.json] task-id", help="a lane files its report")
    file_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    file_parser.add_argument("task_id", metavar="task-id", help=TASK_ID_HELP)
    file_parser.add_argument("--role", required=True, help="the lane's role, e.g. code-reviewer or kein-legacy:code-reviewer; the two name one report")
    file_parser.add_argument("--primed", action="store_true", help="the lane is the reviewer that raised the BLOCK this round closes, so it files fresh: false")
    file_parser.add_argument("--file", type=Path, default=None, dest="report_file", help="read the report from this file, a JSON object or text holding one fenced json block; default stdin")

    reopen_parser = commands.add_parser("reopen-lane", usage="%(prog)s [-h] --role ROLE [state.json] task-id", help="reopen a lane")
    reopen_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    reopen_parser.add_argument("task_id", metavar="task-id", help=TASK_ID_HELP)
    reopen_parser.add_argument("--role", required=True, help="the lane's role")
    lanes_parser = commands.add_parser("lanes", usage="%(prog)s [-h] [state.json] task-id", help="the lanes that have filed for the task's round", description="One summary line per lane that filed for the task's current round. State records no dispatch, so a lane that never filed is absent and not named as missing: compare the list with the roles you dispatched before `review --roles`. Reads only; writes nothing.")
    lanes_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    lanes_parser.add_argument("task_id", metavar="task-id", help=TASK_ID_HELP)

    reconfirm_parser = commands.add_parser("reconfirm", usage="%(prog)s [-h] (--lanes LANES | --verification VERIFICATION) [--next NEXT_ACTION] [state.json] [task-id]", help="accepted -> accepted | correcting after an amendment")
    reconfirm_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    reconfirm_parser.add_argument("task_id", metavar="task-id", nargs="?", default=None, help=TASK_ID_HELP + "; only with --verification")
    reconfirm_parser.add_argument("--lanes", type=Path, default=None, help="JSON array with one entry per task, each {task_id, role, verdict, fresh, independent, input_sha256, findings}, input_sha256 being the hash of the amended input the lane judged")
    reconfirm_parser.add_argument("--verification", type=Path, default=None, help="on a final run, with a task-id: the lead's re-run of that task's verification path on the current tree, a JSON array of {command, exit_code} (or {skipped, reason} for a verification_path entry that cannot be run); green moves the task to the amended revision, red opens a correction")
    reconfirm_parser.add_argument("--next", dest="next_action", default=None)

    audit_parser = commands.add_parser("audit", usage="%(prog)s [-h] (--verification FILE | --lanes LANES) [--next NEXT_ACTION] [state.json]", help="final audit: open on this tree, or record a pass")
    audit_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    audit_parser.add_argument("--verification", type=Path, default=None, help="JSON array of {command, exit_code}, all green, run on the tree the lanes will read: enters final_audit with it as the run's latest verification")
    audit_parser.add_argument("--lanes", type=Path, default=None, help="JSON array of lanes, each {role, verdict, fresh, independent, findings}, one lane per role, that read the verified tree: records a pass")
    audit_parser.add_argument("--next", dest="next_action", default=None)

    abort_parser = commands.add_parser("abort", usage="%(prog)s [-h] --reason REASON [state.json]", help="any nonterminal run -> aborted")
    abort_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    abort_parser.add_argument("--reason", required=True, help="why the run stops, recorded in the aborted receipt")

    # `allow_abbrev=False`, so `--waive` is refused rather than resolved to `--waive-audit`: the waiver hook matches the flag's full text only.
    close_parser = commands.add_parser("close", allow_abbrev=False, usage="%(prog)s [-h] [--waive-audit REASON] [state.json]", help="final_audit -> completed, before committing")
    close_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    close_parser.add_argument("--waive-audit", dest="waive_audit", default=None, metavar="REASON", help="complete without the final-audit checkpoint or binding, keeping every other completion rule, and record audit_waiver")

    checkpoint_parser = commands.add_parser("checkpoint", usage="%(prog)s [-h] [state.json] candidate.json", help="promote a candidate state")
    checkpoint_parser.add_argument("destination", metavar="state.json", help=STATE_OPERAND_HELP)
    checkpoint_parser.add_argument("candidate", type=Path, metavar="candidate.json", help="the hand-authored candidate state")
    argv = sys.argv[1:]
    default_state = False
    try:
        retried = False
        try:
            args = parser.parse_args(argv)
        except _Usage as first:
            args = None
            if argv and argv[0] in PER_RUN_COMMANDS:
                try:
                    args = parser.parse_args([argv[0], STATE_LEFT_OUT, *argv[1:]])
                    retried = True
                except _Usage as second:
                    first.retry = second
            if args is None:
                raise first
        if args.command in PER_RUN_COMMANDS:
            left_out = retried
            # The operand is kept as it was typed until the rule below has read it, since a task id is not a path and `Path` would rewrite `./t1` as `t1`.
            state_operand: Optional[Path] = None if left_out else Path(args.destination)
            task_ids: List[str] = []
            if args.command in TASK_ARITY:
                # A first operand ending in `.json` is the state; otherwise every operand is a task id.
                # That is a rule about the spelling and not about a file on disk, so a mistyped path is refused for the file it names and never read as a task.
                ids = list(args.task_ids) if args.command in ("dispatch", "park", "unpark", "withdraw") else ([] if args.task_id is None else [args.task_id])
                operands = ([] if left_out else [str(args.destination)]) + ids
                state_operand = Path(operands[0]) if operands and operands[0].endswith(".json") else None
                task_ids = operands[1:] if state_operand is not None else operands
                least, most = TASK_ARITY[args.command]
                if len(task_ids) < least:
                    hint = f" ({operands[0]} ends in .json, so it was taken as the state path)" if state_operand is not None else ""
                    raise _Usage(commands.choices[args.command], "the following arguments are required: task-id" + hint)
                if most is not None and len(task_ids) > most:
                    raise _Usage(commands.choices[args.command], "unrecognized arguments: " + " ".join(task_ids[most:]))
            if state_operand is None:
                try:
                    state_operand = resolve_default_state()
                except (OSError, UnicodeError, ValueError) as error:
                    print(error, file=sys.stderr)
                    return 1
                default_state = True
            args.destination = state_operand
            args.state = state_operand
            args.task_ids = task_ids
            args.task_id = task_ids[0] if task_ids else None
    except _Usage as usage:
        _usage_exit(usage)
        return 2

    def refuse(message: Any) -> int:
        # A refusal after the state was found by default says which run it is, so a lead that left the path out can tell.
        print(f"{args.destination}: {message}" if default_state else message, file=sys.stderr)
        return 1

    def echo_state() -> None:
        # A command given its state path prints nothing on success, since the caller already holds it; one that found the run by default prints the path it found, so the lead sees which run it touched.
        if default_state:
            print(args.destination)

    try:
        if args.command == "validate":
            payload = _load(args.state)
            errors = validate_state(payload, args.state, _legacy_findings(payload), existing_stamps=_existing_stamps(payload), existing_roles=_existing_roles(payload))
            if errors:
                for line in _collapsed(errors):
                    refuse(line)
                return 1
            return 0
        if args.command == "reconcile":
            result = reconcile(args.state)
            print(json.dumps(result, sort_keys=True))
            return 0 if result["valid"] and result["input_matches"] and result["worktree_matches"] else 1
        if args.command == "check-worktree":
            run_root = args.run_root
            worktree = args.worktree
            if run_root is None or worktree is None:
                default_root = default_run_root()
                run_root = run_root if run_root is not None else default_root.parent
                worktree = worktree if worktree is not None else default_worktree(default_root, "pass the worktree")
            occupant = find_occupying_run(run_root, worktree)
            print(json.dumps({"occupying_state": str(occupant) if occupant else None}))
            return 1 if occupant else 0
        if args.command == "amend":
            amend(args.destination, args.reason, args.summary, args.next_action)
            echo_state()
            return 0
        if args.command == "dispatch":
            dispatch(args.destination, args.task_ids, args.next_action, args.lead, args.cite, args.delegated_because, args.lane_plan)
            echo_state()
            return 0
        if args.command == "lane":
            lane_record(args.destination, args.task_id, args.toss_output, args.stopped, args.reason, args.discard, args.next_action)
            echo_state()
            return 0
        if args.command == "park":
            park(args.destination, args.task_ids, args.question, args.ref, args.next_action)
            echo_state()
            return 0
        if args.command == "unpark":
            unpark(args.destination, args.task_ids, args.next_action)
            echo_state()
            return 0
        if args.command == "withdraw":
            withdraw(args.destination, args.task_ids, args.reason, args.next_action)
            echo_state()
            return 0
        if args.command == "submit":
            submit(args.destination, args.task_id, args.verification, args.next_action)
            echo_state()
            return 0
        if args.command == "review":
            roles = None
            if args.roles is not None:
                roles = [item.strip() for item in args.roles.split(",")]
                if not all(roles):
                    raise ValueError("--roles must name roles separated by commas, with none left empty")
            advanced = review(args.destination, args.task_id, args.lanes, args.verification, args.next_action, roles, args.fixed, args.carried)
            echo_state()
            return 0 if advanced else 1
        if args.command == "file-report":
            text = args.report_file.read_text() if args.report_file is not None else sys.stdin.read()
            # The line is the lane's final message, so a command that found the run by default still prints nothing else.
            print(file_report(args.destination, args.task_id, args.role, text, args.primed))
            return 0
        if args.command == "reopen-lane":
            reopen_lane(args.destination, args.task_id, args.role)
            echo_state()
            return 0
        if args.command == "lanes":
            for line in lanes(args.destination, args.task_id):
                print(line)
            return 0
        if args.command == "reconfirm":
            confirmed = reconfirm(args.destination, args.lanes, args.next_action, args.task_id, args.verification)
            echo_state()
            return 0 if confirmed else 1
        if args.command == "audit":
            audited = audit(args.destination, args.verification, args.lanes, args.next_action)
            echo_state()
            return 0 if audited else 1
        if args.command == "abort":
            abort(args.destination, args.reason)
            echo_state()
            return 0
        if args.command == "close":
            close(args.destination, args.waive_audit)
            echo_state()
            print(_close_summary(_load(args.destination)), file=sys.stderr)
            return 0
        if args.command == "start":
            if args.lead:
                args.executor = "lead"
            destination = _resolve_start_destination(args)
            if args.worktree is None:
                args.worktree = default_worktree(default_run_root(), "pass --worktree")
            input_path = os.path.abspath(args.reference) if args.reference is not None else None
            pointer, notice = _flow.resolve_flow(destination, "execute", _flow.canonical_root(args.worktree), args.flow, args.no_flow, args.kind == "plan", input_path)
            start(destination, args.kind, args.reference, args.summary, args.declared_status,
                  args.worktree, args.tasks_path, args.next_action, args.primed, args.max_rounds, pointer, args.executor, args.review)
            if notice is not None:
                print(notice, file=sys.stderr)
            print(destination)
            return 0
        checkpoint(args.destination, args.candidate)
        echo_state()
        return 0
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        return refuse(error)


if __name__ == "__main__":
    raise SystemExit(main())
