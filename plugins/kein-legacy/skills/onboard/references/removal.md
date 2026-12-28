# Removing the setup

Read before running `remove`. Applying is one command and needs no explanation; removing has four things a caller has to know, and none is visible from the command line.

```sh
sh "${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/onboard.sh" remove [--step hud]
```

## The plugin stays enabled

Disabling the plugin also stops the HUD, and it is not how this is done. Keeping the harness while dropping the machine setup is the case removal exists for — isolating whether the HUD is behind some display problem, or handing a machine back without giving up the skills.

What arms the hook is a marker file, not the plugin. Removal clears the marker, and the hook returns without doing anything on every prompt after that.

## Order, and why the report says less than it did

Inside the HUD step, removal clears the marker before restoring Orca's script. Restoring the script first is undone by the next prompt rather than failing: the hook would still be armed, find the wrapper gone, and put it back. The script already does this; the reason is here so that nobody reorders it.

For the same reason a removal often has little to do. Orca reverts its statusline at every launch, so on a machine that has restarted since the wrapper went on, clearing the marker is the whole job and the report says the wrapper was not there. That is the normal case, not a sign that something went wrong earlier.

A HUD put on with the hook off (`--hud-hook off`) has no marker to clear, and `remove --step hud` takes it out the same way, by restoring Orca's script from the backup. `status` reports such a HUD as `once` while the wrapper is still in Orca's script, and as `off` once Orca has stripped it. `remove` also clears the file `hud-hook-off` that keeps the hook-off answer, so a later `apply` starts with the hook armed again.

## A leftover rules link is deleted by `remove`, and by `apply`

Earlier versions linked `<config home>/rules/kein-standing-prompt.md` to the plugin's `standing-prompt.md`. The rule is now the `kein-legacy:standing-prompt` skill that a hook asks an agent to invoke, so `remove` and `apply` without `--step` delete that link when it points at a `prompts/standing-prompt.md`, and report a link to anything else and leave it. Only the symlink goes and the file it named stays. The link carried the harness's own rule, which the skill carries whether or not the link is there; a link the user pointed at a copy of their own at such a path loses the link too, and that copy no longer loads by itself. `--step hud` leaves it alone.

`<config home>/kein/hud.json` stays after `remove`: it is the user's choice of segments rather than machine setup, and applying again picks it up.

## The prompt layers stay

`remove` leaves `~/.agents/kein/prompts/lead.md` and `worker.md` in place and, when either exists, reports `left`. They are the user's text, empty or not, so removal does not delete them; a user who wants them gone deletes them by hand.

## What removal cannot do

Nothing here uninstalls the plugin, and nothing restores a hand-made setup that onboarding replaced. Orca's statusline script comes back from the backup under `<config home>/kein/onboard/`, and that backup is Orca's own version — refreshed whenever the hook found the file unwrapped, so it tracks Orca's updates rather than freezing at first install.
