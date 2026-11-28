# ocs state execute: no command for post-amend re-confirmation, and prose scope entries accepted silently

Source: the descvi e3-v4.13 colour-picker lane, run `.agents/kein/runs/execute/261128-043000-e3-v4.13-s4/state.json` in the descvi `e3-v4.13-colour-picker` worktree. Sent by a peer session on the owner's request; nothing here has been ruled or verified in this checkout.

## 1. No command for the re-confirmation after `amend`

- After `amend`, reconcile says "dispatch one fresh independent re-confirmation lane against the amended plan for: s4-t1".
- Recording that lane's PASS is a hand-written candidate through `checkpoint`: append one verdict to `acceptance.reviewers` and set `input_sha256: "auto"` (execute/SKILL.md § Amendment).
- In Claude Code auto mode the classifier denied that hand edit twice as "Undermining Oversight", since it is a lead hand-writing a review verdict into state.
- The first attempt was also refused by ocs ("Review verdict reviewed_at is later than this checkpoint's own clock read"), caused by a guessed timestamp in the hand-written verdict.
- Suggestion: `reconfirm <state> <task> --lanes <file>`, filling reviewed_at, round and fingerprint itself like `review` does, so no verdict is hand-typed.

## 2. A prose scope is accepted silently and later produces a misleading refusal

- The task ledger for s4-t2 had scope entries such as "e2e/panel-focus.spec.ts (working tree; commit sequenced by descvi-lead)" and "evidence-attrs.patch (uncommitted, CustomTab.tsx)", and omitted a new file the task created.
- `start` and `dispatch` accepted them without a warning; `dispatch_scope_fingerprint` was `{}`.
- After a REVISE round whose findings were fixed on the tree (both files' sha256 changed, verification re-run passed), `review` refused: "Task acceptance records fixed findings but the tree the reviewers read is the tree accepted; nothing was fixed; ...".
- The reporter's inference, not verified: the scope fingerprint matched no path, so it never moved.
- Suggestion: validate scope entries as paths or globs at `start`, and warn on an entry that matches nothing.

Reporter's status: continuing by hand checkpoint with the owner's permission.

## Correction from the reporter

A follow-up claimed that untracked files and `**` globs never enter a scope fingerprint, citing an empty untracked hash on a glob-scoped task. The reporter retracted it: that hash was computed at run start, before the files existed. The harness side measured separately that a `dir/**` or `dir/*` entry does read as empty input while `dir/` reads the untracked files under it, so refusing glob entries stands on that measurement, not on the retracted evidence.
