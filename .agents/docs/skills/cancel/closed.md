# `cancel`: what was open and is now closed

## `check-waiver-lock` is not in CI

`dev/libexec/check-waiver-lock` feeds the lock synthetic hook input, but `.github/workflows/ci.yml` lists its checks one by one and does not list it, while `check-git-guard` and `check-spawn-guard` are listed. A change that breaks the lock would pass CI. Adding it was outside the documentation task that wrote this record.

**Reopen when** `.github/workflows/ci.yml` is next edited, or a change to the lock lands without `check-waiver-lock` having run in CI. The item is done once the check is in the matrix.

**Closed 2026-12-03:** `check-waiver-lock` was added to the check matrix in `.github/workflows/ci.yml` in the commit that moved this item here.
