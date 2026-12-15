---
name: onboard
description: Use to set up a machine for this harness, to report what of that setup is in place, or to take it back out. Covers a Python check and the Orca statusline HUD, and deletes the rules link that earlier versions made.
argument-hint: "[status | apply | remove] [--step python|hud] [--hud-segments LIST]"
disable-model-invocation: true
---

# Onboarding a machine

Three things have to be true before the harness works as intended, and none of them can live in the repository: a `python3` of 3.9 or newer on PATH, a statusline HUD, and a hook that keeps that HUD alive against Orca reverting it. The Python check installs nothing: the Python hooks run under `python3` and fail silently without it, so when it reports `blocked`, give the user its install guidance and say which guards stay off until they do.

`scripts/onboard.sh` does all of it. Run it; do not reproduce its steps by hand.

```sh
sh "${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/onboard.sh" status
sh "${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/onboard.sh" apply
```

Start with `status` and show the user what it printed, whatever they asked for. It names each step's state and reason, and a machine that is already set up is the common case — `apply` on it changes nothing, but knowing that beforehand is what stops a report claiming work that did not happen.

**Ask what the HUD should show before the first `apply` of the hud step**, and again whenever the user wants it changed. Use one multi-select question over the six segments, with all of them preselected as the recommendation: `model` (name and effort), `project`, `git` (branch, shown beside the project), `ctx` (context percent), `5h` and `wk` (usage windows; each drops itself when the plan has no such limit). The order is fixed, so the question is only which to include. Pass the answer as `--hud-segments model,project,ctx,wk`. `status` prints the current choice, and a re-run of `apply` with a new list changes it without touching anything else. If the user asked for no particular HUD, apply without the flag and every segment shows.

Report what the script printed rather than restating it as success. A `legacy` line is the script finding, or deleting, the link that earlier versions made at `<config home>/rules/kein-standing-prompt.md`: the standing-prompt rule is now the `kein:standing-prompt` skill, which a hook asks an agent to invoke when it edits an instruction file, so the link is dead weight that, where it still resolves, would also load the whole rule into an agent at its first read of one, editing or not. A step can report `skipped` (its precondition is absent — no Orca, for instance) or `blocked` (something is in the way), and both are outcomes to relay, not failures to retry. Nothing here is worth a second attempt: the script is idempotent, so a step that did not take will not take on a re-run either.

**Two things are worth saying to the user once `apply` has run**, because neither is visible from the report: the HUD appears at the next prompt rather than immediately, and Orca strips it at every launch until the plugin's hook puts it back — which it does within one message.

## Taking it out

Read [removal.md](references/removal.md) before removing anything. Removal is not the mirror image of applying, it has an order that matters, and it deletes a leftover rules link as well.

## What it writes

Three places, and no edit that cannot be undone. `~/.claude/settings.json` is never written, and outside its own state directory and the Orca statusline block the only things it deletes are the legacy links under `<config home>/rules/` described above.

| | |
| :--- | :--- |
| `<config home>/kein/hud.json` | the HUD segments the user chose, written only when `--hud-segments` is given |
| `<config home>/kein/onboard/` | the marker that arms the hook, the resolved plugin path, and a backup of Orca's statusline script |
| `~/.orca/agent-hooks/claude-statusline.sh` | a block prepended in front of Orca's own relay |

The last of those is Orca's file, and Orca rewrites it at every launch on its own.
