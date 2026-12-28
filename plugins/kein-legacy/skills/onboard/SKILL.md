---
name: onboard
description: Use to set up a machine for this harness, to report what of that setup is in place, or to take it back out. Checks Python and the findings root, asks before putting in the Orca statusline HUD, its repair hook and the user-wide prompt layers, and deletes the rules link that earlier versions made.
argument-hint: "[status | apply | remove] [--step python|hud|prompts|findings] [--hud-hook on|off] [--hud-segments LIST] [--prompts lead,worker]"
disable-model-invocation: true
---

# Onboarding a machine

`scripts/onboard.sh` does every step. Run it; do not reproduce its steps by hand.

```sh
sh "${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/onboard.sh" status
sh "${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/onboard.sh" apply [flags from the answers]
```

Start with `status` and show the user what it printed, whatever they asked for. A machine that is already set up is the common case, and knowing that before `apply` is what stops a report claiming work that did not happen.

## Checked, not asked

- **python**: a `python3` of 3.9 or newer on PATH. It installs nothing. The Python hooks fail silently without it, so on `blocked` give the user its install guidance and say which guards stay off until they do.
- **findings**: where the kein-findings plugin is enabled, whether its findings root exists. Without that plugin the step prints nothing, and there is nothing to say about it.
- **legacy**: the link earlier versions made at `<config home>/rules/kein-standing-prompt.md`. The standing-prompt rule is now the `kein-legacy:standing-prompt` skill, so `apply` and `remove` delete the link when it points at a `prompts/standing-prompt.md`, and report a link to anything else and leave it.

## Asked, then applied

Ask only about what `status` shows is not in place, or what the user asked to change, in one round of questions; a flag the user already typed is their answer to that question. Then run `apply` once with the flags the answers give.

1. **The HUD**, only when `status` did not report it `skipped` for want of Orca, since the HUD lives in Orca's statusline. Ask whether to put it in. `apply` touches the HUD only when it is given `--hud-hook`, `--hud-segments` or `--step hud`, so a no is leaving all three out.
2. **Its repair hook**, when the HUD is going in. Orca strips the HUD at every launch, and the hook puts it back within one message. With the hook off (`--hud-hook off`) the HUD stays only until Orca's next launch. Recommend on, and pass the answer as `--hud-hook on` or `--hud-hook off`. Without `--hud-hook` the last answer stands, even after Orca has stripped a HUD that was on once.
3. **The HUD segments**, when the HUD is going in: one multi-select over the six, all preselected as the recommendation — `model` (name and effort), `project`, `git` (branch, shown beside the project), `ctx` (context percent), `5h` and `wk` (usage windows; each drops itself when the plan has no such limit). The order is fixed, so the question is only which to include. Pass the answer as `--hud-segments model,project,ctx,wk`.
4. **The user-wide prompt layers**, for each of `~/.agents/kein/prompts/lead.md` and `worker.md` that `status` reports absent. `--prompts lead,worker` creates the chosen ones empty; a layer that exists is never touched, and an empty one hands nothing in. Tell the user what a layer is for — text added to every lead or every worker prompt in every project, such as the language to talk in — and that what goes in it is theirs to write.

A user who declines the HUD while `status` shows it on is asking to take it out: that is `remove --step hud`, described below.

## Reporting

Report what the script printed rather than restating it as success. A step can report `skipped` (its precondition is absent) or `blocked` (something is in the way), and both are outcomes to relay, not failures to retry: the script is idempotent, so a step that did not take will not take on a re-run either. Once the HUD went in, tell the user it appears at the next prompt rather than immediately.

## Taking it out

Read [removal.md](references/removal.md) before removing anything. Removal is not the mirror image of applying, it has an order that matters, and it deletes a leftover rules link as well.

## What it writes

Four places, and no edit that cannot be undone. `~/.claude/settings.json` is never written, and outside its own state directory and the Orca statusline block the only things it deletes are the legacy links under `<config home>/rules/` described above.

| | |
| :--- | :--- |
| `<config home>/kein/hud.json` | the HUD segments the user chose, written only when `--hud-segments` is given |
| `<config home>/kein/onboard/` | the marker that arms the repair hook, or with `--hud-hook off` the `hud-hook-off` file that keeps that answer, the resolved plugin path, and a backup of Orca's statusline script |
| `~/.orca/agent-hooks/claude-statusline.sh` | a block prepended in front of Orca's own relay, which Orca rewrites at every launch |
| `~/.agents/kein/prompts/lead.md`, `worker.md` | empty files, created only when `--prompts` names them |
