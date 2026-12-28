#!/bin/sh
#: Apply, report, or remove the machine setup the harness needs.
#
# Four steps, each idempotent and each reporting `applied`, `already`, `skipped` or `removed` with a reason: `python` and `findings` only check, and `hud` and `prompts` write only what their flags ask for. Not one transaction: a machine without Orca still gets its Python check, and a user isolating a problem removes one step and keeps the other.
# One more thing is not a step: the link the harness used to make under ~/.claude/rules, which `apply` and `remove` delete when they find one (see `legacy` below).
#
# Everything it writes lives in four places, none of them an edit that cannot be undone: the HUD segment choice in ~/.claude/kein/hud.json, a state directory under ~/.claude/kein/onboard, a block prepended to Orca's own statusline script, which Orca itself rewrites at every launch, and empty prompt-layer files under ~/.agents/kein/prompts, created only when asked for and never overwritten. ~/.claude/settings.json is never touched.
set -eu

usage() {
  cat <<'EOF'
usage: onboard.sh <status|apply|remove> [--step python|hud|prompts|findings] [--hud-hook on|off] [--hud-segments LIST] [--prompts LIST]

  status          what is in place, what is not, and what came undone on its own
  apply           put the missing pieces in place, and delete a leftover rules link
  remove          take them out, with the plugin left enabled

  --step <name>   act on one step only: python, hud, prompts or findings. Default: every step
  --hud-hook      with apply: on arms the hook that puts the HUD back after Orca strips
                  it at launch; off puts the HUD on once and disarms the hook. Without it
                  the last answer stands, and a HUD going in for the first time gets the hook.
                  apply touches the HUD only with --hud-hook, --hud-segments or --step hud
  --hud-segments  with apply: the HUD segments to show, comma-separated, from
                  model,project,git,ctx,5h,wk. Default: leave the choice as it is
  --prompts       with apply: the user-wide prompt layers to create empty, comma-separated,
                  from lead,worker. A layer that exists is left as it is. Default: none
EOF
}

command=${1:-status}
case "$command" in
  status | apply | remove) shift ;;
  -h | --help | help) usage; exit 0 ;;
  *) printf 'onboard: unknown command %s\n\n' "$command" >&2; usage >&2; exit 1 ;;
esac

step=all
segments=
hud_hook=
prompts=
while [ $# -gt 0 ]; do
  case "$1" in
    --step) step=${2:-}; shift 2 || { printf 'onboard: --step wants a name\n' >&2; exit 1; } ;;
    --hud-segments) segments=${2-}; shift 2 || { printf 'onboard: --hud-segments wants a list\n' >&2; exit 1; } ;;
    --hud-hook) hud_hook=${2:-}; shift 2 || { printf 'onboard: --hud-hook wants on or off\n' >&2; exit 1; } ;;
    --prompts) prompts=${2-}; shift 2 || { printf 'onboard: --prompts wants a list\n' >&2; exit 1; } ;;
    # The consent flag of the retired rules step, still in the uninstall command older docs gave; it asks for nothing now.
    --yes) shift ;;
    *) printf 'onboard: unknown option %s\n' "$1" >&2; exit 1 ;;
  esac
done
HUD_SEGMENTS='model project git ctx 5h wk'
if [ -n "$segments" ]; then
  for name in $(printf '%s' "$segments" | tr ',' ' '); do
    case " $HUD_SEGMENTS " in *" $name "*) ;; *) printf "onboard: no HUD segment '%s' (choose from: %s)\n" "$name" "$HUD_SEGMENTS" >&2; exit 1 ;; esac
  done
fi
case "$hud_hook" in '' | on | off) ;; *) printf "onboard: --hud-hook is on or off, not '%s'\n" "$hud_hook" >&2; exit 1 ;; esac
for name in $(printf '%s' "$prompts" | tr ',' ' '); do
  case "$name" in lead | worker) ;; *) printf "onboard: no prompt layer '%s' (choose from: lead worker)\n" "$name" >&2; exit 1 ;; esac
done
case "$step" in
  all | python | hud | prompts | findings) ;;
  rules) printf "onboard: the rules step is retired: the rule is now the kein-legacy:standing-prompt skill, which a hook asks an agent to invoke at its first edit of an instruction file. apply and remove (without --step) delete a leftover link\n" >&2; exit 1 ;;
  *) printf "onboard: no step '%s'\n" "$step" >&2; exit 1 ;;
esac

# CLAUDE_PLUGIN_ROOT is set when a session runs this. The fallback is for running it by hand
# from a clone, which is how it gets exercised without a session.
KEIN_ROOT=${CLAUDE_PLUGIN_ROOT:-$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)}
CONFIG_HOME=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
STATE="$CONFIG_HOME/kein/onboard"
RULES_LINK="$CONFIG_HOME/rules/kein-standing-prompt.md"
# The link used to be this one, to the plugin's `rules/` directory, which no longer exists.
LEGACY_RULES_LINK="$CONFIG_HOME/rules/kein"
# KEIN_ORCA_STATUSLINE points at another file, which is how this gets exercised without
# writing to the statusline the running session is using.
ORCA_STATUSLINE=${KEIN_ORCA_STATUSLINE:-$HOME/.orca/agent-hooks/claude-statusline.sh}
MARKER='# >>> kein hud wrapper'
HUD_CONFIG="$CONFIG_HOME/kein/hud.json"
# The user-wide prompt layers hooks/prompt-layers.py reads, which it resolves from the home directory and not from CLAUDE_CONFIG_DIR.
PROMPT_LAYERS="$HOME/.agents/kein/prompts"

say() { printf '  %-8s %-7s %s\n' "$1" "$2" "$3"; }

wants() { [ "$step" = all ] || [ "$step" = "$1" ]; }

# --- python --------------------------------------------------------------------------
# Most of the hooks and of `ocs` run under `python3`. A hook that cannot start fails with "command not found", which Claude Code does not treat as blocking, so the git guard, the spawn guard, the prompt layers and the standing-prompt guard go quiet with nothing saying so. This step exists to say so.
# It installs nothing: the interpreter is the machine's, and onboarding does not manage vendor runtimes.
# The floor is 3.9 because every .py parses there; the checks that run them have been run on it (see the commit that added this).
PY_MIN_MAJOR=3
PY_MIN_MINOR=9

platform_name() {
  case "$(uname -s 2>/dev/null)" in
    Darwin) echo macos ;;
    Linux) echo linux ;;
    MINGW* | MSYS* | CYGWIN*) echo windows ;;
    *) echo other ;;
  esac
}

python_guidance() {
  case "$(platform_name)" in
    macos) printf '%s\n' "install it with \`xcode-select --install\` (Command Line Tools) or \`brew install python\`, then open a new terminal" ;;
    linux) printf '%s\n' "install it with your package manager, e.g. \`sudo apt install python3\` or \`sudo dnf install python3\`" ;;
    *) printf '%s\n' "install Python $PY_MIN_MAJOR.$PY_MIN_MINOR or newer and put it on PATH as \`python3\`" ;;
  esac
}

python_report() {
  py=$(command -v python3 2>/dev/null || true)
  if [ -z "$py" ]; then
    say python blocked "no \`python3\` on PATH; the hooks (git guard, spawn guard, prompt layers, standing-prompt guard) and ocs will not run. $(python_guidance)"
    return 1
  fi
  # On a Mac without the Command Line Tools /usr/bin/python3 is a stub that opens an install dialog when run, so it is not run.
  if [ "$py" = /usr/bin/python3 ] && [ "$(platform_name)" = macos ] && ! xcode-select -p >/dev/null 2>&1; then
    say python blocked "$py is the stub that opens an installer rather than a Python; $(python_guidance)"
    return 1
  fi
  if "$py" -c "import sys; sys.exit(0 if sys.version_info >= ($PY_MIN_MAJOR, $PY_MIN_MINOR) else 1)" 2>/dev/null; then
    say python already "$py $("$py" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null)"
  else
    say python blocked "$py is $("$py" --version 2>&1), and the harness needs $PY_MIN_MAJOR.$PY_MIN_MINOR or newer. $(python_guidance)"
    return 1
  fi
}

# --- legacy --------------------------------------------------------------------------
# The harness used to put its standing-prompt rule in front of every session through a symlink at <config home>/rules/kein-standing-prompt.md. A plugin cannot ship rules, so the link was the only way. The rule is now the `kein-legacy:standing-prompt` skill, which a hook asks an agent to invoke at the moment it edits an instruction file, and the link, where it still resolves, would load the whole rule into an agent at its first read of one, editing or not.
# Not a step: it has nothing to apply, so it takes no `--step`, and it runs with `apply` and `remove` for every step. The one link it deletes is one that points at a `prompts/standing-prompt.md`, which is what this harness made, wherever the checkout or cache version it names lives. A link to anything else is the user's, and is reported and left.
# The older link at <config home>/rules/kein, to a `rules` directory the plugin no longer has, goes the same way.

legacy_state() {
  if [ -L "$RULES_LINK" ]; then
    case "$(readlink "$RULES_LINK")" in */prompts/standing-prompt.md) echo kein ;; *) echo other ;; esac
  elif [ -e "$RULES_LINK" ]; then
    echo occupied
  else
    echo absent
  fi
}

legacy_old_link() { [ -L "$LEGACY_RULES_LINK" ] && case "$(readlink "$LEGACY_RULES_LINK")" in */rules) return 0 ;; esac; return 1; }

legacy_status() {
  case "$(legacy_state)" in
    kein)     say legacy found "$RULES_LINK -> $(readlink "$RULES_LINK"); the standing-prompt rule no longer loads this way, and apply or remove deletes it" ;;
    other)    say legacy other "$RULES_LINK points at $(readlink "$RULES_LINK"), not at a standing-prompt.md; left alone" ;;
    occupied) say legacy other "$RULES_LINK exists and is not a symlink; left alone" ;;
  esac
  if legacy_old_link; then say legacy found "$LEGACY_RULES_LINK, the old link to the plugin's rules/ directory; apply or remove deletes it"; fi
}

# Returns 1 when a link it means to delete cannot be, so that `apply` still reaches the HUD step, as every step does.
legacy_clear() {
  cleared=0
  case "$(legacy_state)" in
    kein)
      was=$(readlink "$RULES_LINK")
      if rm "$RULES_LINK" 2>/dev/null; then say legacy removed "$RULES_LINK, which pointed at $was"
      else say legacy blocked "could not delete $RULES_LINK"; cleared=1; fi ;;
    other)    say legacy other "$RULES_LINK points at $(readlink "$RULES_LINK"), not at a standing-prompt.md; left alone" ;;
    occupied) say legacy other "$RULES_LINK exists and is not a symlink; left alone" ;;
  esac
  if legacy_old_link; then
    if rm "$LEGACY_RULES_LINK" 2>/dev/null; then say legacy removed "$LEGACY_RULES_LINK, the old link to the plugin's rules/ directory"
    else say legacy blocked "could not delete $LEGACY_RULES_LINK"; cleared=1; fi
  fi
  return "$cleared"
}

# --- hud -----------------------------------------------------------------------------
# The marker file is the hook's off-switch. With it absent the repair hook returns before
# doing anything, which is what lets the wrapper stay off while the plugin stays enabled.

# A missing statusline file says nothing about why, and the two causes have different next steps: Orca is not installed, or it is installed and has not written its hooks yet because it never ran.
hud_skipped() {
  if [ -d "$(dirname "$ORCA_STATUSLINE")" ] || command -v orca >/dev/null 2>&1; then
    say hud skipped "no Orca statusline at $ORCA_STATUSLINE; open Orca once so it writes its hooks, then run apply again"
  else
    say hud skipped "Orca is not installed (no \`orca\` on PATH and no $(dirname "$ORCA_STATUSLINE")); the HUD lives in Orca's statusline, so install Orca and run apply again"
  fi
}

hud_wrapped() { [ -f "$ORCA_STATUSLINE" ] && grep -q "$MARKER" "$ORCA_STATUSLINE"; }

hud_segments_now() {
  if [ -f "$HUD_CONFIG" ]; then
    python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); print(",".join(c["segments"]) if "segments" in c else "all (no segments in "+sys.argv[1]+")")' "$HUD_CONFIG" 2>/dev/null || echo "unreadable ($HUD_CONFIG)"
  else
    echo "all (no $HUD_CONFIG)"
  fi
}

# Written before the "already rendering" shortcut, because a user changing what the HUD shows is re-running apply on a machine that is otherwise done.
hud_write_segments() {
  [ -n "$segments" ] || return 0
  mkdir -p "$(dirname "$HUD_CONFIG")"
  # Merged into what is there, so a key the user set by hand (rate_limit_log) survives a change of segments; a file that does not parse is left for the user rather than replaced, since replacing it would drop those keys.
  hud_write_rc=0
  python3 -c 'import json,os,sys
try:
    config = {}
    if os.path.exists(sys.argv[1]):
        try:
            text = open(sys.argv[1]).read()
            config = json.loads(text) if text.strip() else {}
        except ValueError:  # UnicodeDecodeError is one too
            sys.exit(3)
    if not isinstance(config, dict):
        config = {}
    config["segments"] = [s for s in sys.argv[2].split(",") if s]
    with open(sys.argv[1], "w") as handle:
        json.dump(config, handle)
        handle.write("\n")
except OSError as error:
    print(error, file=sys.stderr)
    sys.exit(4)' "$HUD_CONFIG" "$segments" 2>/dev/null || hud_write_rc=$?
  case "$hud_write_rc" in
    0) ;;
    3) say hud blocked "$HUD_CONFIG is not valid JSON; fix or delete it, then apply again"; return 1 ;;
    *) say hud blocked "could not read or write $HUD_CONFIG"; return 1 ;;
  esac
  say hud applied "segments: $segments ($HUD_CONFIG)"
}

hud_status() {
  if [ ! -f "$ORCA_STATUSLINE" ]; then hud_skipped; return 0; fi
  if [ -f "$STATE/hud-enabled" ]; then
    say hud segments "$(hud_segments_now)"
    if hud_wrapped; then say hud already "rendering, and the hook will keep it that way"
    else say hud pending "enabled; the wrapper goes back on the next prompt"; fi
  else
    if hud_wrapped; then say hud once "on with the hook off; Orca strips it at its next launch"
    elif [ -f "$STATE/hud-hook-off" ]; then say hud off "stripped by Orca, hook off; apply --step hud puts it on once again"
    else say hud absent "not enabled"; fi
  fi
}

hud_apply() {
  if [ ! -f "$ORCA_STATUSLINE" ]; then hud_skipped; return 0; fi
  # Another wrapper in the same file renders its own line and ours, which reads as the HUD
  # having duplicated rather than as two programs both being installed.
  if grep -q '>>> claude-hud wrapper' "$ORCA_STATUSLINE" 2>/dev/null; then
    say hud blocked "$ORCA_STATUSLINE already carries a claude-hud wrapper; remove that first"
    return 1
  fi
  hud_write_segments || return 1
  hook=$hud_hook
  # Not asked about the hook: the last answer, kept in hud-hook-off because Orca's strip erases every other trace of it, and the hook for a HUD going in for the first time.
  if [ -z "$hook" ]; then
    if [ -f "$STATE/hud-hook-off" ]; then hook=off; else hook=on; fi
  fi
  mkdir -p "$STATE"
  if [ "$hook" = off ]; then
    : > "$STATE/hud-hook-off"
    if hud_wrapped && [ ! -f "$STATE/hud-enabled" ]; then say hud already "on once with the hook off"; return 0; fi
    was_armed=no; [ -f "$STATE/hud-enabled" ] && was_armed=yes
    # The marker is what arms the hook, so it is set for this one run of the hook's own code and taken away again.
    : > "$STATE/hud-enabled"
    CLAUDE_PLUGIN_ROOT="$KEIN_ROOT" sh "$KEIN_ROOT/hud/repair.sh" || :
    rm -f "$STATE/hud-enabled"
    if hud_wrapped; then
      if [ "$was_armed" = yes ]; then say hud applied "hook disarmed; the HUD stays on once, until Orca's next launch"
      else say hud applied "on once with the hook off; Orca strips it at its next launch"; fi
    else say hud blocked "the wrapper did not go on; the hook is not armed"; return 1; fi
    return 0
  fi
  rm -f "$STATE/hud-hook-off"
  if [ -f "$STATE/hud-enabled" ] && hud_wrapped; then say hud already "rendering"; return 0; fi
  : > "$STATE/hud-enabled"
  # The same code path the hook runs, so applying and self-healing cannot drift apart.
  CLAUDE_PLUGIN_ROOT="$KEIN_ROOT" sh "$KEIN_ROOT/hud/repair.sh" || :
  if hud_wrapped; then
    say hud applied "wrapper on; backup at $STATE/orca-statusline.original"
  else
    say hud pending "enabled; the wrapper goes on at the next prompt"
  fi
}

hud_remove() {
  removed=no
  if [ -f "$STATE/hud-enabled" ]; then rm -f "$STATE/hud-enabled"; removed=yes; fi
  if [ -f "$STATE/hud-hook-off" ]; then rm -f "$STATE/hud-hook-off"; removed=yes; fi
  # Order matters: the marker goes first. Restoring the script while the hook is still armed
  # is undone by the next prompt.
  if hud_wrapped; then
    if [ -f "$STATE/orca-statusline.original" ]; then
      cat "$STATE/orca-statusline.original" > "$ORCA_STATUSLINE"
      chmod +x "$ORCA_STATUSLINE" 2>/dev/null || :
      say hud removed "wrapper off, Orca's own statusline restored"
    else
      say hud partial "hook disarmed, but no backup to restore; Orca reverts its own script at its next launch"
    fi
    return 0
  fi
  if [ "$removed" = yes ]; then say hud removed "the hook and its kept answer cleared; the wrapper was not on"
  else say hud already "nothing of ours in place"; fi
}

# --- prompts -------------------------------------------------------------------------
# The user-wide layers hold the user's own text. This step creates an empty file for a layer the user asked for, so the place exists and can be found, and writes no content of its own. The hook skips an empty layer, so creating one changes nothing until the user writes in it.
prompts_status() {
  for role in lead worker; do
    # The test the hook applies: a layer with no character but whitespace hands nothing in, so it is reported empty.
    if [ -f "$PROMPT_LAYERS/$role.md" ] && grep -q '[^[:space:]]' "$PROMPT_LAYERS/$role.md" 2>/dev/null; then say prompts already "$PROMPT_LAYERS/$role.md"
    elif [ -e "$PROMPT_LAYERS/$role.md" ]; then say prompts empty "$PROMPT_LAYERS/$role.md exists and holds nothing yet"
    else say prompts absent "$PROMPT_LAYERS/$role.md"; fi
  done
}
prompts_apply() {
  if [ -z "$prompts" ]; then prompts_status; return 0; fi
  for role in $(printf '%s' "$prompts" | tr ',' ' '); do
    target="$PROMPT_LAYERS/$role.md"
    if [ -e "$target" ]; then say prompts already "$target; left as it is"; continue; fi
    if mkdir -p "$PROMPT_LAYERS" 2>/dev/null && touch "$target" 2>/dev/null; then say prompts applied "$target, empty"
    else say prompts blocked "could not create $target"; return 1; fi
  done
}
# --- findings ------------------------------------------------------------------------
# A check that runs only where the kein-findings plugin is enabled, which is when its `findings` command is on PATH. Without it the step prints nothing, since that plugin is optional.
findings_report() {
  command -v findings >/dev/null 2>&1 || return 0
  if where=$(findings where 2>/dev/null); then say findings already "$where"
  else say findings absent "no findings root; create ~/.agents/findings, or set KEIN_FINDINGS_DIR to the directory to use"; fi
}
# --- run -----------------------------------------------------------------------------

printf 'kein onboard: %s\n' "$command"
printf '  plugin   %s\n' "$KEIN_ROOT"
case "$(platform_name)" in
  macos) printf '  platform macOS\n\n' ;;
  linux) printf '  platform Linux (not verified; the scripts use no macOS-only command except ocs ask antigravity)\n\n' ;;
  windows) printf '  platform Windows (not supported yet: the scripts need a POSIX sh and Python fcntl)\n\n' ;;
  *) printf '  platform %s (not verified)\n\n' "$(uname -s 2>/dev/null)" ;;
esac

failed=0
case "$command" in
  status)
    wants python && { python_report || :; }
    [ "$step" = all ] && legacy_status
    wants hud   && hud_status
    wants prompts && prompts_status
    wants findings && findings_report
    ;;
  apply)
    wants python && { python_report || failed=1; }
    [ "$step" = all ] && { legacy_clear || failed=1; }
    # The HUD is put in, or changed, only when asked: a bare apply reports it and leaves it.
    if wants hud; then
      if [ "$step" = hud ] || [ -n "$hud_hook" ] || [ -n "$segments" ]; then hud_apply || failed=1; else hud_status; fi
    fi
    wants prompts && { prompts_apply || failed=1; }
    wants findings && findings_report
    ;;
  remove)
    # Reverse order, so the piece with a live mechanism behind it comes off first.
    wants hud   && { hud_remove   || failed=1; }
    [ "$step" = all ] && { legacy_clear || failed=1; }
    wants python && say python already "nothing of ours; onboarding never installed Python"
    if wants prompts && { [ -e "$PROMPT_LAYERS/lead.md" ] || [ -e "$PROMPT_LAYERS/worker.md" ]; }; then
      say prompts left "the prompt layers are the user's text; delete them by hand if they should go"
    fi
    ;;
esac

printf '\n'
exit "$failed"
