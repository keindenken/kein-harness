# Sourced by `ocs-team` and `team-close.sh`.
#
# `worker-show` on Orca 1.4.246 and later answers with a concise view that has no `dispatch.status` or `dispatch.lastFailure`; the full record does, behind `--full` (measured 2026-11-03).
# The first attempt's output is kept only when it succeeded: a failed one (a host that does not know `--full`, or an unknown dispatch) prints its JSON error body on stdout, and appending the second attempt to it leaves two documents that parse as neither.
worker_show() {
  if _full_view=$(orca orchestration worker-show --dispatch "$1" --json --full 2>/dev/null); then
    printf '%s' "$_full_view"
  else
    orca orchestration worker-show --dispatch "$1" --json 2>/dev/null
  fi
}
