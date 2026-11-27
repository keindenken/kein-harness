# Sourced by `ocs-team`, `ocs-doctor` and the onboard skill's script.
#
# Whether Orca is usable from this shell, as one of three words, so every caller names the same cause and the same next step.
# `orca` is the CLI that ships inside the app and is put on PATH by it, so a PATH miss means no install or an install that never linked it, and an `orca status` that fails means the app is installed and not running.
#
#   missing  `orca` is not on PATH
#   down     `orca` is on PATH and the app does not answer
#   ready    the app answers
orca_state() {
  command -v orca >/dev/null 2>&1 || { echo missing; return 0; }
  if orca status --json >/dev/null 2>&1; then echo ready; else echo down; fi
}

# What a person does about each state, in a sentence that can follow `<caller>: `.
orca_advice() {
  case "$1" in
    missing) printf '%s' '`orca` is not on PATH. Install Orca and open it once; the harness needs it for ocs team, ocs home-run and fsd-handoff, and the statusline HUD lives in its files.' ;;
    down)    printf '%s' 'the Orca app is not reachable. Start it with `orca open`.' ;;
    ready)   printf '%s' 'Orca is reachable.' ;;
  esac
}

# For a command that cannot go on without Orca: silent when ready, otherwise the advice on stderr and a non-zero return.
orca_require() {
  _orca_state=$(orca_state)
  [ "$_orca_state" = ready ] && return 0
  printf '%s: %s\n' "$1" "$(orca_advice "$_orca_state")" >&2
  return 1
}
