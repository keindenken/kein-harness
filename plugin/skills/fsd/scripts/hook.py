#!/usr/bin/env python3
"""fsd's stage-transition hooks -- modes `stop`, `pre-write`, `post-skill`, `post-bash` -- for the placement a probe selected: declared in `fsd`'s own SKILL.md frontmatter, not in `plugin/hooks/hooks.json`. The probe found frontmatter Stop and PreToolUse still fire after the model invokes a nested, model-invocable skill, and that a frontmatter `PostToolUse` `Skill` hook's input reliably carries the exact `skill` string the model wrote -- verbatim, in both the qualified (`kein:<stage>`) and bare (`<stage>`) forms it can take -- so `post-skill` below reads that field directly rather than requiring the lead to run `ocs state fsd enter <stage>` unconditionally. A probe on 2026-09-19 further confirmed a frontmatter `PostToolUse` `Bash` hook receives `tool_input.command` (the exact shell text run) and `tool_response.stdout` (its captured stdout); `post-bash` below reads `tool_input.command` and ignores `tool_response.stdout`.

Every mode allows by default and only ever acts on positive evidence. `stop` and `pre-write` act on `fsd`'s own `gap()`, imported here read-only exactly as `fsd/scripts/state.py` itself imports `execute`'s and `ralplan`'s internals -- nothing here re-derives what counts as a gap. `stop` alone also blocks on one further condition `gap()` deliberately never raises a row for: an `active` run with no gap whose own `stages` map and `lifecycle` still show a genuinely running stage that is neither `interview` nor an interactive document stage (`_running_stage`, `_active_no_gap_reason`) -- derived here, in this file, from those two fields directly, since `gap()`'s own rows only ever fire for a stage that has not started yet or has already finished, never for one that is merely still going. That block is lifted when the payload's `background_tasks` lists a running subagent or `ocs team`/`ocs ask` shell the lead is waiting on (`_lane_still_running`). Both Stop blocks are bounded (`_stop_guard_allows`): a user turn, identified by the payload's `prompt_id`, gets at most `STOP_BLOCK_CEILING` blocks, and a block that would repeat the previous one while `state.json` is unchanged is allowed, so the guard re-arms whenever the run moves and can never trap a session; `stop_hook_active` is not read, because it stays true for the rest of a turn after one block. `post-skill` and `post-bash` act on `fsd`'s own `enter`/`attach`, imported the same way -- nothing here re-derives what counts as a stage entry or a belonging association. Every path exits 0: `stop` blocks by printing `{"decision": "block", "reason": ...}`, `pre-write` denies by printing `hookSpecificOutput.permissionDecision: "deny"`, and every other outcome -- allow, an off-switch, no run, a corrupt or unreadable state, any exception -- is silent success. A block or deny reason that names `ocs state fsd closeout <state>` has `<state>` substituted with the resolved state.json path before it is printed, so the reason is a command the lead can run as-is rather than a template.

`post-bash` is what records the interview stage's association the moment its ledger is first validated, instead of `fsd`'s own state machine inferring it afterward from a directory listing or a worktree claim (see `state.py`'s "Stage association" section comment). A `ralplan` or `execute` run is not read from here at all: it writes its own `flow` pointer when it starts and `fsd` finds it by that pointer, so no Bash command text is parsed for those two stages, and a `start` command fed to this mode leaves the fsd state exactly as it was. It watches every Bash call for one command, `ocs validate interview ledger <path>`, since interview has no `start` builder of its own -- its ledger is written directly by the interview skill -- and this validator is the one command `interview/SKILL.md`'s own `<Ledger>` section says always runs against it, both before relying on an active ledger and before accepting a terminal receipt, so its own `<path>` argument stands in for a printed destination. The command text is split on its own literal newlines first, with each heredoc body (`<<'EOF'`/`<<EOF` through its own terminator line) skipped outright rather than read as commands, and each remaining line is tokenized with a punctuation-aware `shlex.shlex` pass (`punctuation_chars=True`, `whitespace_split=True`) that splits `;`, `&&`, `||`, and `|` into their own tokens wherever they appear in the line -- including one glued straight onto the previous word (`cd x; ocs ...`), which a plain `shlex.split` pass leaves stuck to its neighbour instead of surfacing as its own token. A chained command (`cd x && ocs validate interview ledger <path>`) is matched segment by segment against the command's own leading tokens, after a segment's own leading `VAR=value` assignments are stripped, rather than a substring search of the whole line; a quoted argument -- a ledger path holding a space -- comes back unquoted the way the shell itself would hand it to the underlying command; and every matching segment across the whole command is considered, in order, not only the first one found. A relative argument is resolved against the cwd that Bash call actually ran in, falling back to the project root only when that cwd is unusable; a shell-substituted argument (`$(...)`, a backtick, `$VAR`/`${VAR}`) names its value only at the shell's own hands, never in the literal command text, so it cannot be resolved at all and the command yields no candidate. Each candidate is checked with `fsd`'s own strict interview belonging test (`_interview_candidate_belongs`) before ever being attached; a candidate that fails it -- a ledger that is not active, or one whose repository or output path is not this flow's -- is left exactly as unassociated as if `post-bash` had never run at all. `post-bash` never blocks and never raises.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

WRITE_TOOL_NAMES = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})

# Both forms a real Skill-tool call was measured to leave verbatim in `tool_input.skill`: qualified `kein:<stage>` and bare `<stage>`. Neither is normalized to the other by the runtime, so both map here, and the bare form stays despite the collision risk it carries. This dict is the fast path for the built-in stages; a name outside it is looked up among the document stages of the run's own pipeline (`_document_stage_for_skill`).
_STAGE_BY_SKILL_NAME: Dict[str, str] = {}
for _stage in ("interview", "ralplan", "execute"):
    _STAGE_BY_SKILL_NAME[f"kein:{_stage}"] = _stage
    _STAGE_BY_SKILL_NAME[_stage] = _stage

# The one Bash command `post-bash` watches, as a token sequence rather than a substring match. Interview has no `start` of its own; its candidate is read from this command's own trailing argument, since a successful validation prints nothing to stdout.
_INTERVIEW_LEDGER_TOKENS = ("ocs", "validate", "interview", "ledger")

# A shell construct -- command substitution (`$(...)`, a backtick) or a variable expansion (`$VAR`, `${VAR}`) -- whose actual value is filled in by the shell that ran this command, never present in `tool_input.command`'s own literal text.
_SHELL_SUBSTITUTION = re.compile(r"\$\(|`|\$\{|\$[A-Za-z_][A-Za-z0-9_]*")

# A heredoc's own opening marker -- `<<EOF`, `<<-EOF`, `<<'EOF'`, `<<"EOF"`, with or without the space either side commonly carries -- captured so its own body's lines (through the line that repeats the delimiter alone) can be skipped rather than read as commands of their own. Group 1 is the `-` of `<<-`, present or not; group 3 is the delimiter word itself.
_HEREDOC_MARKER = re.compile(r"<<(-)?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")

# A leading `VAR=value` assignment -- one or more of which a shell strips off the front of a segment before running the command itself, the same way `env FOO=1 BAR=2 real-command` or a bare `FOO=1 real-command` line never reads `FOO=1` as the command's own first word.
_VAR_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

# The Stop guard blocks at most this many times per user turn (keyed by the payload's `prompt_id`), then allows every later Stop of that turn: the hard escape, since `stop_hook_active` stays true for the rest of a turn after one block and the harness's own cap resets on every tool call, so neither bounds a block whose cause the lead cannot clear.
STOP_BLOCK_CEILING = 3

# The per-turn counter, in the fsd run directory beside `state.json`.
STOP_GUARD_FILE = "stop-guard.json"


def _looks_shell_substituted(token: str) -> bool:
    """Whether `token` carries a shell construct whose value this function can never read from the literal command text alone. Such a token cannot be resolved at all, so the command it names a candidate for yields no candidate rather than a wrong one."""
    return bool(_SHELL_SUBSTITUTION.search(token))


def _lines_without_heredoc_bodies(command: str):
    """`command`'s own lines, in order, with every heredoc body dropped outright: once a line's own text matches `_HEREDOC_MARKER`, every following line is skipped -- unparsed, never tokenized -- through and including the terminator line, since that body is data a command reads, never a command of its own. The heredoc's own opening line (`cat <<'EOF'`, say) is kept and tokenized normally; only the body and its own terminator line are dropped. Terminator matching follows POSIX, not a loose `.strip()`: for a plain `<<DELIM`, `<<'DELIM'`, or `<<\"DELIM\"` marker, the terminator is a line *exactly* equal to `DELIM` -- no leading or trailing whitespace tolerated, so an indented line that merely reduces to the delimiter under stripping (`  EOF`) does not end the heredoc and its own body -- which can otherwise read exactly like one of the three commands `post-bash` watches -- is correctly still skipped. Only `<<-DELIM` strips leading whitespace at all, and only *tabs*, never spaces, from each candidate terminator line before comparing it to `DELIM`, matching the one shell feature `<<-` actually provides. A heredoc whose terminator never appears -- a command still being typed, or one this file cannot fully make sense of -- reads as the rest of `command` simply having no more lines rather than raising."""
    lines = command.splitlines()
    kept = []
    index = 0
    while index < len(lines):
        line = lines[index]
        kept.append(line)
        marker = _HEREDOC_MARKER.search(line)
        if marker is not None:
            strip_leading_tabs = marker.group(1) is not None
            delimiter = marker.group(3)
            index += 1
            while index < len(lines):
                candidate = lines[index].lstrip("\t") if strip_leading_tabs else lines[index]
                if candidate == delimiter:
                    break
                index += 1
            index += 1  # also drop the terminator line itself, once found; past the end is a harmless no-op
            continue
        index += 1
    return kept


def _strip_leading_assignments(segment):
    """`segment` with its own leading `VAR=value` tokens removed, so a segment such as `KEIN_STATE_ROOT=/tmp ocs validate interview ledger <path>` is still matched by its own actual command's leading tokens rather than by the assignment sitting in front of them."""
    index = 0
    while index < len(segment) and _VAR_ASSIGNMENT.match(segment[index]):
        index += 1
    return segment[index:]


def _chain_segments(command: str):
    """Every `;`/`&&`/`||`/`|`-separated segment of `command`, in execution order, with each segment's own leading `VAR=value` assignments already stripped. `command` is split on its own literal newlines first (`_lines_without_heredoc_bodies`, which also drops every heredoc body outright, since a heredoc body's own lines are never commands), and each remaining line is tokenized on its own with a punctuation-aware `shlex.shlex` pass (`punctuation_chars=True`, `whitespace_split=True`) rather than the plain `shlex.split` an earlier version used: punctuation-aware tokenizing splits `;`, `&&`, `||`, and `|` into their own tokens wherever they appear in the line, including one glued straight onto the previous word (`cd x; ocs ...`), which `shlex.split` instead leaves stuck to its neighbour as one token (`x;`) that never matches anything. A line whose own quoting is unbalanced is not a command this function can ever match, so that one line simply contributes no segments rather than raising and losing every other line's own segments with it."""
    segments = [[]]
    for line in _lines_without_heredoc_bodies(command):
        try:
            lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
            lexer.whitespace_split = True
            tokens = list(lexer)
        except ValueError:
            continue
        for token in tokens:
            if token in ("&&", ";", "||", "|"):
                segments.append([])
            else:
                segments[-1].append(token)
        segments.append([])  # a line break is itself a segment boundary, the same as a `;` would be
    return [_strip_leading_assignments(segment) for segment in segments if segment]


def _segment_candidate(segment):
    """`("interview", ledger_path_token)` for a chain segment that names `ocs validate interview ledger <path>`, matched by its own leading tokens rather than a substring search of the whole line -- `(None, None)` for every other segment, a `ralplan`/`execute` `start` included: those two runs join through the `flow` pointer their own `start` writes, never through this hook. The candidate is the segment's own trailing argument, since a successful validation prints nothing to stdout at all."""
    if (
        tuple(segment[: len(_INTERVIEW_LEDGER_TOKENS)]) == _INTERVIEW_LEDGER_TOKENS
        and len(segment) > len(_INTERVIEW_LEDGER_TOKENS)
    ):
        return "interview", segment[len(_INTERVIEW_LEDGER_TOKENS)]
    return None, None


def _matched_segments(command: str):
    """`[(stage, ledger_path_token), ...]` for every chain segment of `command` that names `ocs validate interview ledger <path>`, in the order those segments appear -- `[]` when none does. `mode_post_bash` tries each in turn rather than stopping at the first, since a command can genuinely carry more than one such segment (two chained `ocs validate interview ledger` calls, say) and the first is not guaranteed to be the one that actually belongs."""
    return [(stage, ledger_token) for stage, ledger_token in (
        _segment_candidate(segment) for segment in _chain_segments(command)
    ) if stage is not None]


def _resolve_relative_argument(text: str, execute_module, payload: Dict[str, Any]) -> Path:
    """A relative argument named in the Bash command's own text -- the interview ledger path -- resolved against the cwd that Bash call actually ran in (`payload["cwd"]`, the same directory its own relative shell arguments are relative to), falling back to the project root only when `cwd` itself is missing or unusable: a Bash call's own relative arguments are never relative to a git worktree root the lead never `cd`ed to."""
    candidate = Path(text)
    if candidate.is_absolute():
        return candidate
    cwd = payload.get("cwd")
    base = Path(cwd) if isinstance(cwd, str) and cwd else _canonical_worktree_root(execute_module, _resolution_pairs(payload)[0][1])
    return base / candidate


def _import_sibling(relative: str, name: str):
    path = Path(__file__).resolve().parents[2] / relative
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _config_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude"))


def _off_switch_present() -> bool:
    return (_config_dir() / "kein" / "fsd" / "hooks-off").is_file()


def _git_top_level(directory: Path) -> Optional[Path]:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], cwd=str(directory),
            capture_output=True, text=True, timeout=5,
        )
        top = result.stdout.strip()
        if result.returncode == 0 and top:
            return Path(top)
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _git_common_dir(directory: Path) -> Optional[Path]:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"], cwd=str(directory),
            capture_output=True, text=True, timeout=5,
        )
        common = result.stdout.strip()
        if result.returncode == 0 and common:
            return (directory / common).resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _same_repository(first: Path, second: Path) -> bool:
    """Whether two directories belong to one repository, a checkout and its linked worktrees sharing one git common directory. A directory in no repository is not the same as anything."""
    common = _git_common_dir(first)
    return common is not None and common == _git_common_dir(second)


def _state_dir_base(directory: Path, project_dir: bool) -> Path:
    """The `.agents/kein` directory `ocs state-dir` resolves for one directory, in its own order: `KEIN_STATE_ROOT` pins it outright; a `$CLAUDE_PROJECT_DIR` is taken literally (`project_dir`); any other directory is a `cwd`, which resolves to its git top level, or to the vendor config home when it is in no repository, as `ocs state-dir` does with no project in scope. A hook has no PATH guarantee that `ocs` is reachable to shell out to, so this mirrors the script rather than calling it."""
    if os.environ.get("KEIN_STATE_ROOT"):
        return Path(os.environ["KEIN_STATE_ROOT"]) / ".agents" / "kein"
    if project_dir:
        return directory / ".agents" / "kein"
    top = _git_top_level(directory)
    return top / ".agents" / "kein" if top is not None else _config_dir() / "kein"


def _resolution_pairs(payload: Dict[str, Any]) -> List[Tuple[Path, Path]]:
    """`(state dir base, reference directory)` for each place a run may live, in the order they are tried: the hook input's own `cwd` first, then `$CLAUDE_PROJECT_DIR`, and this process's cwd only when neither is there.

    `cwd` goes first because it is where the lead's Bash runs, and `ocs state-dir` there has no `CLAUDE_PROJECT_DIR` at all, so it writes a run under the git top level of that `cwd`. A hook process, by contrast, keeps the `CLAUDE_PROJECT_DIR` of the checkout the session was launched in, even after EnterWorktree moves the session into a linked worktree (measured for Stop, PreToolUse(Write), PostToolUse(Bash) and PostToolUse(Skill)). Reading it first searches the launch checkout and misses the run. It stays as the second answer for a `cwd` that holds no run, or for a payload with no usable `cwd`.

The order flips when the `cwd` is not in the same repository as `CLAUDE_PROJECT_DIR` (`_same_repository`, one git common directory): a Bash call that wandered into another repository must not make a hook act on that repository's own live run, as `ocs-state-dir`'s header warns, so `CLAUDE_PROJECT_DIR` goes first there and the `cwd` second. A linked worktree shares its checkout's common directory, so the EnterWorktree case keeps `cwd` first. A `cwd` that wandered into a sibling worktree of the same repository is not told apart from one that moved there on purpose."""
    cwd = payload.get("cwd")
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    pairs = []
    if isinstance(cwd, str) and cwd:
        pairs.append((_state_dir_base(Path(cwd), project_dir=False), Path(cwd)))
    if project_dir:
        pairs.append((_state_dir_base(Path(project_dir), project_dir=True), Path(project_dir)))
    if not pairs:
        pairs.append((_state_dir_base(Path(os.getcwd()), project_dir=False), Path(os.getcwd())))
    pairs = [pair for index, pair in enumerate(pairs) if pair not in pairs[:index]]
    if len(pairs) == 2 and not _same_repository(pairs[0][1], pairs[1][1]):
        pairs.reverse()
    return pairs


def _load_fsd_and_execute():
    fsd_module = _import_sibling("fsd/scripts/state.py", "_kein_hook_fsd_state")
    return fsd_module, fsd_module._execute


def _canonical_worktree_root(execute_module, reference: Path) -> Path:
    try:
        root, _ = execute_module.canonical_worktree(reference)
        return root
    except Exception:
        return reference.resolve()


def _find_active_state_path(fsd_module, execute_module, payload: Dict[str, Any]) -> Optional[Path]:
    for base, reference in _resolution_pairs(payload):
        found = fsd_module._find_nonterminal_fsd_run(base / "runs" / "fsd", _canonical_worktree_root(execute_module, reference))
        if found is not None:
            return found
    return None


def _gap_action(fsd_module, state_path: Path, gap_result: Dict[str, Any]) -> Optional[str]:
    """The reason text a block or deny prints, with `<state>` -- the literal placeholder `fsd`'s own `gap()` writes into a closeout-row action -- replaced by the resolved state.json path, `shlex.quote`d so the printed reason still runs as one valid argument when the state.json path itself sits under a repository path holding a space, so the printed reason is a command the lead can run directly rather than a template they still have to fill in.
    The substitution runs only on the part of the action before its first `fsd_module.CHAIN_SUFFIX_SEPARATOR`: a chained state's ralplan-pending row appends a chain suffix after that separator, naming each remaining acceptance criterion's own text verbatim, and a criterion whose own text happens to contain the literal string `<state>` -- one describing the placeholder itself, say -- must reach the lead exactly as written rather than rewritten into a state path that criterion never named. `gap()`'s own fixed text -- the literal templates it writes for every row -- never itself contains the separator character; only the chained ralplan-pending row deliberately appends one, to mark where its own suffix begins. A free-text value `gap()` interpolates into some other row (an idea's own multi-line summary at the entry-pending row, say, or a corrupted occupant's raw `phase` field) could still happen to carry a newline of its own, coincidentally identical to the separator, and `partition` would split there the same way -- that is a property of matching one plain character, not a guarantee that only the chain suffix can ever produce one. An action with no such split at all has its whole text as the head `partition` returns, so every `<state>` in it is substituted.
    `gap_result` is `fsd_module.gap(state, state_path)`'s own already-computed return value -- the caller's, not this function's, since `mode_stop` needs it for the gap-row check below and calling `gap()` a second time would re-read the linked run files off disk for no reason."""
    if gap_result.get("gap"):
        action = gap_result.get("action") or "advance the next stage"
        head, separator, tail = action.partition(fsd_module.CHAIN_SUFFIX_SEPARATOR)
        return head.replace("<state>", shlex.quote(str(state_path))) + separator + tail
    return None


def _active_no_gap_reason(state_path: Path, running_stage: str) -> str:
    """The reason text `mode_stop` blocks with when a run is `active`, `gap()` reports no gap, and `running_stage` -- what `mode_stop` already called `_running_stage` to get -- is not `None`, not `interview` and not an interactive document stage (see the comment beside `mode_stop`'s own call site for how "which stage is running" is decided, and for the guard that keeps a `None` `running_stage` from ever reaching this function). `running_stage` is never `None` here: `mode_stop` guards its own call site against that directly, rather than leaning on `_running_stage` returning `None` only when no stage has been entered at all -- a hand-authored state with every stage `skipped` still reaches `lifecycle: active` with no gap and `running_stage: None` (no builder writes that state; the guard is defensive), and `mode_stop`'s own guard is what actually keeps that shape out of here, not the shape being unreachable. This names only `running_stage` itself, never the state's own `next_action` (stale for exactly the span this block fires in -- `enter`, `attach`, and `closeout` all commit without ever rewriting it) and never `gap_result`'s own diagnosis (which only ever explains why a stage has no run linked yet, so it says nothing once the running stage genuinely has one, the ordinary case this block exists for): either would be a value baked into the string at the moment it printed, stale by the time it is read, so the reader is pointed at `ocs state fsd gap <state>` instead, to compute the run's own current answer fresh -- a diagnosis if the running stage still has no run linked, none if it does. Written as an instruction rather than a complaint: it demands the running stage keep moving -- checking that a lane it is waiting on is still alive before anything else, the mechanism behind the incident this whole block exists to prevent (a lead ending its turn waiting on a background lane that had silently stopped) -- and otherwise points at "Bringing the run to rest" in `closeout.md` for the two ways to end a run that genuinely should not continue, rather than spelling that procedure out here a second time. `closeout_md` is resolved from this file's own location (`plugin/skills/fsd/scripts/hook.py`), not from any worktree root, since the reference file it names ships with the plugin itself and is the same file regardless of which repository's run is blocking."""
    quoted_state = shlex.quote(str(state_path))
    closeout_md = (Path(__file__).resolve().parents[1] / "references" / "closeout.md").resolve()
    return (
        f"this run ({quoted_state}) is active and {running_stage} is the stage running. "
        f"If you are waiting on another lane, confirm it is still alive; ending this turn to wait for its notification is then fine. "
        f"Otherwise keep {running_stage} moving: `ocs state fsd gap {quoted_state}` says why it is stuck. "
        f"To pause or end the run instead, follow \"Bringing the run to rest\" in {closeout_md}."
    )


def _read_stdin_payload() -> Optional[Dict[str, Any]]:
    """The parsed JSON object, or `None` for anything that is not one: unreadable stdin, unparseable text, or JSON that parses to something other than an object -- an array, a string, a number, `null`. `None` is not coerced to an empty `{}` stand-in, because an empty dict still has every field a mode reads come back `None`/missing and so would still run the ordinary gap check and could still block or deny on whatever state happens to be on disk; `main` allows outright on `None` instead, before any mode runs at all."""
    try:
        raw = sys.stdin.read()
        parsed = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _allow() -> None:
    sys.exit(0)


def _block_stop(reason: str) -> None:
    print(json.dumps({"decision": "block", "reason": f"fsd: {reason}"}))
    sys.exit(0)


def _deny_pretool(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"fsd: {reason}",
        },
    }))
    sys.exit(0)


def _resolve(payload: Dict[str, Any]) -> Optional[Tuple[Any, Path, Dict[str, Any]]]:
    """`None` on anything that is not a live gap check: off-switch, no importable state machine, no associated nonterminal run, or a state file that does not load. Every caller treats `None` as allow, so a resolution failure of any kind is indistinguishable here from there being no gap."""
    if _off_switch_present():
        return None
    fsd_module, execute_module = _load_fsd_and_execute()
    state_path = _find_active_state_path(fsd_module, execute_module, payload)
    if state_path is None:
        return None
    state = fsd_module._load(state_path)
    return fsd_module, state_path, state


def _running_stage(fsd_module, state: Dict[str, Any]) -> Optional[str]:
    """Which stage `mode_stop` reports as running, read from the state's own `stages` map: the *last* stage in the state's own stage order (its `pipeline`, or the default `interview`, `ralplan`, `execute`, then `closeout`) whose own `status` reads `entered` -- with no regard for whether that stage's own run is linked, or linked and complete. A stage's status is never reset back to `pending` once it is `entered` -- `interview` and `ralplan` stay `entered` for the rest of the run the moment they are -- except by `resume`, which resets `closeout` back to `pending` every time it runs (win or lose, `resume`'s own docstring says so unconditionally) and can also demote a nonterminal `execute` back to `pending` while still keeping its `run` link. That demotion is why the *last* entered stage, not the first one still carrying that mark from earlier, is the one this function reports for the ordinary case: once `ralplan` is entered, `interview`'s own status is still `entered` too, but `interview` is no longer what is running. `resume`-demoted `execute` is the one case where that rule stops matching what is actually in progress: once `execute` is back to `pending`, `ralplan` is once again the last stage still marked `entered`, so this function reports `ralplan`, and `_active_no_gap_reason` names `ralplan`, not `execute`, as the stage running, even though `execute` is the stage due to be resumed. That is a chosen limit, not a missed one -- a link-aware second pass that would catch it was tried and deleted as unreachable in an earlier round -- and its cost is a misdirected first sentence on a low-frequency path, not a stall: the block still fires, and its pointer to closeout.md's own "Bringing the run to rest" is still the run's own real next step for ending it, regardless of which stage name leads the sentence. `None` when no stage has been entered at all -- the ordinary case, which `gap()`'s own entry-stage-pending row already turns into a `gap: True` block before this is ever reached, so this reads as "nothing to run yet" rather than a real case `mode_stop` has to allow for -- and also, defensively, for a hand-authored state no builder writes: every stage `skipped`, `lifecycle` still `active`, and `gap()` reporting no gap. `mode_stop` does not lean on the ordinary case alone to keep that second shape out of `_active_no_gap_reason`; it guards its own call site against a `None` `running_stage` directly."""
    stages = state.get("stages") or {}
    running = None
    for stage in fsd_module._stage_order(state):
        if (stages.get(stage) or {}).get("status") == "entered":
            running = stage
    return running


def _is_interactive_document(fsd_module, state: Dict[str, Any], stage: str) -> bool:
    """Whether `stage` is a document stage whose entry marks its skill interactive, so a turn may end while it runs; the interview is exempt by name, not through this."""
    entry = (state.get("stages") or {}).get(stage)
    return fsd_module._is_document_stage(stage) and isinstance(entry, dict) and entry.get("interactive") is True


def _document_stage_for_skill(fsd_module, state: Dict[str, Any], skill_name: str) -> Optional[str]:
    """The first document stage of the run's pipeline whose `skill` is `skill_name` or whose part after the last `:` is, else `None`: `probe` and `kein:probe` both name a stage whose skill is `kein:probe`."""
    stages = state.get("stages")
    if not isinstance(stages, dict):
        return None
    for stage in fsd_module._pipeline(state):
        entry = stages.get(stage)
        skill = entry.get("skill") if isinstance(entry, dict) else None
        if fsd_module._is_document_stage(stage) and isinstance(skill, str) and skill_name in (skill, fsd_module._skill_short_name(skill)):
            return stage
    return None


def _completed_document(fsd_module, state: Dict[str, Any], gap_result: Dict[str, Any]) -> Optional[Tuple[str, str]]:
    """`(output, "Approved" | "Aborted")` when the row `gap_result` names was completed by a document stage that reads so, else `None`."""
    completed = gap_result.get("completed")
    if not isinstance(completed, str) or not fsd_module._is_document_stage(completed):
        return None
    word = {"approved": "Approved", "aborted": "Aborted"}.get(fsd_module._document_state(state, completed))
    return (state["stages"][completed]["output"], word) if word is not None else None


def _is_same_file(file_path: Any, output: str, cwd: Any) -> bool:
    """Whether a tool's `file_path` names `output`, compared by resolved path because a macOS temporary directory is a symlink and a write may spell it either way."""
    if not isinstance(file_path, str) or not file_path:
        return False
    try:
        base = Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()
        return (base / file_path).resolve() == Path(output).resolve()
    except (OSError, ValueError):
        return False


def _lane_still_running(payload: Dict[str, Any]) -> bool:
    """Whether the Stop payload's `background_tasks` lists a running task the lead is legitimately waiting on: a subagent, or a shell whose command is only `ocs team`/`ocs ask` calls with optional `cd` and `tee` segments. A finished task leaves the list; a dev server or other shell never ends, so a shell with any other segment is not counted (measured in the wiki finding 261122-stop-hook-payload-lists-running-background-tasks). Anything malformed is simply not evidence."""
    try:
        tasks = payload.get("background_tasks")
        if not isinstance(tasks, list):
            return False
        for task in tasks:
            if not isinstance(task, dict) or task.get("status") != "running":
                continue
            if task.get("type") == "subagent":
                return True
            command = task.get("command")
            if task.get("type") == "shell" and isinstance(command, str) and _is_lane_command(command):
                return True
        return False
    except Exception:
        # Any raise here must fall back to blocking: `main()` turns an exception into an allow.
        return False


# Redirections shlex emits as one punctuation token that still contains `&`.
_REDIRECT_TOKENS = frozenset({">&", "<&", "&>", "&>>", ">>&"})


def _has_control_token(segment) -> bool:
    """Whether `segment` holds a token made only of shell punctuation that contains `&` or `|` -- a lone `&`, `|&`, `&;` -- other than a redirection."""
    return any(
        token not in _REDIRECT_TOKENS and set(token) <= set("();<>|&") and ("&" in token or "|" in token)
        for token in segment
    )


def _is_lane_command(command: str) -> bool:
    """Whether every segment of `command` is a `cd`, a `tee`, or an `ocs team`/`ocs ask` call (first token's basename `ocs`), with at least one such call. A lone `&` is allowed only as the last token of an `ocs` call, and any shell substitution fails the command. A segment emptied by its leading assignments (`FOO=1 && ocs team x`) is skipped."""
    if _looks_shell_substituted(command):
        return False
    found = False
    for segment in _chain_segments(command):
        if not segment:
            continue
        if segment[0] in ("cd", "tee"):
            if _has_control_token(segment):
                return False
            continue
        if len(segment) >= 2 and Path(segment[0]).name == "ocs" and segment[1] in ("team", "ask"):
            body = segment[:-1] if segment[-1] == "&" else segment
            if _has_control_token(body):
                return False
            found = True
            continue
        return False
    return found


def _stop_guard_allows(payload: Dict[str, Any], state_path: Path, reason: str) -> bool:
    """Whether the Stop guard lets this Stop through instead of blocking with `reason`, and, when it does not, records the block it is about to make.
    One record is kept per run, `{prompt_id, blocks, reason, state_sha256}` for the latest user turn: a Stop whose `prompt_id` differs starts that turn's count from zero. Within a turn it allows once `STOP_BLOCK_CEILING` blocks were made, and allows a repeat of the previous block's own reason while `state.json`'s bytes hash the same as at that block, since nothing the lead did moved the run, so a block repeated over an unchanged state could never be cleared. A state that changed since the previous block re-arms the guard.
    Every failure of this bookkeeping allows: a missing `prompt_id`, an unreadable or corrupt record (which is replaced by an empty one so the guard re-arms from the next Stop), any exception."""
    try:
        prompt_id = payload.get("prompt_id")
        if not isinstance(prompt_id, str) or not prompt_id:
            return True
        guard_path = state_path.parent / STOP_GUARD_FILE
        digest = hashlib.sha256(state_path.read_bytes()).hexdigest()
        record = None
        if guard_path.exists():
            try:
                loaded = json.loads(guard_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("blocks"), int) and not isinstance(loaded.get("blocks"), bool) and loaded["blocks"] >= 0 and isinstance(loaded.get("prompt_id"), str):
                    record = loaded
            except (OSError, UnicodeError, ValueError):
                pass
            if record is None:
                guard_path.write_text(json.dumps({"prompt_id": prompt_id, "blocks": 0, "reason": None, "state_sha256": digest}), encoding="utf-8")
                return True
        blocks = 0
        if record is not None and record["prompt_id"] == prompt_id:
            if record["blocks"] >= STOP_BLOCK_CEILING:
                return True
            if record.get("reason") == reason and record.get("state_sha256") == digest:
                return True
            blocks = record["blocks"]
        guard_path.write_text(json.dumps({"prompt_id": prompt_id, "blocks": blocks + 1, "reason": reason, "state_sha256": digest}), encoding="utf-8")
        return False
    except Exception:
        return True


def _block_stop_bounded(payload: Dict[str, Any], state_path: Path, reason: str) -> None:
    if _stop_guard_allows(payload, state_path, reason):
        _allow()
    _block_stop(reason)


def mode_stop(payload: Dict[str, Any]) -> None:
    # `stop_hook_active` is not read: it stays true for the rest of a turn once one Stop was blocked, so allowing on it made the guard fire once per turn. Every block below goes through `_block_stop_bounded`, which allows after `STOP_BLOCK_CEILING` blocks in a user turn and when the run has not moved since the previous block, so a block still cannot trap a session.
    resolved = _resolve(payload)
    if resolved is None:
        _allow()
    fsd_module, state_path, state = resolved
    gap_result = fsd_module.gap(state, state_path)
    action = _gap_action(fsd_module, state_path, gap_result)
    if action:
        _block_stop_bounded(payload, state_path, action)
    # No gap does not mean nothing is left to do: `gap()` only ever raises a row for a stage that has not started yet or has already finished, never for one that is genuinely still running, so a no-gap result over an `active` run can still be a turn ending mid-stage rather than a turn ending at a real stopping point. `interview` and a document stage whose entry says `interactive` are the exceptions: their job is to wait on the user, so a turn ending while one of them is the stage running is correct behaviour, and stays allowed. `running_stage` is also excluded when it is `None` -- ordinarily "nothing entered yet", already caught by the `gap: True` block above, but also, defensively, a hand-authored state no builder writes (every stage `skipped`, still `active`, no gap): `_active_no_gap_reason` reads `running_stage` by name throughout, and `None` there would print "None is the stage running" instead of naming anything real.
    running_stage = _running_stage(fsd_module, state)
    # A running subagent or `ocs team`/`ocs ask` lane means the lead is legitimately waiting, so this block lets the turn end (see `_lane_still_running`).
    if state.get("lifecycle") == "active" and running_stage not in (None, "interview") and not _is_interactive_document(fsd_module, state, running_stage) and not _lane_still_running(payload):
        _block_stop_bounded(payload, state_path, _active_no_gap_reason(state_path, running_stage))
    _allow()


def mode_pre_write(payload: Dict[str, Any]) -> None:
    if payload.get("tool_name") not in WRITE_TOOL_NAMES:
        _allow()
    resolved = _resolve(payload)
    if resolved is None:
        _allow()
    fsd_module, state_path, state = resolved
    gap_result = fsd_module.gap(state, state_path)
    action = _gap_action(fsd_module, state_path, gap_result)
    if action:
        # A row completed by a document stage lets that document's own file be written (its skill may still be finishing it) and says why every other write stops.
        document = _completed_document(fsd_module, state, gap_result)
        if document is not None:
            output, word = document
            if _is_same_file((payload.get("tool_input") or {}).get("file_path"), output, payload.get("cwd")):
                _allow()
            action = f"the document {shlex.quote(output)} is {word}, so writes stop until {gap_result['next']} is entered: {action}"
        _deny_pretool(action)
    _allow()


def mode_post_skill(payload: Dict[str, Any]) -> None:
    # Never blocks, so every branch below still falls through to `_allow()` at the end; the only question is whether `enter` gets a chance to run first. The off-switch check happens here too, ahead of every other read, so a marker present makes this mode a pure no-op -- no stage's status or association is touched -- rather than merely suppressing the (nonexistent) block.
    if _off_switch_present():
        _allow()
    skill_name = (payload.get("tool_input") or {}).get("skill")
    if isinstance(skill_name, str):
        stage = _STAGE_BY_SKILL_NAME.get(skill_name)
        try:
            fsd_module, execute_module = _load_fsd_and_execute()
            state_path = _find_active_state_path(fsd_module, execute_module, payload)
            if state_path is not None:
                if stage is None:
                    # A name outside the built-in dict is a document stage's skill, or nothing of this run's: only then is the state read.
                    stage = _document_stage_for_skill(fsd_module, fsd_module._load(state_path), skill_name)
                if stage is not None:
                    fsd_module.enter(state_path, stage)
        except Exception:
            # `enter`'s own refusal -- the stage is `skipped` for this run, among other reasons -- lands here too, and stays swallowed on purpose: the stage's own status is simply left exactly as it was, no different from `enter` never having been tried at all.
            pass
    _allow()


def mode_post_bash(payload: Dict[str, Any]) -> None:
    # Never blocks; every branch falls through to `_allow()`. The off-switch check happens ahead of every other read, so a marker present makes this mode a pure no-op.
    if _off_switch_present():
        _allow()
    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str):
        _allow()
    matches = _matched_segments(command)
    if not matches:
        _allow()
    try:
        fsd_module, execute_module = _load_fsd_and_execute()
        # Every matching segment is tried, in order, until one actually attaches -- not only the first match found -- since a command can genuinely carry more than one watched segment and the first is not guaranteed to be the one that belongs.
        for stage, ledger_token in matches:
            try:
                if _looks_shell_substituted(ledger_token):
                    continue
                candidate_path = _resolve_relative_argument(ledger_token, execute_module, payload)
                state_path = _find_active_state_path(fsd_module, execute_module, payload)
                if state_path is None:
                    continue
                state = fsd_module._load(state_path)
                # The strict belonging test runs here, before `attach` is ever called, so a ledger that does not belong -- one that is not active, or whose repository or output path is not this flow's -- is never attached; `attach` applies the identical test to a lead's own explicit call, with one narrower route of its own for a completed ledger.
                if candidate_path.is_file() and fsd_module._interview_candidate_belongs(state, candidate_path):
                    fsd_module.attach(state_path, stage, candidate_path)
                    break
            except Exception:
                # A refusal from `attach` (the stage is skipped, or the state is terminal) lands here too, and stays swallowed on purpose, the same as `post-skill`'s own `enter` refusal: this one segment's own candidate is simply left exactly as unassociated as if it had never matched, and the next matching segment, if any, still gets its own turn.
                continue
    except Exception:
        # A failure loading `fsd`'s own state machine at all -- nothing here to try any segment against.
        pass
    _allow()


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    payload = _read_stdin_payload()
    try:
        if payload is None:
            _allow()
        elif mode == "stop":
            mode_stop(payload)
        elif mode == "pre-write":
            mode_pre_write(payload)
        elif mode == "post-skill":
            mode_post_skill(payload)
        elif mode == "post-bash":
            mode_post_bash(payload)
        else:
            _allow()
    except SystemExit:
        raise
    except Exception:
        _allow()


if __name__ == "__main__":
    main()
