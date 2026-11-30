#!/usr/bin/env bash
# Human-in-the-loop reproduction loop.
# Copy this file, edit the steps below, and have the user run it in their own terminal.
#
# Usage:
#   bash hitl-loop.sh <result-file>
#
# <result-file> is a path under the directory `ocs state-dir runs/diagnose` prints. Each
# capture is appended to it as it is entered, and the lead reads that file afterwards.
# Single-line values are written as KEY=VALUE; multi-line values as a KEY<<END_KEY block.
#
# Three helpers:
#   step "<instruction>"           -> show instruction, wait for Enter
#   capture VAR "<question>"       -> show question, read ONE line into VAR
#   capture_block VAR "<question>" -> read many lines (a pasted error, a log excerpt) up to a
#                                     line holding only "." or end of input
#
# `capture` and `capture_block` are for observations. Sign-in and anything secret is a `step`:
# the user does it and nothing is recorded. A pasted multi-line value goes to `capture_block`,
# because `capture` stops at the first line and the rest would be typed into the user's shell.

set -euo pipefail

out="${1:?usage: bash hitl-loop.sh <result-file>}"
# Fail before the first step when the result file cannot be written. Bash 3.2 (macOS) does not
# stop on a failed redirection inside a function under `set -e`, so every write ends in `|| exit 1`.
: > "$out" || exit 1

step() {
  printf '\n>>> %s\n' "$1"
  read -r -p "    [Enter when done] " _
}

capture() {
  local var="$1" question="$2" answer
  printf '\n>>> %s\n' "$question"
  read -r -p "    > " answer
  printf -v "$var" '%s' "$answer"
  printf '%s=%s\n' "$var" "$answer" >> "$out" || exit 1
}

capture_block() {
  local var="$1" question="$2" line text=""
  printf '\n>>> %s\n    (finish with a line holding only a period)\n' "$question"
  while IFS= read -r line || [ -n "$line" ]; do
    [ "$line" = "." ] && break
    text="${text}${line}"$'\n'
  done
  printf -v "$var" '%s' "$text"
  printf '%s<<END_%s\n%sEND_%s\n' "$var" "$var" "$text" "$var" >> "$out" || exit 1
}

# --- edit below ---------------------------------------------------------

step "Open the app at http://localhost:3000 and sign in."

capture ERRORED "Click the 'Export' button. Did it throw an error? (y/n)"

capture_block ERROR_MSG "Paste the error message (or type 'none'):"

# --- edit above ---------------------------------------------------------

printf '\nSaved to %s\n' "$out"
