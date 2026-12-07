# `ocs state ralplan` prints what the lead acts on, once

Status: Draft — executable as written; the caller audit below found every reader, each kept line keeps its readers, and each changed line moves its pins in the same task. The share-or-copy question is decided in D5 (share through `plugin/libexec/lib/`). The Open Questions are non-blocking.

## Outcome

`plugin/skills/ralplan/scripts/state.py` is held to the standard `.agents/kein/plans/state-output-economy.md` set for `ocs state execute`:

- **Refusals.** A multi-message refusal names each distinct message once, on its own line, with ` (xN)` when it repeats, instead of `"; "`-joining them. A single message comes out byte for byte as today.
- **`validate-plan` and `reconcile`.** `validate-plan` prints each distinct error once, and `reconcile`'s `errors` holds the same collapsed strings.
- **`reconcile` JSON.** One line, same keys, `sort_keys` kept.
- **`--help`.** The top-level output is a short index with a row for every command, and `plugin/skills/ralplan/SKILL.md` stops injecting it at every load.

Every command refuses exactly what it refuses today, with the same exit status. Only the text changes.

Non-goals:

- fsd's state script (`plugin/skills/fsd/scripts/state.py`); its half of the open thread stays open.
- Any validation rule, any message's own wording, any exit status, or the state schema.
- New `next:` hints. execute's hints answer causes measured in its transcripts; no ralplan transcript was examined, and ralplan's recurring refusals already carry their route in the message (the plan-moved refusal of `file-report`, `approved`'s route clause). See Open Questions.
- Stderr notices: `start`'s `ocs: joined fsd run ...`, `approved`'s skip notice.
- Per-command `--help` usage lines and argument help strings.

## Evidence

All verified at `afe3451` (branch `dev`). Line numbers are approximate.

- **The thread and its reopen condition.** `.agents/docs/open-threads.md`, section "ralplan and fsd print what the lead already has, and nobody has audited their callers — raised 2026-12-05". Its reopen condition ("the next time either script's `main` is edited") is met by the `amend` work (`9c24fec`, `a7977a1`).
- **The thread's targets have moved.**
  - *Path echo.* The thread says ralplan echoes the path "after each command". Today only `start` prints it (`main`, around line 1890). `open`, `block`, `revised`, `approve`, `fix`, `reopen-lane`, `close`, `abort` and `checkpoint` print nothing on success. `file-report` prints its summary line and `amend` its diff path and counts, both new to the caller. So there is no success echo left to cut (D2).
  - *Joins.* The thread counts two `"; "` joins; there are six: `_commit_locked` (around 1013, 1020, 1025), `_file_report` (around 1216), and `amend` (around 1525, 1529). Every builder, `checkpoint` and `file-report` reaches one of them.
  - *Help.* The thread measured 1.1 KB. `COLUMNS=80 python3 plugin/skills/ralplan/scripts/state.py --help | wc -c` prints 1829 today, because `amend`, `approved` and `file-report` added long rows. `plugin/skills/ralplan/SKILL.md` line 25 injects it with `` !`ocs state ralplan --help 2>&1` ``. `validate-plan` and `reconcile` have no row.
- **The precedent.** `plugin/skills/execute/scripts/state.py` defines `_collapsed` and `_refusal_text` (around 1975-1990) and a `Refusal` class over them. `main` prints `_collapsed(errors)` for `validate` and `json.dumps(result, sort_keys=True)` for `reconcile` (around 3530-3540). Its top-level help is 1464 bytes at `COLUMNS=80`, held to at most 1500 by `check-execute-state` (around 5486-5489), and `plugin/skills/execute/SKILL.md` no longer injects it. execute's `start` still prints its path, minted or explicit (around 3616).
- **How the scripts import each other today.** Every edge is a by-path `importlib` load:
  - fsd loads execute's and ralplan's `state.py` (`plugin/skills/fsd/scripts/state.py` around 100-109).
  - paralplan loads ralplan's and execute's `state.py` (`plugin/skills/paralplan/scripts/state.py` around 63-76).
  - ralplan and execute each load `plugin/libexec/lib/flow.py` and `plugin/libexec/lib/lane_reports.py` (ralplan around 20-43, execute around 21-45). `lane_reports.py`'s docstring gives the reason: "the writers in the ralplan and execute state scripts and the lane guard hook take the directory name from here, so the hook and the writers cannot drift apart."
  - Nothing outside execute's own file names `_collapsed` or `_refusal_text` (`grep -rn '_collapsed\|_refusal_text' dev plugin` finds only execute's `state.py` and the section name `refusal-text` in `dev/libexec/check-execute-state`).
- **`check-ralplan-state` has no sections.** `dev/libexec/check-ralplan-state` is one `sh` script with no `--only`; a full run takes about 90 seconds. `check-paralplan-state` and the fsd checks are sectioned.

## Caller audit

Every line the ralplan state script prints, every reader found by repository search, and what this plan does with it.
The search covered `dev/libexec/check-*`, `plugin/skills/*/scripts/`, `plugin/skills/toss/scripts/toss.sh`, `plugin/hooks/`, `plugin/skills/**/*.md`, `docs/`, `README*.md` and `dev/eval/cases/`.
Commands used: `grep -rln "state ralplan\|ralplan/scripts/state.py\|_ralplan\." plugin dev`, then per file `grep -n` for `stdout`, `WORK/out`, `WORK/err`, `require_path`, `.stdout.strip()` and `json.load` at each ralplan call.

| # | Output | Readers | Class | This plan |
|---|---|---|---|---|
| O1 | `start` stdout: the state path, minted (`--run-root --slug`) or explicit | `dev/libexec/check-paralplan-state` `ralplan_run` (around 188-190, `Path(result.stdout.strip())`); `dev/libexec/check-fsd-state` around 4343 (`require_path`); `dev/libexec/check-fsd-hooks` around 1105, 1724, 1830, 1929, 2070, 2090 (`Path(..stdout.strip())`, and fed to post-bash as `tool_response.stdout`); `dev/libexec/check-ralplan-state` around 340 (explicit form: stdout equals the destination); `plugin/skills/ralplan/references/state-schema.md` line 70 ("prints that path"); the lead, which uses the minted form | acted-on | keep, unchanged (D2) |
| O2 | `start` stderr: `ocs: joined fsd run <id> as ralplan` | `check-ralplan-state` around 341 (exact), 401 and 422 (empty when no join) | acted-on | keep (non-goal) |
| O3 | `file-report` stdout: `<lane key> <VERDICT> findings=<n> blocking=<b>` | `check-ralplan-state` around 708, 788, 933 (exact); `plugin/skills/ralplan/SKILL.md` line 75 (the lane's final message); `plugin/skills/ralplan/references/review-contract.md` line 18; `state-schema.md` lines 54 and 76 | acted-on | keep |
| O4 | `amend` stdout: `<run dir>/amendments/<k>.diff +<a> -<r>` | `check-ralplan-state` around 1407, 1425 (exact); `state-schema.md` line 92; `SKILL.md` line 53 (the lead reads the diff) | acted-on: a path under the run directory the lead did not type, and counts it checks against the edit it meant | keep |
| O5 | builder, `checkpoint` and `file-report` refusals on stderr, exit 1, including the six `"; "` joins | `check-ralplan-state`, many `grep -qF` substring pins (e.g. around 697, 765, 777, 785, 791, 812, 827, 875); `check-fsd-state` around 985 and 1053 (`refuse(..., reason=...)`, substring); `SKILL.md` line 75 (a lane fixes a shape or coherence refusal and files again) | acted-on, but repeats and `"; "` are redundant | reshape (D1, T1) |
| O6 | `approved` stderr: the one refusal line, and skip notices | `plugin/skills/toss/scripts/toss.sh` line 70 (exit status; stderr passes through to the caller); `plugin/skills/paralplan/scripts/state.py` around 719 and 1070 (calls `approved()` in-process and uses its returned line); `check-ralplan-state` `ap_expect` (around 995-1010); `state-schema.md` lines 63 and 66; `plugin/skills/toss/SKILL.md` line 30 | acted-on | keep, unchanged |
| O7 | `validate-plan` stderr: one error per line | `check-ralplan-state` around 203 (no `legacy`); no other reader (fsd uses `validate_plan_text` in-process) | acted-on | collapse repeats (D1, T1) |
| O8 | `reconcile` stdout: JSON, `indent=2` | `check-ralplan-state` around 466 (`"plan_hash_matches": true`), 507 (an error substring), 623 (status), 1540 (`"valid": false` and a word); `SKILL.md` line 43 (`required_action`) | acted-on keys, redundant layout | one line, `errors` collapsed (D3, T1/T2) |
| O9 | top-level `--help` | `SKILL.md` line 25 (injection); `check-ralplan-state` around 207-245 (name lists, each row's text, nothing left over in the list); `docs/en/reference/cli.md` and `docs/ko/reference/cli.md` line 144 ("only the `ralplan` skill embeds that help") | redundant at load: `state-schema.md` "Driving the run" is the index the lead is told to read first | short index, injection removed (D4, T3) |
| O10 | per-command `--help`, and argparse errors (exit 2) | `check-ralplan-state` around 198, 226-227, 246-260, 431 | acted-on | keep, unchanged |
| O11 | `ralplan/SKILL.md` prose as a source | `dev/libexec/check-paralplan-state` section `skill-text` (around 1436-1486) requires paralplan's quoted override sentences to appear verbatim in ralplan's `SKILL.md` | — | T3 edits no quoted sentence; verified by `--only skill-text` |

Searched and found not to read ralplan output: `plugin/skills/fsd/scripts/hook.py` (post-bash matches command tokens; its `.stdout` reads are its own `git` calls), `plugin/hooks/lane-guard.py` and `plugin/hooks/spawn-guard.py` (command text), `dev/libexec/check-lane-guard` (command text), `dev/libexec/check-flow` (tests `flow.py` directly), `dev/libexec/check-stage-flags`, `dev/libexec/check-fsd-flow` (no ralplan stdout parsed), `plugin/skills/cancel/SKILL.md` line 52 (runs `abort`, reads no output), `plugin/skills/fsd/SKILL.md` line 67 and `references/decision-policy.md` (run commands, read no output), `plugin/skills/ralplan/references/lanes.md` lines 21 and 52 (they read `ocs team` and `ocs ask` output), `dev/eval/cases/` (no match). `.agents/docs/` mentions of `ocs state ralplan --help` are historical records, not readers.

Totals: 12 files hold a reader (`check-ralplan-state`, `check-paralplan-state`, `check-fsd-state`, `check-fsd-hooks`, `toss.sh`, `paralplan/scripts/state.py`, `ralplan/SKILL.md`, `review-contract.md`, `state-schema.md`, `toss/SKILL.md`, `docs/en/reference/cli.md`, `docs/ko/reference/cli.md`). Of the outputs, O1-O4, O6 and O10 are kept as they are; O5, O7, O8 and O9 change, and their pins move in T1, T2 and T3.

## Decisions

**D1 — Refusal shape.** Each of the six `"; ".join(...)` sites raises `ValueError(_refusal_text(messages))`, where `_refusal_text` is execute's formatter (D5):

- each distinct message once, in first-seen order, with ` (xN)` when it was seen N > 1 times;
- distinct messages on separate lines;
- a single message, unrepeated, is returned unchanged, so every single-message pin and every message that itself contains `; ` (the plan-moved refusal, `approved`'s skip notice) is byte-identical.

No `hints` and no `after` are passed. `validate-plan` prints `_collapsed(errors)`, one per line. `reconcile`'s invalid branch returns `"errors": _collapsed(errors)`. `amend`'s `({errors[0]})` refusal is left alone: it already names one message.

**D2 — Successes print what they print today.** The audit found no redundant success echo. `start` keeps printing its path in both forms, as execute's `start` does: the minted form is the only way the lead learns the path, and six check sites parse it. The explicit form's echo is pinned once (`check-ralplan-state` around 340) and costs one line per run, which is not worth a split rule between the two forms. `file-report` and `amend` print new information (O3, O4).

**D3 — `reconcile` JSON.** `print(json.dumps(result, sort_keys=True))`: one line, the same five keys (`valid`, `errors`, `plan_hash_matches`, `input_hash_matches`, `required_action`). Default separators keep `"key": value`, which the `grep` pins at O8 match.

**D4 — Help.**

- Every one of the 15 commands has a top-level row, including `validate-plan` and `reconcile`, and each row is at most 56 characters, so it sits on one line at `COLUMNS=80` (argparse's help column starts at 24).
- The whole top-level help at `COLUMNS=80` is at most 1500 bytes, execute's bound, under the default `python3` and under `/usr/bin/python3` (3.9).
- A row names the transition only. Each clause a row drops must already be stated in `state-schema.md` or `SKILL.md`; the implementer checks this clause by clause and adds a missing one to `state-schema.md`.
- `state-schema.md`'s "Driving the run" block gains the three commands it lacks (`validate-plan`, `reconcile`, `checkpoint`), so it is the complete index with operands.
- `SKILL.md` drops line 25. Its Required Files line for `state-schema.md` also says that the command index is that file's "Driving the run" block and that `ocs state ralplan <command> --help` gives one command's flags.
- Rejected: keep injecting the shortened help. It would still cost about 1.4 KB per load and show no operands, a worse copy of the index the lead reads before creating or resuming a run.

**D5 — Share execute's formatter through `plugin/libexec/lib/`, not copy it.**

- **Decision.** Move `_collapsed` and `_refusal_text` out of `plugin/skills/execute/scripts/state.py` into a new `plugin/libexec/lib/refusal.py`, unchanged in behaviour. execute and ralplan each load it by path the way they already load `flow.py` and `lane_reports.py`, and bind it to the names they use:

  ```python
  # plugin/libexec/lib/refusal.py
  def collapsed(messages: List[str]) -> List[str]: ...
  def refusal_text(messages: List[str], hints: Sequence[str] = (), after: str = "") -> str: ...
  ```

  In each state script, `_collapsed = _refusal.collapsed` and `_refusal_text = _refusal.refusal_text`, so execute's `Refusal`, `close`, `validate` and `reconcile` call sites do not change.
- **Why.** The thread framed sharing as "a fourth import edge between the state scripts". The audit shows the cheaper shape: both scripts already depend on `plugin/libexec/lib/`, and that directory exists for exactly this reason (`lane_reports.py`: "so the hook and the writers cannot drift apart"). A lib module adds no state-to-state edge, and fsd can load the same module when its half of the thread is taken up.
- **Alternatives.**
  - *ralplan loads execute's `state.py`.* Rejected: a new state-to-state edge, and every ralplan call would execute a 281 KB module (and its own `flow.py`/`lane_reports.py` loads) for ten lines.
  - *Copy the two functions into ralplan.* Rejected: the functions are small, but the contract they carry (single message unchanged, `(xN)` marker, line separator) is what pins in two checks rely on, and a copy lets the three state scripts drift exactly where the thread worried.
- **Consequences.** execute's `state.py` changes, but only by the extraction; T1 proves it behaviour-preserving with `check-execute-state`'s `refusal-text`, `close-refusal-cause` and `close` sections and the full fsd checks (fsd and paralplan load execute's module). The lib file must stay Python 3.9-compatible, as the scripts are.

## Tasks

T1, T2 and T3 all edit `plugin/skills/ralplan/scripts/state.py` and `dev/libexec/check-ralplan-state`, so they run in order.

### T1 — ralplan refusals name each message once, through the shared formatter

- **id:** `T1`
- **scope:** `plugin/libexec/lib/refusal.py` (new), `plugin/skills/execute/scripts/state.py`, `plugin/skills/ralplan/scripts/state.py`, `dev/libexec/check-ralplan-state`
- **depends on:** nothing.

**completion_condition:**

- D5 holds: `refusal.py` holds `collapsed` and `refusal_text` with the signatures above and execute's docstrings (generalised to name both callers); execute's `state.py` no longer defines either function and binds both names from the lib; ralplan binds both names the same way.
- D1 holds: `grep -n '"; ".join' plugin/skills/ralplan/scripts/state.py` prints nothing; `validate-plan` prints `_collapsed(errors)`; `reconcile`'s invalid branch returns collapsed `errors`.
- No message wording moved: `git diff -U0 HEAD -- plugin/skills/ralplan/scripts/state.py | grep -E '^[-+].*errors\.(append|extend)\('` prints nothing.

New assertions in `check-ralplan-state`, in a block headed `# refusal text` placed after the `filed reports` cases (it needs a reviewing run):

1. **Distinct messages, one per line.** `file-report` with a report holding two malformed findings exits 1, leaves the round directory and `state.json` unchanged, and its stderr lines are exactly the list that `_collapsed(_validate_findings(findings))` returns for the same findings, computed in-process (`python3 -c` loading `$KEIN_ROOT/skills/ralplan/scripts/state.py`), in order, one per line. The same holds for `checkpoint` over a candidate whose `findings` carry two malformed entries (the `_commit_locked` join), against `_collapsed(validate_transition(previous, candidate))`.
2. **Single message unchanged.** A refusal of one message (e.g. a blank `--reason` to `amend`, or the plan-moved `file-report`) prints exactly that message and one newline, compared with `cmp`.
3. **Shared, not copied.** In-process, `state._refusal_text is refusal.refusal_text` and `state._collapsed is refusal.collapsed` for ralplan's module, where `refusal` is `$KEIN_ROOT/libexec/lib/refusal.py` loaded by path. The `(xN)` behaviour itself is proven once, by `check-execute-state --only refusal-text`, on the same function.
4. **`reconcile` errors.** Over a state with two distinct validation errors, `reconcile`'s `errors` equals `_collapsed(validate_state(state))`.

**verification_path:**

- `dev/kein-dev check-ralplan-state` exits 0 (no sections; one full run, about 90 s).
- `dev/kein-dev check-execute-state --only refusal-text,close-refusal-cause,close` exits 0 while iterating.
- At the end of T1, once: `dev/kein-dev check-execute-state`, `dev/kein-dev check-paralplan-state`, `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-hooks`, `dev/kein-dev check-fsd-flow` exit 0. fsd and paralplan load both state scripts, so these prove the extraction loads under every importer.
- `KEIN_ROOT=$PWD/plugin /usr/bin/python3 plugin/skills/ralplan/scripts/state.py validate-plan .agents/kein/plans/ralplan-output-economy.md` runs without an import or syntax error under 3.9.
- If an existing pin fails, report it with what it pinned. Change it only if it pinned the `"; "` separator itself, and the replacement must still fail when the message it names is missing. The audit found none expected: every O5 pin is a line-wise `grep -qF` of one message.
- RED by mutation only for a case a review marks BLOCK, run as `KEIN_ROOT=<scratch copy>/plugin sh dev/libexec/check-ralplan-state` (never through `dev/kein-dev`, which overwrites `KEIN_ROOT`). Suggested mutations if asked: restore one `"; ".join` (must fail case 1); define a local copy of `_refusal_text` in ralplan (must fail case 3).

**rationale:** This is the refusal half of the thread and the D5 decision; a reviewer can accept it without accepting the JSON or help changes.

### T2 — `reconcile` prints its JSON on one line

- **id:** `T2`
- **scope:** `plugin/skills/ralplan/scripts/state.py`, `dev/libexec/check-ralplan-state`
- **depends on:** T1.

**completion_condition:** D3 holds. `check-ralplan-state` asserts that `reconcile` on a live state and on a terminal receipt each prints exactly one line, which `json.loads` parses to exactly the keys `errors`, `input_hash_matches`, `plan_hash_matches`, `required_action`, `valid`. The pins at O8 (around 466, 507, 623, 1540) hold unchanged.

**verification_path:**

- `dev/kein-dev check-ralplan-state` exits 0.
- `python3 plugin/skills/ralplan/scripts/state.py reconcile <a scratch state> | wc -l` prints 1.
- RED only on a BLOCK, as in T1; suggested mutation: restore `indent=2` (must fail the one-line assertion).

**rationale:** Separate from T1 because a reviewer could accept the refusal format and reject the layout change, or the reverse.

### T3 — `--help` is a short index, and `SKILL.md` stops injecting it

- **id:** `T3`
- **scope:** `plugin/skills/ralplan/scripts/state.py`, `dev/libexec/check-ralplan-state`, `plugin/skills/ralplan/SKILL.md`, `plugin/skills/ralplan/references/state-schema.md`, `docs/en/reference/cli.md`, `docs/ko/reference/cli.md`, `.agents/docs/open-threads.md`, `.agents/docs/closed-threads.md`
- **depends on:** T2.

**completion_condition:**

- D4 holds.
- `check-ralplan-state`'s help table (around 228-243) holds the new row for all 15 commands, `validate-plan` and `reconcile` included, and still requires the list to hold nothing else and every usage tail and argument help string to be unchanged.
- A new assertion in the same block bounds the top-level help: under `COLUMNS=80`, `wc -c` of `--help` is at most 1500, and no row is longer than 56 characters.
- `SKILL.md` has no `--help` injection, and its `state-schema.md` line points to the "Driving the run" index and to per-command `--help`. No sentence that `check-paralplan-state`'s `skill-text` section quotes is touched.
- `state-schema.md`'s index lists `validate-plan`, `reconcile` and `checkpoint` with their operands.
- `docs/en/reference/cli.md` and `docs/ko/reference/cli.md` line 144 no longer say that the `ralplan` skill embeds the help: no skill does now. Both change in the same commit (AGENTS.md).
- `.agents/docs/open-threads.md`'s entry is rewritten to fsd only. It keeps the reopen condition, and it records that the formatter question is settled: fsd loads `plugin/libexec/lib/refusal.py`. The ralplan half moves to `.agents/docs/closed-threads.md` as a closed entry naming this plan.

**verification_path:**

- `dev/kein-dev check-ralplan-state` exits 0.
- `COLUMNS=80 python3 plugin/skills/ralplan/scripts/state.py --help | wc -c` and `COLUMNS=80 /usr/bin/python3 plugin/skills/ralplan/scripts/state.py --help | wc -c` each print at most 1500.
- `grep -n 'ralplan --help 2>&1' plugin/skills/ralplan/SKILL.md` prints nothing.
- `dev/kein-dev check-paralplan-state --only skill-text,skill-lines` exits 0.
- `claude plugin validate plugin` exits 0 (no `--strict`, per AGENTS.md).
- A reviewer reads every dropped row clause against `state-schema.md` and `SKILL.md` and names any rule now stated in neither; each is added to `state-schema.md` in this task.
- Final full run, once: `dev/kein-dev check-ralplan-state`, `dev/kein-dev check-paralplan-state`, `dev/kein-dev check-execute-state`, `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-hooks`, `dev/kein-dev check-fsd-flow` exit 0.
- RED only on a BLOCK, as in T1; suggested mutation: restore today's `amend` row (must fail on both the row text and the 56-character bound).

**rationale:** The injection is the largest cost: about 1.8 KB at every load of the skill, a copy of the index the lead is told to read anyway. It changes no behaviour, so it lands last.

## Risks

- **The extraction changes execute's behaviour by accident** (a docstring-only edit that alters a default, or a load-order mistake). Mitigation: the functions move verbatim; T1 runs `check-execute-state`'s refusal sections while iterating and the full execute, paralplan and fsd checks at its end. Stop rule: any failure there stops T1 before ralplan is touched further.
- **An importer loads execute's or ralplan's `state.py` from a location where `parents[3] / "libexec" / "lib"` does not resolve.** Every current importer (fsd, paralplan, the checks) loads them inside the plugin tree, where `flow.py` already resolves the same way, so a new failure would mean `flow.py` fails too. Mitigation: T1's full fsd and paralplan runs.
- **A pin matched across a `"; "` join.** A `grep -qF` of text spanning two joined messages would stop matching once they sit on separate lines. The audit read every O5 pin as one message; the full `check-ralplan-state` run in T1 is what proves it, under T1's rule for moving a pin.
- **argparse layout differs by Python version** and breaks the 1500-byte or 56-character bound. Mitigation: T3 measures under both interpreters; if they disagree, shorten the rows, and do not loosen the bound.
- **A lane or lead captured a multi-message refusal as one line.** Nothing in the repository does; `SKILL.md` line 75 tells the lane to read and fix the refusal, which a line per message makes easier. Accepted residual: an outside script splitting on `"; "` would see one message per line instead.

## Open Questions

- Should any ralplan refusal carry a `next:` hint the way execute's three do? No ralplan transcript was examined. The formatter takes `hints` already, so adding one later is a local change; its answer decides whether a follow-up needs a transcript measurement first.
- Should `start` stop echoing an explicit destination, as execute's per-run commands do? D2 keeps it for symmetry with execute's `start` and because one pin and the minted form share the code path; the saving is one line per run.
