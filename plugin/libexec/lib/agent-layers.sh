# Sourceable. No shebang and no `set` — the caller owns both.
#
# The user's and the project's prompt layers for a role, the same files `hooks/prompt-layers.py` appends on the Claude side. Both run `libexec/lib/layers.py`, so which files count, their order and what a malformed one costs are written once, in that module's docstring: `~/.agents/kein/prompts/<role>.md` and each `<role>.*.md` beside it in byte order, then the project's `.agents/kein/prompts/` the same way, the project resolved in `ocs state-dir`'s order without its config-home fallback; a frontmatter block (a first line of exactly `---`, `key: value` lines, a closing `---`) is validated against a registry that holds one key, `disable-in-toss`, `true` or `false`, and stripped; a file with an unknown key or a malformed block is skipped with a notice.
# The plugin's own `prompts/<role>.md` is not among them. It carries what the Claude runtime and the plugin's hooks make true, which a vendor lane does not run under; the layers live under `.agents/` because they are meant to be vendor-neutral.
# Prints nothing when no layer exists or holds anything but whitespace. A skipped or unreadable layer is reported on stderr as `ocs: ...`.
#
# Always returns 0. The callers run under `set -eu` and launch a worker next, and a typo in a hand-written layer must not abort that launch; when `python3` itself fails, one `ocs:` notice says the layers were not read.

# Prefixed locals: this is sourced into someone else's shell, and POSIX sh has no `local`.
agent_layers() {
  _al_role=$1
  _al_reader=${KEIN_ROOT:-}/libexec/lib/layers.py
  if [ -n "${KEIN_ROOT:-}" ] && [ -f "$_al_reader" ]; then
    python3 "$_al_reader" "$_al_role" --vendor || printf 'ocs: the %s prompt layers could not be read (layers.py failed); this worker starts without them.\n' "$_al_role" >&2
  else
    printf 'ocs: the %s prompt layers could not be read (no layers.py under KEIN_ROOT); this worker starts without them.\n' "$_al_role" >&2
  fi
  return 0
}
