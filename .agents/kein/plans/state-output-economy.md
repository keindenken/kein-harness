# `ocs state execute` prints what the lead acts on, once

Status: Draft — executable as written once `.agents/kein/plans/execute-default-run-path.md` has landed. T1 opens with a gate that stops the run if it has not. The owner set the direction: carry what the reader acts on and nothing it already has, execute first, and leave every rule as it is. The plan settles the shape of each output, and the Open Questions are non-blocking.

## Outcome

Everything `plugin/skills/execute/scripts/state.py` prints is cut down to what the lead acts on:

- **Refusals.** A refusal names each distinct message once, with a count when it repeats. When the cause is one the code can recognise, the refusal also names the cause and the next step.
- **Successful per-run commands.** They no longer echo the state path the caller already has.
- **`reconcile` and `check-worktree`.** Each prints its JSON on one line, with the same keys as today.
- **Default `next_action` text.** No 64-hex fingerprint and no repeated rule prose.
- **`--help`.** The top-level output is a short index, and `SKILL.md` stops injecting it.

Every command refuses exactly what it refuses today, with the same exit status. Only the text changes.

Non-goals:

- Changing any validation rule, any message's own wording, any exit status, or the state schema.
- The default run path, which belongs to `execute-default-run-path.md`.
- The ralplan and fsd state scripts (see Decision D7).
- Per-argument help strings.
- Stderr warning lines (`dispatch`'s scope warning, `review`'s carried/dropped lines).
- `close`'s summary line.

## Evidence

All verified at `b00fd78` (branch `dev`). Line numbers are approximate and will move when the sibling plan lands.

- **How refusals are joined.** `validate_state` and `validate_transition` return `List[str]`, one message per failing entry. For example, `_validate_verification` appends "Verification does not match the current worktree fingerprint" once per verification entry, and `_validate_verdict` appends "Review verdict fingerprint does not match" once per verdict (around lines 474-520). `_promote` raises `"; ".join(...)` in three places: the candidate's `validate_state` errors (around 2024), `_new_instruction_citation_errors` (around 2051), and `validate_current_transition` (around 2144). `close` raises `". ".join(["; ".join(transition_errors) or FINGERPRINT_MISMATCH, *sentences]) + "."` and `"; ".join(transition_errors)` (around 2912-2914). It also compares `str(error) == FINGERPRINT_MISMATCH` on what `_promote` raises before it appends its own hint. `main` prints `str(error)` to stderr and returns 1 (around 3104). `validate` prints each error on its own line, without deduplication.
- **Why one stale field produced ten messages.** `_autofill` replaces `"auto"` in every `worktree_fingerprint` with the live tree's fingerprint. It fills `worktree.observed` only when that field is `"auto"` itself. `validate_state` holds every run-level verification and final-audit verdict to `worktree.observed.fingerprint` (around 1236-1283). So a candidate that copied the saved `observed` gets one mismatch per entry. `validate_external_state` would then refuse it anyway with "Candidate observed fingerprint does not match the worktree", because a literal `observed` that differs from the tree can never pass.
- **The input hash refusal.** `validate_external_state` raises the bare "Candidate input hash does not match" when the reference file's hash differs from the candidate's `input.sha256`. `reconcile` already words the same condition as "`amend --reason` it if the change was authorized". After `amend`, a candidate copied before it carries the old `input` and `revision`. `validate_transition` refuses it with "Transition cannot change input" and "Candidate revision does not match the current predecessor" (around 1495-1498).
- **What success prints.** `main` prints `args.destination` on stdout after `amend`, `dispatch`, `park`, `unpark`, `withdraw`, `submit`, `review`, `reconfirm`, `abort`, `close` and `checkpoint`, and `start` prints the minted path. The scratch run (`/private/tmp/claude-501/s/263686824049/scratchpad/exec-demo/log.md`) shows every success echoing the path the caller passed.
- **Who parses that stdout.** The repository was searched for every consumer:
  - `start`'s path is parsed by `dev/libexec/check-fsd-hooks` (`Path(result.stdout.strip())` in its execute-start helper and cases, around lines 202, 1135, 1743), by `dev/libexec/check-fsd-flow` and `dev/libexec/check-fsd-hooks` (`ran.stdout.strip().splitlines()[-1]` after a printed `abort ... && start ...` recovery), and by `dev/libexec/check-fsd-state` (around 4150). The lead also needs it: it names the run it just minted.
  - No script parses a per-run command's stdout. `plugin/skills/fsd/scripts/state.py` and `plugin/skills/fsd/scripts/hook.py` import execute's helpers (`canonical_worktree`, `find_occupying_run`, `mint_run_dir`, `_scope_parts`, `_scopes_collide`, lifecycle constants) and never run its `main` or read its messages. `plugin/hooks/waiver-lock.py` matches command text only.
  - `plugin/skills/cancel/SKILL.md` already holds `<state>` when it runs `close <state>` (line 76, "report the receipt path"), so it reads no stdout.
  - `plugin/skills/toss/SKILL.md` runs no state command.
  - Inside `dev/libexec/check-execute-state`, the pins on stdout are: `close` stdout equals the path (around 2727, 3297, 3631), `submit` prints the path (around 3761), `review` prints the path (around 5603, 5632), and `start` in `flow-pointer` (around 5038).
- **Who parses the JSON.** `reconcile` is parsed with `json.loads` by `check-execute-state` (around 299, 308, 3802, 5315, 5636) and `check-fsd-state` (around 690, 717), which read `valid`, `worktree_matches` and `required_action`. `check-worktree` is parsed with `json.loads` (around 2698, 3655). `plugin/skills/cancel/SKILL.md` lines 61 and 75 quote the literal text `"occupying_state": null`, which `json.dumps` without `indent` still produces.
- **`next_action` defaults.**
  - `submit` writes `await independent review of <task> round <r> at <64-hex>` (around 2549). `check-execute-state` pins it (around 3797) and checks that `reconcile` hands it back word for word (around 3803).
  - `review` fills each verdict's fingerprint from the one `submit` recorded, and refuses a moved tree itself. So nothing a lead does reads that hex.
  - `amend` writes `dispatch one fresh independent re-confirmation lane against the amended plan for: <ids>; a task it judges no longer satisfying its completion condition returns to correcting` (around 2320). No check pins it, and `SKILL.md`'s Amendment section already states the second clause.
- **Help.** `python3 plugin/skills/execute/scripts/state.py --help` prints 2,707 bytes, almost all of it the transition prose of eleven subcommand `help=` rows. `validate`, `reconcile`, `check-worktree` and `checkpoint` have no row. The top-level help shows no per-command usage. `plugin/skills/execute/SKILL.md` line 22 injects it with `` !`ocs state execute --help 2>&1` `` at every load. Its References tell the lead to read `references/state-schema.md` "before creating or resuming state", and that file holds the full command index with operands (lines 14-28). `EXECUTE_HELP` in `check-execute-state` (around 5327) pins each row's text, each usage tail and the argument help strings. Section `legacy-commands` also requires the list to hold nothing beyond those rows. No check or eval reads `SKILL.md`'s injection. `plugin/skills/ralplan/SKILL.md` line 25 injects ralplan's help (1,116 bytes), and fsd's help is 2,550 bytes.
- **The ralplan and fsd code paths.** `plugin/skills/ralplan/scripts/state.py` has its own `main`, prints `destination` (around 1250), and joins with `"; "` (around 845 and 850). `plugin/skills/fsd/scripts/state.py` has its own `main`, prints `args.state` or `destination` at about ten sites (3107-3179), and joins with `"; "` at five sites. fsd's `continue` and `start` stdout is parsed by `check-fsd-state` and `check-fsd-hooks`. None of them calls execute's `main`, `_promote` or its validators.
- **The sibling plan.** `.agents/kein/plans/execute-default-run-path.md` is not landed at `b00fd78`: `grep -n default-run-path dev/libexec/check-execute-state` prints nothing. Its T1 rewrites `main()`'s argparse block, adds section `default-run-path` and updates `EXECUTE_HELP`'s usage tails. Its D4 says a pathless success "prints that path as today", and its case 3 asserts that stdout prints the resolved path "where the explicit form prints it". Its D4 also says a failure after default resolution "starts with the resolved path". Its T3 rewrites `state-schema.md` line 31 ("prints the state path, which every later per-run command takes") and the command index. It also changes `SKILL.md`'s `reconfirm`/`review` lines, `lanes.md`, and `cancel/SKILL.md`'s `check-worktree` lines.

## Decisions

**D1 — Refusal shape.** One helper in `state.py` formats every multi-message refusal: `_promote`'s three joins, `close`'s two, and the `errors` list that `validate` prints and `reconcile` returns. It works like this:

- It keeps each distinct message once, in first-seen order. A message seen n > 1 times gets the suffix ` (xN)`, for example `Verification does not match the current worktree fingerprint (x7)`.
- Distinct messages are separated by newlines, not `"; "`. The lead needed `tr ';' '\n'` to read the refusal, and `validate` already prints one message per line.
- Hint lines follow the messages. Each starts with `next: `.
- A single message with no hint comes out byte for byte as today. That keeps `close`'s `str(error) == FINGERPRINT_MISMATCH` comparison, and every single-message pin, intact.
- `close`'s cause sentences stay after the messages, in today's order, joined as today.
- `reconcile`'s `errors` list holds the collapsed strings (with `(xN)`) and never holds a hint.

Alternatives:

- (a) Keep `"; "` and only collapse duplicates. Rejected: the shape the lead had to repair was the separator as much as the repetition.
- (b) Structured JSON refusals on stderr. Rejected: it adds keys the lead must read past, and `main`'s contract (one human message, exit 1) is what every pin and doc assumes.

**D2 — Which causes get a hint, and when.** A hint is computed only after a refusal has been decided. It is read-only, never changes the candidate or which messages are raised, and a failure while computing it drops the hint rather than raising. Each hint fires on a condition of the inputs, not on matching message text, so it cannot name a cause that is not present:

- **H1, stale observed.** Condition: the candidate's `worktree.observed`, as written before `_autofill`, is a fingerprint object, and its `fingerprint` differs from the live tree's. The hint says that `worktree.observed` is the saved state's rather than the tree's, and to write `"observed": "auto"` and checkpoint again. This condition always refuses (see Evidence), so the hint is never wrong when it fires.
- **H2, input changed.** Condition: the input reference exists, and its hash differs from the candidate's `input.sha256`. The hint says the input file changed since the run hashed it: run `amend --reason <why>` if the change was authorized, otherwise block. After that, rebuild the candidate from the amended state. This is `reconcile`'s wording, so the two commands agree.
- **H3, stale candidate.** Condition: the candidate's `revision`, as written before `_autofill`, was a literal number, and `validate_transition` reported "Candidate revision does not match the current predecessor". Or: the candidate's `input` differs from the saved state's input. The hint says the candidate was built from an older state: rebuild it from the current state with `"revision": "auto"`. This is the refusal a lead meets right after following H2, so the chain of hints does not stop one step short.

The owner's brief asked for "anything else the tests show recurs". T1 asks the implementer to read every refusal pinned in `check-execute-state` that a hand-written `checkpoint` candidate can hit. A further hint is added only when it meets the same rule: a condition on the inputs that always refuses. It goes in T1's report, not invented.

**D3 — What a successful command prints.**

- `start` keeps printing the minted state path on stdout. The lead does not have that path yet, and three checks parse it.
- Every other per-run command (`amend`, `dispatch`, `park`, `unpark`, `withdraw`, `submit`, `review`, `reconfirm`, `abort`, `close`, `checkpoint`) prints nothing on stdout when it succeeds.
- Stderr lines stay as they are: `review`'s outcome line, `submit`'s red line, warnings, `close`'s summary.
- Exit status is unchanged and remains the success signal.

A pathless invocation under the sibling plan is the one exception: on success it prints the resolved state path, one line and nothing else, because the lead did not type that path and the line shows which run was touched (owner's ruling, 2026-12-04: one short line is fine). An explicit path is never echoed.

Alternatives:

- (a) Print `next_action` instead of the path. Rejected: for `dispatch` that would be `await verification for <id>`, which the lead already knows, and for `review` it repeats the stderr line.
- (b) Print nothing for a pathless call too. Rejected by the owner: the lead would not see which run the resolver chose.

**D4 — `reconcile` and `check-worktree` JSON.** Both print `json.dumps(...)` with no `indent`, on one line, with the same keys and values. `reconcile` keeps `sort_keys=True`. Default separators keep the text `"occupying_state": null` that `cancel/SKILL.md` quotes. Every parser uses `json.loads`, which is indifferent to layout. Keys are not dropped, because `check-fsd-state` and `check-execute-state` read `valid`, `worktree_matches` and `required_action`. Whether a key could go is not worth a caller audit for about 40 bytes.

**D5 — `next_action` defaults.**

- `submit`'s default becomes `await independent review of <task> round <r>`, without the fingerprint. Rejected alternative: a 12-hex prefix, as `close` uses for HEAD. Nothing acts on the value: `review` binds the verdict itself and refuses a moved tree.
- `amend`'s default becomes `re-confirm <ids> against the amended plan: one fresh independent lane, recorded with reconfirm`. It still names the lane and the ids, as `SKILL.md` promises. The no-accepted-task default is unchanged.
- Other defaults are left alone: they are short and pinned by fsd checks (`blocked on ...`).
- Saved states keep whatever `next_action` they already hold.

**D6 — Help.**

- Every subcommand gets a top-level row of at most 72 characters, including the four that have none today. That makes `--help` a complete index, with the names and the transition only. The transition prose moves nowhere new: `state-schema.md` and `SKILL.md` already state each rule the rows drop. T3 checks this line by line.
- Per-command usage and argument help are unchanged, apart from what the sibling plan changes.
- `SKILL.md` drops the `` !`ocs state execute --help 2>&1` `` injection. Its References line "Run `ocs state execute --help` for checkpoint and reconciliation commands" becomes a pointer: the command index is in `state-schema.md`, and `ocs state execute <command> --help` gives one command's flags.
- Rejected alternative: keep injecting the now-short help (about 1.3 KB per load). The injected top-level help shows no operands, so it is a worse copy of the index the lead reads before it creates or resumes any state.

**D7 — ralplan and fsd.** Neither is planned here. They do not share the code path: each has its own `main`, its own `"; "` joins and its own path prints, and fsd imports none of execute's messages or its `main`. The same treatment would help them:

- ralplan: a 1.1 KB help injection in `SKILL.md`, a path echo, and two joins.
- fsd: about ten path echoes and five joins.

But fsd's stdout is parsed far more widely: `continue` prints the successor's path, which `check-fsd-state` and `check-fsd-hooks` read. That needs its own audit of callers. T3 records the follow-up in `.agents/docs/open-threads.md`.

## Relation to `execute-default-run-path.md`

- **Relies on:** its T1's argparse grammar and resolver, and its rule that a failure after default resolution starts with the resolved path. D1's formatter produces the text that comes after that prefix and never strips it. Its `EXECUTE_HELP` usage tails stay as it leaves them, and T3 changes only the rows.
- **Changes:**
  - Its D4/case-3 pin: a pathless success still prints the resolved path, as one line, while the explicit form now prints nothing. T2 moves that pin in section `default-run-path`.
  - Its T3 wording in `state-schema.md` line 31 ("prints the state path, which every later per-run command takes"). T2 rewrites the sentence over whatever the sibling left.
- **Does not touch:** the resolver, the grammar, the D3 operand rule, `check-worktree`'s operands, `cancel/SKILL.md`'s `check-worktree` lines, `lanes.md`, or `check-waiver-lock`.

## Tasks

T1, T2 and T3 all edit `state.py` and `check-execute-state`, so they run in order: T1, then T2, then T3.

### T1 — Refusals name each message once and say the next step for known causes

- **id:** `T1`
- **title:** refusals name each message once and say the next step for known causes
- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`, `plugin/skills/execute/references/state-schema.md`

**Gate — the sibling plan has landed.**

- Claim: `execute-default-run-path.md`'s T1 is on `dev`.
- Evidence method: `grep -n '"default-run-path"' dev/libexec/check-execute-state` prints the `SECTIONS` row, and `dev/kein-dev check-execute-state --only default-run-path` exits 0.
- Alternate path: none planned. This plan's line numbers, pins and D3 depend on it.
- Unexpected result: if either check fails, stop the run and report it. Do not start T1.

**completion_condition:** D1 and D2 hold for every refusal that `checkpoint`, the commands built on `_promote`, `close` and `validate` produce, and for `reconcile`'s `errors`. No validation condition, message wording or exit status has changed. `state-schema.md` says, in one sentence, how a refusal reads. Its `"auto"` paragraph also says that a candidate copied from the saved state carries the old `worktree.observed` and must write `"auto"` there.

T1 adds a standalone section `refusal-text` to `check-execute-state` (in `SECTIONS` and in the header comment's list of standalone sections). It builds its own repository and asserts the following:

1. **Stale observed.** A candidate copied from the saved state has its literal `observed`, at least three run-level verification entries and two final-audit verdicts written as `"auto"`, and the tree has moved. The refusal exits 1, the state's bytes are unchanged, and stderr:
   - holds `Verification does not match the current worktree fingerprint (x3)` and `Review verdict fingerprint does not match (x2)`;
   - has no line that appears twice;
   - has a `next:` line naming `worktree.observed` and `"auto"`.

   The same candidate with `"observed": "auto"` then checkpoints with exit 0.
2. **Same rules.** For the case 1 candidate, the distinct messages on stderr, with `(xN)` removed, are exactly the set that the module's own `validate_state` returns for the autofilled candidate, called in-process through `state_module()`. Not a subset, and not with an extra.
3. **Input changed.** After the plan file is edited, a copied candidate is refused with `Candidate input hash does not match` and a `next:` line naming `amend --reason`. After `amend`, the same old candidate is refused with a `next:` line that says to rebuild from the current state with `"revision": "auto"`. A candidate rebuilt from the amended state checkpoints with exit 0.
4. **No hint without its cause.** A candidate refused for an unrelated reason (an unknown task status) has no `next:` line. A run of a single message without a hint prints exactly that message and a newline, as today.
5. **`validate` and `reconcile`.** `validate` over a state with repeated entry errors prints each distinct message once, with `(xN)`. `reconcile`'s `errors` holds the same collapsed strings and no `next:` text.
6. **`close`.** Every existing `close-refusal-cause` and `close` assertion holds unchanged, including the ordering pin (the moved-tree sentence before the not-checkpointed one) and the pin that a gone-root refusal ends with the validator's messages.

**verification_path:**

- `dev/kein-dev check-execute-state --only refusal-text` exits 0.
- `dev/kein-dev check-execute-state --only close-refusal-cause,close,review-routes` exits 0.
- `git diff -U0 HEAD -- plugin/skills/execute/scripts/state.py | grep -E '^[-+].*errors\.(append|extend)\('` prints nothing. This proves no rule or message wording moved.
- `dev/kein-dev check-execute-state` exits 0. Then `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-flow` and `dev/kein-dev check-fsd-hooks` exit 0.
- **RED proof**, each run with `KEIN_ROOT=<scratch copy>/plugin python3 dev/libexec/check-execute-state --only refusal-text` and never through `dev/kein-dev`, which overwrites `KEIN_ROOT`:
  - (i) a formatter that drops repeats without a count must fail case 1;
  - (ii) a formatter that also drops one distinct message must fail case 2;
  - (iii) H1 emitted without its condition must fail case 4.

**Pins that move:** none are expected. Every existing message pin is a substring of one message (for example `review-routes` around 5895) and survives the new separator. If the full check fails in any existing section, the failing pin is reported with what it pinned. It is changed only when it pinned the `"; "` separator itself, and the replacement must still fail when the message it names is missing.

**rationale:** This is the cost the owner saw: ten lines for one cause, and two refusals that hid their fix. It is a reviewable unit on its own, because hints and collapse share one helper.

### T2 — Successes stop echoing the path, and machine output loses what nothing reads

- **id:** `T2`
- **title:** successes stop echoing the path, and machine output loses what nothing reads
- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`, `plugin/skills/execute/references/state-schema.md`

**completion_condition:**

- D3, D4 and D5 hold.
- `state-schema.md` line 31 says that `start` prints the state path and that the other per-run commands print nothing on stdout on success.
- Lines 43 and 51 still describe the JSON correctly.
- No other repository file quotes the changed text. `docs/en` and `docs/ko` are left untouched by this task, because neither quotes these outputs (`grep -rn 'occupying_state\|required_action\|state path' docs README.md README.ko.md` prints nothing today). T3's removal of the injection is what makes `docs/en/reference/cli.md:144` and `docs/ko/reference/cli.md:144` false, and those two lines are corrected in the same change (see T3).

**Pins that move in `check-execute-state`.** Each still fails when the behaviour it pins breaks:

- **`close` stdout** (around 2727, 3297, 3631). It was "exactly the path and a newline" and becomes `stdout == ""`. The same assertion keeps exit 0 and the receipt's `lifecycle` `completed`, so a close that silently did nothing still fails. A path printed again also fails.
- **`submit` and `review` stdout** (around 3761, 5603, 5632). They become `stdout == ""`, and their existing exit-status and state assertions stay.
- **`submit`'s expected `next_action`** (around 3797). It becomes `await independent review of {task_id} round {round_number}`. The `reconcile` hand-back check (around 3803) stays as it is, so a default that drifts from what `reconcile` returns still fails. Add one assertion that the `next_action` contains no 64-hex run.
- **`default-run-path` case 3** (the sibling's). The explicit form's stdout is empty; the pathless form's stdout is exactly the resolved state path and a newline, and that path is the one the explicit form was given. The pin fails if either form echoes something else or the pathless line names another run.
- **`flow-pointer`'s `start` stdout** (around 5038) is unchanged.

New assertions in an existing standalone section, `submit` or `withdraw`, whichever already drives these commands:

- Each of `dispatch`, `park`, `unpark`, `withdraw`, `amend`, `reconfirm`, `abort` and `checkpoint` exits 0 with empty stdout.
- `reconcile` and `check-worktree` print exactly one line, which `json.loads` parses to today's keys.
- `check-worktree` on a free worktree prints a line that contains `"occupying_state": null`.

**verification_path:**

- `dev/kein-dev check-execute-state --only submit,close,review-routes,withdraw,default-run-path` exits 0.
- `dev/kein-dev check-execute-state` exits 0. Then `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-flow` and `dev/kein-dev check-fsd-hooks` exit 0. These three parse `start`'s stdout, the last line of a printed `abort ... && start ...` recovery, and `reconcile`'s JSON.
- `dev/kein-dev check-waiver-lock` exits 0.
- `grep -n "occupying_state\": null" plugin/skills/cancel/SKILL.md` still matches lines 61 and 75. A reviewer runs `ocs state execute check-worktree` once in a scratch repository and confirms that the printed line contains that text.
- **RED proof:** restoring `print(args.destination)` after `close` alone must fail the moved `close` pin. Run it as in T1.

**rationale:** The owner observed that every success prints a path the caller passed. This task removes that, and the bytes in machine output that no reader uses. It is separate from T1 because a reviewer could accept quieter successes and reject the refusal format, or the reverse.

### T3 — `--help` is a short index, and `SKILL.md` stops injecting it

- **id:** `T3`
- **title:** --help is a short index and SKILL.md stops injecting it
- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`, `plugin/skills/execute/SKILL.md`, `.agents/docs/open-threads.md`

**completion_condition:**

- D6 holds.
- `EXECUTE_HELP` holds the new rows for all 15 commands, and `legacy-commands` still requires the list to hold exactly those rows.
- A new assertion in `legacy-commands` bounds the top-level help: `len(stdout)` is at most 1,500 under `COLUMNS=80`, the width argparse uses for the lead. The same section still checks every usage tail and argument help string.
- `SKILL.md` no longer injects `--help`, and its References line points to `state-schema.md`'s command index and to per-command `--help`.
- `open-threads.md` holds one entry for D7, with a "Reopen when" line: when an owner or a measured transcript names ralplan or fsd output cost, or the next edit of either `main`.
- `docs/en` and `docs/ko` do not quote the help text, and the one thing they say about it changes: `docs/en/reference/cli.md:144` and `docs/ko/reference/cli.md:144` say that the `execute` and `ralplan` skills embed `ocs state <workflow> --help` when they load, which stops being true of `execute` here, so both lines are changed in the same commit to say that only the `ralplan` skill does. Nothing else in `docs/`, `README.md` or `README.ko.md` is touched. (Factual correction made at the final audit: the plan's Evidence did not look at `cli.md:144`, which describes the injection rather than quoting the help.)

**verification_path:**

- `dev/kein-dev check-execute-state --only legacy-commands` exits 0, under the default `python3` and also with `/usr/bin/python3` (3.9) running `KEIN_ROOT=$PWD/plugin /usr/bin/python3 dev/libexec/check-execute-state --only legacy-commands`. argparse layout differs across versions, and the size bound must hold on both.
- `COLUMNS=80 python3 plugin/skills/execute/scripts/state.py --help | wc -c` prints at most 1500.
- `grep -n 'execute --help 2>&1' plugin/skills/execute/SKILL.md` prints nothing.
- `claude plugin validate plugin --strict` exits 0.
- `dev/kein-dev check-execute-state` exits 0 (the last full run of the plan).
- **RED proof:** restoring today's `dispatch` row must fail `legacy-commands`, on both the row text and the size bound.
- A reviewer reads every dropped row clause against `state-schema.md` and `SKILL.md`, and names any rule that no longer appears in either. Each such rule is either restored to a row or added to the schema in this task.

**rationale:** The injected help costs about 2.7 KB at every skill load, and 30 explicit `--help` calls in the measured week. It also duplicates an index the lead reads anyway. This task changes no behaviour, so it lands last.

## Risks

- **The run that executes this plan uses the state machine it is changing.** If the lead's `ocs` resolves to this checkout's `plugin/`, its own commands go quiet on success after T2, and its refusals change shape after T1. Mitigation: the lead keeps passing explicit paths and reads exit status, which D3 leaves as the success signal. Nothing in the lead's loop parses per-run stdout.
- **A lead, or a script outside this repository, captures a per-run command's stdout,** for example `S=$(ocs state execute dispatch ...)`. Nothing in the repository does. The installed harness's users would see an empty capture. Mitigation: `start`, the only command whose output is new to the caller, still prints. `state-schema.md` states the change, and the T2 commit message names it. Accepted residual: an outside script would break visibly, not silently, because it would get an empty path.
- **A hint that names a wrong cause** would cost more than the bare message. Mitigation: D2 fires hints on conditions of the inputs that always refuse, and T1 cases 1, 3 and 4 hold both directions (hint present with its cause, absent without it).
- **argparse output drifts by Python version** and breaks the 1,500-byte bound or a row pin. Mitigation: T3 verifies under both interpreters. If they disagree, shorten the rows, and do not loosen the bound.
- **A message's own text changes by accident** while the join sites are rewritten, which would move a pin in fsd's checks. Mitigation: T1's `git diff` grep over `errors.append`/`errors.extend` lines, and the three fsd checks in T1 and T2.

## Open Questions

- Should `reconcile`'s drift `required_action` also carry the saved `next_action`, so a lead resuming after it has inspected the drift knows where the run was? That adds text the owner asked to cut, and no transcript was examined for it.
- Is `(xN)` the count marker the owner wants? Something like `×N` reads better but is not ASCII, and stderr is read by models and terminals alike.
- When the ralplan and fsd follow-up (D7) is taken up, should it share D1's formatter through a small common module, or copy it? Sharing creates a fourth import edge between the state scripts, and copying risks drift.
