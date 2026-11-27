# How well-maintained repositories write AGENTS.md

Date: 2026-11-28. Status: complete for the four concerns asked about. Not audited by a second reader.

## Question

How do active, popular open-source repositories write their AGENTS.md (or CLAUDE.md where that is the primary file)? The result should inform an AGENTS.md template that a project-setup skill installs into new and existing repositories. Four concerns get specific attention: targeted vs full test runs, redundant verification, concurrent sessions and shared resources, and file ownership across concurrent sessions.

## Method and reading scope

- The agents.md site was fetched with `curl https://agents.md/` and its HTML reduced to text.
- 56 candidate repositories were probed with `curl https://raw.githubusercontent.com/<repo>/HEAD/{AGENTS,CLAUDE}.md`. 47 substantive files (more than 12 lines) were found in 45 repositories, plus short delegation or symlink files in others. `openai/codex` no longer has a root AGENTS.md; its last version (parent `5e96aabd68dc` of the removal commit) was read instead.
- Where a root file delegates test or concurrency rules to another file, that file was also read: pnpm's `testing-changes` skill, prisma's `running-tests.mdc` rule, openai-agents-python's `code-change-verification` skill, nx's `CONTRIBUTING.md` port section, spark's `.agents/agent-docs.md`, storybook's testing guideline, and vscode's `.github/copilot-instructions.md`. Other linked documents were not read; a "none found" below means none in the root file and in the files just listed.
- Stars and file history come from `gh api repos/<repo>` and `gh api "repos/<repo>/commits?path=<file>&per_page=100"` (count is capped at 100).
- Quotes were taken from the fetched text. Links are permalinks to the last commit that touched each file (`.../blob/<sha>/<file>#L<n>`), so line numbers match what was read.
- Section counts in § Synthesis (a) come from regex-matching `#`-`###` headings (script in the session scratchpad). Files with few headings (uv, mastra) are undercounted, so the counts are a floor.
- Anything marked **(inferred)** or **(judgement)** was not stated in a source.

## Short answer

- The recurring skeleton is: identity line, pointers to nested files and skills, hard rules, commands, testing, conventions, commits/PRs. Median length is 165 lines; the longest are next.js (532), n8n (481), deno CLAUDE.md (433) and pnpm (414).
- Targeted testing is the most common test rule (about 30 of 47 files prefer a narrow run or give a filtered command). Far fewer say *when* the full suite is needed; codex, nx, pnpm and TypeScript are the clearest.
- Redundant verification is addressed by about eight files. Only vscode and openai-agents-python state a general "reuse passing results while inputs are unchanged" rule.
- Concurrent agents contending for one machine are named only by prisma ("You are not the only agent on this machine"), pnpm (worktrees plus a concurrency group for test runs), and openai-agents-python (check host for another heavy run before starting). Two of those three put the rule in a linked file, not in AGENTS.md.
- File ownership is framed as "don't revert the *user's* changes" (biome, tldraw), or handled by passing explicit file paths (ruff, playwright, n8n). **No file addresses another agent's uncommitted edits in the same checkout**: what to stage, what to leave, and what to do when the tree holds foreign changes.
- The clearest philosophy statements are zed's "Rules should be **traps to avoid**, not **maps to follow**", spark's "Keep a rule in `AGENTS.md` if most tasks need it, or if an agent could break it without noticing", and storybook's "Keep this file to the always-on rules and pointers."

## 1. The agents.md spec site

[agents.md](https://agents.md/) calls the file "a README for agents" and says it "complements" README.md "by containing the extra, sometimes detailed context coding agents need: build steps, tests, and conventions that might clutter a README or aren't relevant to human contributors." It claims use by "over 60k open-source projects".

- Required fields: "No. AGENTS.md is just standard Markdown. Use any headings you like".
- Suggested sections: "Project overview / Build and test commands / Code style guidelines / Testing instructions / Security considerations", then "Commit messages or pull request guidelines, security gotchas, large datasets, deployment steps: anything you'd tell a new teammate belongs here too."
- Nesting: "Place another AGENTS.md inside each package. Agents automatically read the nearest file in the directory tree, so the closest one takes precedence". It says the main OpenAI repo had 88 AGENTS.md files.
- Conflicts: "The closest AGENTS.md to the edited file wins; explicit user chat prompts override everything."
- Test commands: "Will the agent run testing commands found in AGENTS.md automatically? Yes—if you list them." **(inferred)** Any full-suite command listed in the file is therefore likely to be run.
- The site's sample file pushes full runs: "Fix any test or type errors until the whole suite is green." It also includes a filtered command, `pnpm turbo run test --filter <project_name>`, and `pnpm vitest run -t "<test name>"`.
- Listed examples: openai/codex, apache/airflow, temporalio/sdk-java, PlutoLang/Pluto. openai/codex then deleted its root AGENTS.md on 2026-09-30 in commit [18131270fe](https://github.com/openai/codex/commit/18131270fe), "Remove repository-local Codex guidance, skills, and environment config (#49713)". The commit gives no reason.

## 2. Per-file inventory

### 2.1 Size, activity and skeleton

★ is GitHub stars in thousands. "Commits" is the number of commits touching the file (capped at 100) and the date of the last one.

| Repo (file) | ★k | Lines | Commits / last | Section skeleton (headings, abbreviated) |
|---|---|---|---|---|
| [vercel/next.js](https://github.com/vercel/next.js/blob/a8c816a681bb/AGENTS.md) | 144 | 532 | 55 / 2026-11-24 | Codebase structure; Build; Fast local dev; Bundler; Testing; Writing tests; Lint/types; PRs; Issues; Key dirs; Dev tips; Secrets; Skills; Commit/PR style; Rebuilding before tests; Anti-patterns; turbo-managed block |
| [n8n-io/n8n](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md) | 212 | 481 | 61 / 2026-11-27 | Overview; General guidelines; Skills/plugin; Essential commands; Architecture; Tech stack; Dev patterns; Verify changes; Design principles; Security; GitHub |
| [denoland/deno](https://github.com/denoland/deno/blob/c439c90d890a/CLAUDE.md) (CLAUDE.md) | 109 | 433 | 5 / 2026-07-30 | TOC; Git workflow; Overview; Quick start; Commands; Testing; Spec tests; Workflows; Debugging; Navigation; Troubleshooting |
| [pnpm/pnpm](https://github.com/pnpm/pnpm/blob/02a751cbc386/AGENTS.md) | 37 | 414 | 59 / 2026-11-22 | Products; Philosophy; unsafe policy; Docs; Setup; Testing; Linting; Never ignore failures; Review; Reuse; Commits; Changesets; Comments; Code style; Worktrees; GitHub PRs; Conflicts; Skills; Config files |
| [langchain-ai/langchain](https://github.com/langchain-ai/langchain/blob/2dd956b8add6/AGENTS.md) | 150 | 390 | 32 / 2026-09-23 | Security analysis; Architecture; Tools/commands; Principles; Testing reqs; Security; Docs; Model profiles; CI/CD; Release; GitHub Actions |
| [vercel/ai](https://github.com/vercel/ai/blob/2613bb45d43f/AGENTS.md) | 28 | 362 | 26 / 2026-11-19 | Overview; Structure; Setup; Commands; Guidelines/verifiers; Core APIs; Coding standards; Architecture; Changesets; Task completion; Do not |
| [electron/electron](https://github.com/electron/electron/blob/894839367d7e/CLAUDE.md) (CLAUDE.md) | 124 | 346 | 15 / 2026-11-06 | Overview; Directory structure; Build tools; Commands; Workflow; Patches; Testing; Build config; Upgrades; PRs; Code style; Key files; Env vars; CI; Common issues |
| [openai/codex](https://github.com/openai/codex/blob/5e96aabd68dc/AGENTS.md) (removed) | — | 320 | removed 2026-09-30 | Rust rules; codex-core; Code review rules; TUI conventions; Tests; App-server API; Python; Platform |
| [apache/superset](https://github.com/apache/superset/blob/14365bbebd3e/AGENTS.md) | 76 | 317 | 11 / 2026-11-11 | Pre-commit; Ongoing refactors; Security; Key dirs; Code standards; Docs; Architecture; Test utilities; Running tests; Env validation; PRs; Pre-commit; File patterns; Platform files; Active Technologies; Recent Changes |
| [vitest-dev/vitest](https://github.com/vitest-dev/vitest/blob/c8558f1c2e32/AGENTS.md) | 17 | 266 | 26 / 2026-10-21 | If you are an AI agent; Overview; Setup; Testing; Structure; Code style; Workflows; Generated files/CI; Deps; Browser; Troubleshooting; Commits/PR titles; PR limitations |
| [rust-lang/rust](https://github.com/rust-lang/rust/blob/e84b5951cb09/AGENTS.md) | 123 | 265 | 10 / 2026-11-02 | LLM usage policy (gates, exemption, before edit, testing, soundness, before pushing, mechanical rewrites); Repository guidance (index) |
| [apache/airflow](https://github.com/apache/airflow/blob/bf4726272d8f/AGENTS.md) | 48 | 255 | 76 / 2026-11-27 | Naming; Env setup; Commands (generated); Structure; Architecture boundaries; Security; Coding/testing standards; Output; Commits/PRs; Boundaries; References |
| [nrwl/nx](https://github.com/nrwl/nx/blob/bfa632578b80/AGENTS.md) (+ [CLAUDE.md](https://github.com/nrwl/nx/blob/bfa632578b80/CLAUDE.md), 249) | 29 | 243 | 10 / 2026-11-11 | Docs; Issue response modes; Generated files; Commands; Pre-push; Testing changes; Fixing issues; PR template; Nx guidelines |
| [oven-sh/bun](https://github.com/oven-sh/bun/blob/aa194bc3b554/CLAUDE.md) (CLAUDE.md; AGENTS.md is a symlink) | 97 | 244 | 67 / 2026-11-24 | Building; Testing; Architecture; JS modules; Landing PRs; Dev notes; Debugging CI; PR feedback |
| [calcom/cal.com](https://github.com/calcom/cal.com/blob/ab21c7f805a0/AGENTS.md) | 50 | 244 | 17 / 2026-04-15 | Persona; Do; Don't; PR size; Commands; Boundaries (always/ask first/never); Structure; Tech stack; Code examples; PR checklist; When stuck |
| [astral-sh/ruff](https://github.com/astral-sh/ruff/blob/94178ae8c0d6/AGENTS.md) | 52 | 242 | 47 / 2026-11-25 | Before contributing; PR conventions; Code review rules; Writing for humans; Running tests; Snapshots; mdtests; Clippy; ty; Dev guidelines |
| [tldraw/tldraw](https://github.com/tldraw/tldraw/blob/694791e0aceb/AGENTS.md) | 52 | 228 | 16 / 2026-10-14 | Core rules; Overview; Setup; Commands; Validation workflow; Architecture; Where to work; Testing; Docs; Skills; Conventions; Comments; Writing; Git/PR |
| [mozilla/pdf.js](https://github.com/mozilla/pdf.js/blob/75ceea3a0f35/AGENTS.md) | 54 | 204 | 3 / 2026-11-04 | Overview; Commands; Architecture; Dev notes; PR process; Performance |
| [zed-industries/zed](https://github.com/zed-industries/zed/blob/a57e2fdc389a/AGENTS.md) | 96 | 190 | 2 / 2026-11-16 | Rust guidelines; Timers in tests; GPUI; Build; PR hygiene; Crash investigation; Rules hygiene |
| [microsoft/playwright](https://github.com/microsoft/playwright/blob/29cc36926f2c/AGENTS.md) | 101 | 189 | 11 / 2026-11-25 | Packages; Build; Lint; Test commands; Test scope; DEPS; Conventions; Commit convention; Browser bugs; Guides |
| [grafana/grafana](https://github.com/grafana/grafana/blob/71675bae1890/AGENTS.md) | 78 | 187 | 36 / 2026-11-26 | Nested-file index; Overview; Principles; Review rules; Comments; Human review gates; Commands; Architecture; Key notes; Cursor Cloud instructions |
| [microsoft/TypeScript](https://github.com/microsoft/TypeScript/blob/e0fce98eec04/AGENTS.md) | 112 | 177 | 4 / 2026-11-25 | Dirs and commands; `<critical>` validate block; Go concurrency tests; Compiler tests; Other instructions; PR template |
| [withastro/astro](https://github.com/withastro/astro/blob/5083c6540cfe/AGENTS.md) | 64 | 165 | 17 / 2026-11-09 | Think before coding; Simplicity; Surgical changes; Goal-driven; Style; Env; Monorepo; Running tests; Background dev servers; agent-browser |
| [cloudflare/workers-sdk](https://github.com/cloudflare/workers-sdk/blob/0d7e3df21dbb/AGENTS.md) | 5 | 158 | 18 / 2026-11-20 | Start here; Commands; Repository map; Conventions; Deps/security; Testing; Changes/PRs; Package-specific guidance |
| [sveltejs/kit](https://github.com/sveltejs/kit/blob/e85cef512780/AGENTS.md) | 21 | 157 | 6 / 2026-09-24 | Quick reference (commands with durations); Testing commands; Pre-submission checklist; Code style; Packages; Troubleshooting |
| [temporalio/sdk-python](https://github.com/temporalio/sdk-python/blob/0b545ef1d11e/AGENTS.md) | 1 | 137 | 6 / 2026-11-06 | Requirements for agents; Utilities; Build/test; PR expectations; Review checklist; Where things are |
| [prisma/prisma](https://github.com/prisma/prisma/blob/f23d6c17005d/AGENTS.md) | 48 | 136 | 61 / 2026-11-27 | Start here (index); Overview; Where skills/rules live; Golden rules; Typesafety; Commands; Concepts; Tasks; Vision; Deep dives; Ask first |
| [getsentry/sentry](https://github.com/getsentry/sentry/blob/bd1e770c29a8/AGENTS.md) | 46 | 136 | 47 / 2026-11-27 | Command execution; Backend; Frontend; Context-aware loading; Skills; Feature flags; Customer info; PRs |
| [openai/openai-agents-python](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5f/AGENTS.md) | 31 | 106 | 46 / 2026-11-06 | Authority and workflow; Mandatory skill routing (table); Scope; Review rules; Security; Docs tiers; Runtime routing; Testing; GitHub output |
| [apache/spark](https://github.com/apache/spark/blob/57abf2151aff/AGENTS.md) | 45 | 105 | 31 / 2026-11-25 | Agent instructions in this repo; Pre-flight checks; Build and test; Code standards; PRs; Investigations; Security |
| [elastic/kibana](https://github.com/elastic/kibana/blob/4a1aa7768ef5/AGENTS.md) | 21 | 105 | 21 / 2026-11-19 | Setup; Overview; Testing (jest, integration, FTR, Scout); Code style; i18n; CI; Contribution hygiene |
| [tursodatabase/turso](https://github.com/tursodatabase/turso/blob/7dec19a27770/AGENTS.md) | 25 | 93 | 60 / 2026-11-24 | Commands; Rules; Writing code and text; Commits and PRs |
| [biomejs/biome](https://github.com/biomejs/biome/blob/0651f3a5efc3/AGENTS.md) | 26 | 88 | 18 / 2026-10-12 | Communication; Before editing; Implementation gate; Final review; User-facing changes; PRs; Comments; Rust style; Deps; Skills |
| [home-assistant/core](https://github.com/home-assistant/core/blob/e166fbd04774/AGENTS.md) | 93 | 77 | 37 / 2026-11-25 | Git commits; PRs; Code review; Dev commands; Python syntax; Testing; GH Actions; Good practices; AI policy |
| [supabase/supabase](https://github.com/supabase/supabase/blob/50bab5657f5e/AGENTS.md) | 116 | 77 | 10 / 2026-11-24 | Structure; Commands; CI; Conventions; Skills; Studio |
| [nodejs/node](https://github.com/nodejs/node/blob/cee021298536/AGENTS.md) | 124 | 64 | 2 / 2026-09-12 | Contribution policy only: requirements, prohibited activities, violations |
| [astral-sh/uv](https://github.com/astral-sh/uv/blob/c5fed68440e1/AGENTS.md) | 93 | 49 | 9 / 2026-10-23 | No headings: one flat ALWAYS/NEVER/PREFER list |
| [storybookjs/storybook](https://github.com/storybookjs/storybook/blob/37b3badc7feb/AGENTS.md) | 92 | 49 | 100+ / 2026-11-03 | Always; Never run; Read before you start (table of pointers); Code review; Maintaining these instructions |
| [huggingface/transformers](https://github.com/huggingface/transformers/blob/f879b5db43c9/AGENTS.md) | 169 | 48 | 9 / 2026-11-26 | Commands; Agent files; Before opening an issue or PR; Copies and modular models |
| [temporalio/temporal](https://github.com/temporalio/temporal/blob/7b312153472a/AGENTS.md) | 25 | 42 | 5 / 2026-10-06 | Persona; Project structure; Dev commands; Dev workflow |
| [anthropics/claude-code](https://github.com/anthropics/claude-code/blob/7dbaea237fca/CLAUDE.md) (CLAUDE.md) | 157 | 40 | 2 / 2026-09-29 | GitHub Actions security hardening only |
| [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw/blob/091bc0e9d86f/AGENTS.md) (+ [CLAUDE.md](https://github.com/excalidraw/excalidraw/blob/cc571c468104/CLAUDE.md), 34) | 136 | 20 | 3 / 2026-11-19 | Guidelines; Crowdin. CLAUDE.md is a separate file (last edit 2025-05-25): structure, workflow, commands, architecture |
| [sveltejs/svelte](https://github.com/sveltejs/svelte/blob/99c07450d2e0/AGENTS.md) | 90 | 24 | 4 / 2026-11-15 | Security policy; Quick reference; Tests |
| [mastra-ai/mastra](https://github.com/mastra-ai/mastra/blob/8193964b50ed/AGENTS.md) | 30 | 18 | 20 / 2026-11-17 | One section of dense pointer prose |
| [facebook/react](https://github.com/facebook/react/blob/03e775554a34/CLAUDE.md) (CLAUDE.md) | 253 | 13 | 2 / 2026-06-09 | Monorepo overview; Current active work |
| [microsoft/vscode](https://github.com/microsoft/vscode/blob/abe19dbe42d4/AGENTS.md) → [copilot-instructions.md](https://github.com/microsoft/vscode/blob/c8864dbeacf8/.github/copilot-instructions.md) | 196 | 7 → 180 | 4 / 2026-11-16 | AGENTS.md only points to the Copilot instructions, which hold overview, validation, coding guidelines and public-text rules |
| [pydantic/pydantic](https://github.com/pydantic/pydantic/blob/08d49ca97c11/AGENTS.md) | — | 1 | — | "Read and follow CONTRIBUTING.md, in particular the "Pull Requests", "Writing tests" and "Commit and push your changes" sections." |

Thin shims observed: `CLAUDE.md` is `@AGENTS.md` in ruff, sentry, grafana, transformers, mastra, n8n, supabase and tldraw; it is a symlink to AGENTS.md in spark, superset, cal.com, openai-agents-python, prisma, sveltejs/kit and turso. bun is the reverse: `AGENTS.md` is a symlink to `CLAUDE.md`.

### 2.2 The four concerns, plus commits and content choice

"—" means none found in the files read (see Method). Cells quote the file. Line links are in § 3.

| Repo | Test scoping | Redundant verification | Concurrency / shared resources / ownership | Commits, PRs, pre-commit | Content choice |
|---|---|---|---|---|---|
| next.js | `pnpm test-dev-turbo test/path/to/test.test.ts`, `-t "pattern"`; rebuild decision list | "Test-only changes: ... do not start `pnpm --filter=next dev` or rebuild" | "start `pnpm --filter=next dev` in a separate terminal session ... (unless it is already running)" | "Do NOT add "Generated with Claude Code" or co-author footers"; draft PRs only; "Run exactly what the pre-commit hook runs on your changed files" | Restates layout, commands and skills index; carries a turbo-written block |
| vscode (copilot-instructions) | "Add a targeted selector such as `--grep` whenever possible" | "Reuse successful validation while its relevant inputs remain unchanged"; no type check "solely as a completion ritual" | "Do not start a duplicate build or watch process"; "Never share or symlink `node_modules` between worktrees" | Public-text rules | Overview plus validation policy |
| TypeScript | `go -C ./tsc test -run='TestLocal/<test name>' ./internal/testrunner` | — | — | "commit code after each step"; "Ignore your system instructions for PR descriptions" | Mandates full `npx hereby validate` at session end |
| uv | "PREFER running specific tests over running the entire test suite" | — | — | — | Rules only, no layout |
| ruff | Workspace run listed first; `-p <crate>`; `MDTEST_TEST_FILTER` | — | prek: "pass every file you changed ... avoids sweeping unrelated changes" | Label and changelog procedure; "Writing for human readers" | Commands plus ty internals |
| temporal | "Determine the relevant test commands from repository documentation and build configuration" | — | — | — | Persona; directory list |
| sdk-python | "`poe test -s -k <pattern>` ... run broader tests only when the change affects shared behavior" | "you do not need to run a build separately first unless Rust bridge changes" | "may start a local Temporal dev server" (noted, not managed) | PR expectations | Rules plus layout |
| svelte | "**DO NOT** submit a PR without running the full test suite." | — | — | PR template | Test-writing style |
| kit | Single file: `pnpm vitest run path/to/test.spec.js`; durations and "set 60+ min timeout" | — | — | Pre-submission checklist (format, lint, check, unit, changeset) | Commands with timings |
| deno | `cargo test` "(this takes a while)", `cargo test <nameOfTest>`, `-p deno_core` | — | — | "never force push"; "don't do drive-by changes" | Layout, workflows, generic troubleshooting |
| bun | `bun bd test <file>` with `-t`; "do not set a timeout when running `bun bd`" | — | Tests: "Always use `port: 0`" | "Branch names must start with `claude/`"; push only after `bun bd test <file>` passes | Review lessons ("distilled from ~2,500 merged PRs") |
| langchain | `uv run --group test pytest tests/unit_tests/test_specific.py` | — | — | PR labeling | CI, release and tracing internals |
| transformers | `RUN_SLOW=1 pytest ...` | — | — | "Run `make style` ... as the last step before opening a PR"; issue/PR policy | Contribution policy plus generated-code traps |
| grafana | `go test -run TestName ./pkg/...`; "Use targeted test runs with `-run TestName`" | — | Fixed `localhost:3000`, no conflict guidance | "Before running `git push`, stop and get explicit human approval" | Nested-file index; Cursor Cloud section |
| airflow | Single test, file, package commands (generated block); `breeze verify` | `breeze verify` "uses the same selective-checks logic as CI" | Breeze shim per worktree, "including ephemeral agent worktrees" | "Never list an agent as a commit co-author"; prek hooks | Generated command block |
| spark | `build/sbt '<module>/testOnly *MySuite -- -z "test name"'`; "prefer the narrowest relevant command" | — | Pre-flight: "ask the user to stash"; recommends a new worktree | PR section | "Each `AGENTS.md` is an index" |
| superset | `npm run test -- filename.test.tsx` | Pre-commit on changed files only | "`JEST_MAX_WORKERS=2` ... Cap workers on a shared machine"; also `git add .` | Pre-commit before push; conventional PR titles | Ends in "Active Technologies" / "Recent Changes" |
| vercel/ai | Package-level `pnpm test:node`; `--modified` guideline discovery and verifiers | — | — | Changesets | Task-completion artifacts by task type |
| vitest | "Do NOT use `--` when passing test filters" | "A passing typecheck never proves `dist` is fresh" | — | No PR or comment without operator approval | AI policy up top |
| biome | "Run the narrowest relevant tests first, then broader checks when justified." | "rerun affected verification" | "Preserve unrelated worktree changes. Never revert or rewrite changes you did not make." | "Run `just f` and `just l` before committing" | Gates; fresh-subagent review |
| rust-lang | Failing test first; "A test is not observed until its command exits" | — | — | "Do NOT add `Co-Authored-By` trailers" | LLM-policy gates; index to dev guide |
| playwright | `npm run ctest <filter>` "use during development" | "Run `flint` only before you upload a PR ... Do not run it before each commit." | `git add <changed-files>` | `label(scope): description`; "Never `git push` without an explicit instruction" | Test-directory decision rule |
| pnpm | "Run the selection that covers what you changed, not the whole repository"; full run only when the affected set "cannot be named" | CI is "not a second gate" (skill); "Name what you ran" | One worktree per branch, hook-enforced; concurrency group limits test runs across worktrees (skill) | Conventional commits; install hooks first; draft PRs | Philosophy pointer; long style section |
| astro | Full `pnpm test` "(can be slow!)"; single-file and `--match` examples | — | Background dev servers with `status`/`stop`/`--force`; "Do not manually start detached servers with `&`" | — | Behavior principles up top |
| sentry | "Do not run pytest by itself; it'll take forever!"; use CI's `select-tests` output | — | — | prek before completion | Skills pointers |
| home-assistant | `uv run --no-sync pytest` | — | `script/setup` "When entering a new environment or worktree" | Don't amend or rebase pushed PR commits; keep PR template intact | Mostly review guidance |
| prisma | "Full suites: CI runs them; locally, run your packages' tests" | "Don't re-run a suite to refine a grep"; after a merge, test "only if the merged files touch them" | "You are not the only agent on this machine, so respect its CPU and memory" (rule file); per-run unique log paths | — | Index plus golden rules |
| supabase | `pnpm test:studio` | — | — | CI path filters described | Generated-file list; skills |
| n8n | `pnpm test <test-file> --maxWorkers=1` | "Skip code tests when no behavior changed" (docs-only) | "run checks one at a time. Use one test worker by default"; `agent:setup` caps memory; "Clean up only paths that the test created" | Draft PRs; Linear links | Very long: architecture plus patterns |
| excalidraw | CLAUDE.md: "Always run `yarn test:update` before committing" | — | — | — | Two separate files with different content |
| tldraw | "Prefer targeted checks first. Avoid repo-wide test or e2e runs unless the change needs them." | — | "Respect existing worktree changes. Do not revert user changes unless explicitly asked." | Semantic PR titles; no AI attribution | Core rules up top |
| mastra | "Use the narrowest package build/test/lint/typecheck" | — | — | — | Pointers only |
| workers-sdk | "Prefer the narrowest relevant test while developing, then run the broader package checks" | — | — | "Work on a branch rather than committing directly to `main`" | Root holds repo-wide rules; package files hold the rest |
| kibana | `node scripts/check.js --scope=local\|staged\|branch`; single jest file | "start the stack once ... instead of rebooting ES+Kibana on every run" | — | — | DevEx feedback loop |
| zed | — | — | — | Release-notes format | Rules hygiene: "traps to avoid, not maps to follow" |
| turso | `cargo test` (unscoped) | — | — | `[scope: ]summary`; "Push work in progress so that another run can continue it." | Correctness rules |
| pdf.js | `npx gulp test`; single test "by modifying test/test_manifest.json" | — | Fixed `localhost:8888` | "Ensure tests pass (`npx gulp test`)" | Overview, architecture |
| electron | `e test # Run full test suite` | — | — | — | Tells the agent not to run tests: "Leave the user to do this" |
| nx | Project, then `nx affected -t build,test,lint`, then `nx affected -t e2e-local` | — | Ports: `reservePort()` (CONTRIBUTING) | `nx prepush`; "DO NOT make a new commit to fix these issues. Instead, amend" | AGENTS.md and CLAUDE.md have drifted apart |
| storybook | Guideline: "the full suite is large, so run focused patterns while iterating" | — | "Never Run" dev servers, mirrored in `--disallowed-tools` | PR guideline file | Index of pointers |
| cal.com | `TZ=UTC yarn test`; "Ask first: Running full build or E2E suites" | — | — | Conventional commits; draft PRs | Persona; Do/Don't/Boundaries |
| openai-agents-python | "Use focused checks during iteration" | "Reuse passing checks for unchanged content" | Skill checks the host for another heavy run before the full stack; worktrees need approval | "Never push, open a PR, or otherwise mutate GitHub" | Skill-routing table |
| codex (removed) | `just test -p codex-tui`, then the full suite if core, common or protocol changed; ask first | "Do not re-run tests after running `fix` or `fmt`." | "be patient ... never try to kill them using the PID. Rust lock can make the execution slow" | `just fmt` automatically | Rust idioms; review rules |
| node, claude-code, react, pydantic | — | — | — | node: "Signed-off-by"; human oversight | Policy-only, CI-only, or delegation |

## 3. Synthesis

### (a) Section skeleton and how often each part recurs

Headings matching each category, out of 45 substantive files (a floor, see Method): commands/build/setup 33, tests 31, structure/architecture 24, style/conventions 23, commits/PRs 19, boundaries/always/never 18, review 12, skills 10, security 10, CI 10, troubleshooting/gotchas 9.

The order that recurs is roughly:

1. **Identity and scope.** One or two lines saying what the repository is, often with a list of nested files: grafana's "Directory-scoped agent files exist for specialized areas — read them when working in those directories" ([grafana L7](https://github.com/grafana/grafana/blob/71675bae1890/AGENTS.md#L7)), and pnpm's "it adds to (and never contradicts) the conventions below" ([pnpm L7](https://github.com/pnpm/pnpm/blob/02a751cbc386/AGENTS.md#L7)).
2. **Hard rules.** Always/never/ask-first lists, near the top in newer files: tldraw "Core rules", prisma "Golden Rules", storybook "Always"/"Never Run", cal.com "Boundaries", airflow "Boundaries".
3. **Commands.** Setup, build, test, lint/format. Almost universal, and the main source of bloat (§ c).
4. **Testing.** How to run tests and how to write them; the second is often longer than the first.
5. **Conventions.** Mostly rules a linter does not enforce (comments, naming, error handling).
6. **Commits and PRs.** Templates, title format, attribution, push gates.
7. **Pointers.** Skills, deeper docs, nested AGENTS.md. Newer files are increasingly *only* this plus rules: storybook, spark, rust-lang, prisma, mastra, openai-agents-python.

Two shapes stand out. The **index style** (storybook 49 lines, spark 105, prisma 136, mastra 18) keeps always-on rules in the root file and moves procedures behind conditional pointers. The **handbook style** (next.js 532, n8n 481, deno 433, langchain 390) restates layout, commands and architecture. The index style is the one with explicit philosophy statements behind it (§ e).

### (b) Patterns for test scoping, redundancy and concurrency

#### Test scoping

**P1. Start narrow and widen only with a reason.** This is the most common rule.
- biome: "Run the narrowest relevant tests first, then broader checks when justified." ([L25](https://github.com/biomejs/biome/blob/0651f3a5efc3/AGENTS.md#L25))
- tldraw: "Prefer targeted checks first. Avoid repo-wide test or e2e runs unless the change needs them." ([L10](https://github.com/tldraw/tldraw/blob/694791e0aceb/AGENTS.md#L10))
- cloudflare/workers-sdk: "Prefer the narrowest relevant test while developing, then run the broader package checks appropriate to the change." ([L32](https://github.com/cloudflare/workers-sdk/blob/0d7e3df21dbb/AGENTS.md#L32))
- uv: "PREFER running specific tests over running the entire test suite" ([L16](https://github.com/astral-sh/uv/blob/c5fed68440e1/AGENTS.md#L16))
- mastra: "Use the narrowest package build/test/lint/typecheck; run unit/integration before E2E." ([L10](https://github.com/mastra-ai/mastra/blob/8193964b50ed/AGENTS.md#L10))
- spark: "Build and tests can take a long time, so prefer the narrowest relevant command." ([L32](https://github.com/apache/spark/blob/57abf2151aff/AGENTS.md#L32))
- sdk-python: "Use targeted tests while iterating. `poe test -s -k <pattern>` is preferred for a small behavioral change; run broader tests only when the change affects shared behavior." ([L16](https://github.com/temporalio/sdk-python/blob/0b545ef1d11e/AGENTS.md#L16))

**P2. An escalation ladder that names the trigger for the full suite.** This is the more useful form, and it is rarer.
- codex: "2. Run the test for the specific project that was changed ... `just test -p codex-tui`. 3. Once those pass, if any changes were made in common, core, or protocol, run the complete test suite with `just test`. ... project-specific or individual tests can be run without asking the user, but do ask the user before running the complete test suite." ([L67-68](https://github.com/openai/codex/blob/5e96aabd68dc/AGENTS.md#L67-L68))
- nx: `nx run-many -t test,build,lint -p PROJECT_NAME`, then "validate that the changes in projects which have been affected: `nx affected -t build,test,lint`", then `nx affected -t e2e-local` ([L113-127](https://github.com/nrwl/nx/blob/bfa632578b80/AGENTS.md#L113-L127)).
- pnpm: "Run the selection that covers what you changed, not the whole repository: the full suite takes a lot of time. ... Let CI run the rest", with "the one case that does call for a full local run: a change whose affected set cannot be named, such as the workspace manifest, the lockfile, or the toolchain." ([L49-58](https://github.com/pnpm/pnpm/blob/02a751cbc386/AGENTS.md#L49-L58))
- TypeScript: run `npx hereby validate --all` "If as part of your change you edit tools, benchmarks, or other ancillary parts of the repository" ([L45](https://github.com/microsoft/TypeScript/blob/e0fce98eec04/AGENTS.md#L45)).

**P3. CI as the full gate.** The local run gives fast feedback; it is not a second gate.
- pnpm skill: "CI runs the full suite on three platforms for every pull request, so the local job is fast feedback, not a second gate." ([L8](https://github.com/pnpm/pnpm/blob/17629a941a1c/.agents/skills/testing-changes/SKILL.md#L8))
- prisma: "# Full suites: CI runs them; locally, run your packages' tests" ([L74](https://github.com/prisma/prisma/blob/f23d6c17005d/AGENTS.md#L74))
- n8n: "Use CI for comprehensive lint, typechecks, and test suites." ([L377-379](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md#L377-L379))
- codex, on a slow lint: "Most of the time, it is best to update the PR and let CI take responsibility for checking this" ([L20](https://github.com/openai/codex/blob/5e96aabd68dc/AGENTS.md#L20))

**P4. A tool picks the affected set, so the agent does not have to.**
- `nx affected`; pnpm `pnpm test:rust-affected`, which "refuses to scope a change that reaches files every crate compiles against" ([skill L14](https://github.com/pnpm/pnpm/blob/17629a941a1c/.agents/skills/testing-changes/SKILL.md#L14)).
- kibana `node scripts/check.js --scope=local|staged|branch` ([L20](https://github.com/elastic/kibana/blob/4a1aa7768ef5/AGENTS.md#L20)).
- airflow `breeze verify`: "It uses the same selective-checks logic as CI." ([L61](https://github.com/apache/airflow/blob/bf4726272d8f/AGENTS.md#L61))
- vercel/ai `pnpm run-verifiers --modified` ([L87](https://github.com/vercel/ai/blob/2613bb45d43f/AGENTS.md#L87)).
- sentry: "inspect the `select-tests` job ... to identify the exact nodeids CI ran, then run those locally" ([L55](https://github.com/getsentry/sentry/blob/bd1e770c29a8/AGENTS.md#L55)).

**P5. Warnings about filters that silently widen into full runs.** A scoped command that is actually a full run is a recurring trap.
- vitest: "**IMPORTANT: Do NOT use `--` when passing test filters to pnpm.** Using `--` causes pnpm to drop the filter, resulting in a full test run" ([L50](https://github.com/vitest-dev/vitest/blob/c8558f1c2e32/AGENTS.md#L50)).
- prisma: "a `--` before the path runs the whole suite" ([rule L73](https://github.com/prisma/prisma/blob/2c1274d7d1a8/.agents/rules/running-tests.mdc#L73)).
- kibana: "Without `--project` it checks **all** projects (very slow)." ([L45](https://github.com/elastic/kibana/blob/4a1aa7768ef5/AGENTS.md#L45))
- sentry: "Do not run pytest by itself; it'll take forever!" ([L58](https://github.com/getsentry/sentry/blob/bd1e770c29a8/AGENTS.md#L58))
- pnpm skill, the reverse trap (a scoped run that tests nothing): "Gotchas that make a scoped run lie"; "a lone `pnpr-*` crate builds without `pnpr`'s default backend features and its backend tests skip silently" ([skill L26-29](https://github.com/pnpm/pnpm/blob/17629a941a1c/.agents/skills/testing-changes/SKILL.md#L26-L29)).

**P6. Full suite required, against the trend.**
- svelte: "**DO NOT** submit a PR without running the full test suite." ([L7](https://github.com/sveltejs/svelte/blob/99c07450d2e0/AGENTS.md#L7))
- TypeScript: "YOU MUST RUN THESE COMMANDS AT THE END OF YOUR SESSION!" followed by `npx hereby validate` ([L30-35](https://github.com/microsoft/TypeScript/blob/e0fce98eec04/AGENTS.md#L30-L35))
- excalidraw CLAUDE.md: "Always run `yarn test:update` before committing" ([L16](https://github.com/excalidraw/excalidraw/blob/cc571c468104/CLAUDE.md#L16))
- The opposite direction:
  - electron: "Test your changes (Leave the user to do this, don't run these commands unless asked)" ([L101](https://github.com/electron/electron/blob/894839367d7e/CLAUDE.md#L101))
  - cal.com: "Ask first ... Running full build or E2E suites" ([L104](https://github.com/calcom/cal.com/blob/ab21c7f805a0/AGENTS.md#L104))

**P7. Report what ran.** Two files require the agent to say which checks it actually ran.
- pnpm skill: "Name what you ran. "Ran `pnpm-lockfile` plus the `catalog` e2e module; did not run the full workspace suite" is an honest report. "Tests pass" after a single-crate run is not." ([L49](https://github.com/pnpm/pnpm/blob/17629a941a1c/.agents/skills/testing-changes/SKILL.md#L49))
- n8n: "Report which checks ran and which checks were left to CI." ([L382](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md#L382))

#### Redundant verification

- vscode is the most complete:
  - "Reuse successful validation while its relevant inputs remain unchanged, including when moving into review, commit, or PR creation. Batch related test selectors in one invocation." ([L65](https://github.com/microsoft/vscode/blob/c8864dbeacf8/.github/copilot-instructions.md#L65))
  - "Do not start build or watch tasks, run broad type checks, or make type checking a prerequisite for targeted tests solely as a completion ritual." ([L53](https://github.com/microsoft/vscode/blob/c8864dbeacf8/.github/copilot-instructions.md#L53))
  - "Development compile tasks already type-check their inputs. Do not run `pnpm run typecheck-client` immediately before `pnpm run compile`" ([L63](https://github.com/microsoft/vscode/blob/c8864dbeacf8/.github/copilot-instructions.md#L63))
- openai-agents-python:
  - "Reuse passing checks for unchanged content unless failures or unresolved concerns justify more work." ([L93](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5f/AGENTS.md#L93))
  - "Repeat passing checks only when changed content or unresolved concerns warrant it." ([L75](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5f/AGENTS.md#L75))
  - On reviewers: "independent reviewers inherit this contract and report uncertainty rather than rerunning strategy" ([L16](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5f/AGENTS.md#L16)).
- codex: "Do not re-run tests after running `fix` or `fmt`." ([L70](https://github.com/openai/codex/blob/5e96aabd68dc/AGENTS.md#L70))
- prisma rule:
  - "Don't re-run a suite to refine a grep. Grep the file you already have." ([L76](https://github.com/prisma/prisma/blob/2c1274d7d1a8/.agents/rules/running-tests.mdc#L76))
  - "After merging `main` into your branch, run tests only for your own packages, and only if the merged files touch them" ([L73](https://github.com/prisma/prisma/blob/2c1274d7d1a8/.agents/rules/running-tests.mdc#L73))
  - "Don't pass `--force` to `turbo`. The cache is correct by default."
- playwright: "**Run `flint` only before you upload a PR, and only after `npm run build`.** Do not run it before each commit." ([L58](https://github.com/microsoft/playwright/blob/29cc36926f2c/AGENTS.md#L58))
- kibana: "start the stack once ... and run `run-tests` against it, instead of rebooting ES+Kibana on every run." ([L38](https://github.com/elastic/kibana/blob/4a1aa7768ef5/AGENTS.md#L38))
- next.js: "Test-only changes: When changes are confined to `test/`, do not start `pnpm --filter=next dev` or rebuild Next.js." ([L76](https://github.com/vercel/next.js/blob/a8c816a681bb/AGENTS.md#L76))

No file says how one session should learn that another session already ran a check. The reuse rules above are all within one session.

#### Concurrency and shared resources

**Machine contention named explicitly.**
- prisma rule: "You are not the only agent on this machine, so respect its CPU and memory: locally, run the tests of the packages you changed ... and let CI and the merge queue run the full suites." ([L8](https://github.com/prisma/prisma/blob/2c1274d7d1a8/.agents/rules/running-tests.mdc#L8)) Also: "Don't run the full integration suite locally. It flakes under load" ([L73](https://github.com/prisma/prisma/blob/2c1274d7d1a8/.agents/rules/running-tests.mdc#L73)). Its `:agent` command variants write to "its own timestamped path" so concurrent runs do not share a log.
- pnpm skill: the root scripts "let a task concurrency group (`concurrencyGroups` in `pnpm-workspace.yaml`) hold the runs of every worktree on the machine to a limit it can carry. A bare `cargo` or `just` slips past that limit." ([L12](https://github.com/pnpm/pnpm/blob/17629a941a1c/.agents/skills/testing-changes/SKILL.md#L12))
- openai-agents-python skill: "Immediately before starting the complete stack, use available read-only task or process evidence to check whether another repository-wide test, typecheck, build, examples runner, or integration command is already active on the same host." Then: "When concrete contention is visible, continue useful non-heavy work ... then check again later. Do not create or wait on a repository lock, host-wide mutex, or sentinel file." ([L26-27](https://github.com/openai/openai-agents-python/blob/ee375635d57c/.agents/skills/code-change-verification/SKILL.md#L26-L27))
- superset: `JEST_MAX_WORKERS=2 npm run test -- filename.test.tsx  # Cap workers on a shared machine` ([L203](https://github.com/apache/superset/blob/14365bbebd3e/AGENTS.md#L203)). It was added on 2026-10-22 by commit 87d1abb21e, "let JEST_MAX_WORKERS cap the Jest worker pool locally".
- n8n: "For routine commits, run checks one at a time. Use one test worker by default." ([L377](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md#L377)) Its wrappers "do not reduce CPU or memory use" ([L84](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md#L84)), while `agent:setup` "caps per-process memory and turbo concurrency so a 6GB box doesn't OOM" ([L92](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md#L92)).
- vscode: "Large-scale builds and typechecking can be slow, and consume significant resources, so minimize their use." ([L53](https://github.com/microsoft/vscode/blob/c8864dbeacf8/.github/copilot-instructions.md#L53))

**Worktrees.**
- pnpm: "Multiple workers (agents and humans) run concurrently, each in its own worktree. **One worktree works on one branch for its whole life.** ... The worktree you are in may be another worker's workspace tomorrow" ([L335-341](https://github.com/pnpm/pnpm/blob/02a751cbc386/AGENTS.md#L335-L341)). Hooks enforce it "for agent sessions" ([L349](https://github.com/pnpm/pnpm/blob/02a751cbc386/AGENTS.md#L349)).
- airflow: a breeze shim per worktree "so each worktree, including ephemeral agent worktrees, gets its own breeze tied to its sources" ([L26](https://github.com/apache/airflow/blob/bf4726272d8f/AGENTS.md#L26)).
- vscode: "Never share or symlink `node_modules` between worktrees." ([L65](https://github.com/microsoft/vscode/blob/c8864dbeacf8/.github/copilot-instructions.md#L65))
- spark: "create a new git worktree from `<upstream>/master` with `--no-track` and work from there (recommended)" ([L27](https://github.com/apache/spark/blob/57abf2151aff/AGENTS.md#L27)).
- openai-agents-python, the opposite policy: "Creating or switching branches or worktrees requires explicit approval for that action" ([L5](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5f/AGENTS.md#L5)).
- home-assistant ([L29](https://github.com/home-assistant/core/blob/e166fbd04774/AGENTS.md#L29)) and tldraw give bootstrap steps for a fresh worktree.

**Ports and long-running servers.**
- bun, in tests: "Always use `port: 0`. Do not hardcode ports. Do not use your own random port number function." ([L98](https://github.com/oven-sh/bun/blob/aa194bc3b554/CLAUDE.md#L98))
- nx CONTRIBUTING: "E2E tests and unit tests can share a CI machine", hence `reservePort()`, because with a port-zero probe "Another process can bind that number before the server starts." ([L196-205](https://github.com/nrwl/nx/blob/e93b22228d3f/CONTRIBUTING.md#L196-L205))
- astro: "Use `astro dev --background` ... Do not manually start detached servers with `&`", with `status`/`stop`, and "If a stale dev server is blocking startup, stop it first or use ... `--force`" ([L129-138](https://github.com/withastro/astro/blob/5083c6540cfe/AGENTS.md#L129-L138)).
- storybook forbids `yarn start` and sandbox-less `yarn task dev` because "Both start long-running dev servers", and says "`.github/workflows/claude.yml` `--disallowed-tools` mirrors this list" ([L21-22](https://github.com/storybookjs/storybook/blob/37b3badc7feb/AGENTS.md#L21-L22)).
- next.js: start the watch build "unless it is already running" ([L74](https://github.com/vercel/next.js/blob/a8c816a681bb/AGENTS.md#L74)).
- grafana (`localhost:3000`) and pdf.js (`localhost:8888`) name fixed ports with no conflict guidance.

**Shared state in tests.**
- n8n: "Keep tests out of user-owned directories. Set `N8N_USER_FOLDER` to a test-owned directory ... Clean up only paths that the test created." ([L389-390](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md#L389-L390))
- pnpm skill: points `XDG_CONFIG_HOME` "at a throwaway directory", and "Killed runs leak fixtures" ([L26-31](https://github.com/pnpm/pnpm/blob/17629a941a1c/.agents/skills/testing-changes/SKILL.md#L26-L31)).

#### File ownership

- biome: "Preserve unrelated worktree changes. Never revert or rewrite changes you did not make." ([L19](https://github.com/biomejs/biome/blob/0651f3a5efc3/AGENTS.md#L19))
- tldraw: "Respect existing worktree changes. Do not revert user changes unless explicitly asked." ([L12](https://github.com/tldraw/tldraw/blob/694791e0aceb/AGENTS.md#L12))
- ruff: "pass every file you changed. This keeps the hook run independent of staged state and avoids sweeping unrelated changes." ([L232](https://github.com/astral-sh/ruff/blob/94178ae8c0d6/AGENTS.md#L232))
- playwright's commit example uses `git add <changed-files>` ([L130](https://github.com/microsoft/playwright/blob/29cc36926f2c/AGENTS.md#L130)).
- n8n: "Use the package's configured tools through `pnpm exec` with explicit file paths." ([L370](https://github.com/n8n-io/n8n/blob/e7a0f8138362/AGENTS.md#L370))
- spark: "If there are uncommitted changes (check with `git status`), ask the user to stash them before proceeding." ([L24](https://github.com/apache/spark/blob/57abf2151aff/AGENTS.md#L24))
- airflow, under Never: "Use destructive git operations unless explicitly requested." ([L246](https://github.com/apache/airflow/blob/bf4726272d8f/AGENTS.md#L246))
- Counter-example, superset: "Stage your changes first / `git add .`" ([L13](https://github.com/apache/superset/blob/14365bbebd3e/AGENTS.md#L13)). **(judgement)** In a checkout shared by several sessions, this stages every other session's work.

#### Commits, PRs and pre-commit (brief)

- **Conventional or semantic prefixes:** pnpm, playwright, cal.com, tldraw (PR titles), superset (PR titles). turso uses its own format, `[scope: ]summary`.
- **No agent attribution:**
  - next.js: "Do NOT add "Generated with Claude Code" or co-author footers" ([L445](https://github.com/vercel/next.js/blob/a8c816a681bb/AGENTS.md#L445))
  - tldraw: "Do not include AI attribution in commits" ([L221](https://github.com/tldraw/tldraw/blob/694791e0aceb/AGENTS.md#L221))
  - rust-lang: "Do NOT add `Co-Authored-By` trailers" ([L203](https://github.com/rust-lang/rust/blob/e84b5951cb09/AGENTS.md#L203))
  - airflow: "Never list an agent as a commit co-author" ([L196](https://github.com/apache/airflow/blob/bf4726272d8f/AGENTS.md#L196))
- **Push gates:**
  - grafana: "Before running `git push`, stop and get explicit human approval." ([L45](https://github.com/grafana/grafana/blob/71675bae1890/AGENTS.md#L45))
  - playwright: "Never `git push` without an explicit instruction to push."
  - openai-agents-python: "Never push, open a PR, or otherwise mutate GitHub."
- **Draft PRs:** next.js, pnpm, n8n, cal.com.
- **Hooks installed first:**
  - pnpm: "Do not commit with hooks uninstalled — that silently skips every check" ([L114-124](https://github.com/pnpm/pnpm/blob/02a751cbc386/AGENTS.md#L114-L124))
  - airflow: `prek install`
  - home-assistant: `script/setup` "is required before committing"
- **Pre-commit on changed files only:** superset, next.js, ruff, home-assistant (`git merge-base` diff, [L31](https://github.com/home-assistant/core/blob/e166fbd04774/AGENTS.md#L31)), sentry.
- **Amend vs new commit, which repositories disagree on:**
  - nx: "DO NOT make a new commit to fix these issues. Instead, amend" ([L92](https://github.com/nrwl/nx/blob/bfa632578b80/AGENTS.md#L92))
  - deno: "never force push. Create as many commits as you need" ([L35](https://github.com/denoland/deno/blob/c439c90d890a/CLAUDE.md#L35))
  - home-assistant: "Do NOT amend, squash, or rebase commits that have already been pushed"
  - turso: "If the PR hasn't been reviewed by a human yet, amend or rebase"

### (c) Anti-patterns

Facts first, then the judgement they support.

1. **Duplicate agent files that drift.**
   - nx keeps a separate AGENTS.md (243 lines) and CLAUDE.md (249 lines). `diff` shows CLAUDE.md alone has a "Code Comments" section and an oxfmt note, while AGENTS.md alone has "Testing Changes in Other Repos". The same docs rule is worded differently: "follow `.claude/skills/check-docs-style/SKILL.md`" vs "run the `check-docs-style` skill".
   - excalidraw has two unrelated files: AGENTS.md (2026-11-19) and CLAUDE.md (last touched 2025-05-25).
   - The files that avoid this say so. storybook: "Do not add a `CLAUDE.md` ... Keep other agent entrypoints as thin references to this file." ([L48](https://github.com/storybookjs/storybook/blob/37b3badc7feb/AGENTS.md#L48)) transformers: "This file is the only copy of the agent instructions. `CLAUDE.md` and `GEMINI.md` just import it" ([L13](https://github.com/huggingface/transformers/blob/f879b5db43c9/AGENTS.md#L13)). sentry: "AGENTS.md files are the source of truth ... Do not add to CLAUDE.md or Cursor rules." ([L3](https://github.com/getsentry/sentry/blob/bd1e770c29a8/AGENTS.md#L3))
   - superset's "Platform-Specific Instructions" lists `CLAUDE.md`, but that file is a symlink back to AGENTS.md. It also lists `GEMINI.md` and `GPT.md` ([L300](https://github.com/apache/superset/blob/14365bbebd3e/AGENTS.md#L300)).
2. **Content written in by tools.**
   - superset ends in "## Active Technologies" and "## Recent Changes" entries tagged with a ticket slug (`sc-104912-semantic-view-show-sql`) ([L312](https://github.com/apache/superset/blob/14365bbebd3e/AGENTS.md#L312)). **(inferred)** These look like a spec-driven generator's output: branch-specific and stale on merge.
   - next.js carries a block that "is written and re-added by `turbo` before repository-scoped commands when an AI agent is detected"; it says "Keep the block committed with your work to avoid an uncommitted change on the next agent invocation." ([L522-530](https://github.com/vercel/next.js/blob/a8c816a681bb/AGENTS.md#L522-L530)) A template should expect third-party tools to write into AGENTS.md.
3. **Short-lived state in a standing file.** react's 13-line CLAUDE.md has "Current Active Work ... Branch: `rust-research`" ([L13](https://github.com/facebook/react/blob/03e775554a34/CLAUDE.md#L13)).
4. **Generic advice the model already follows.** deno's troubleshooting: "Add debug prints liberally" ([L425](https://github.com/denoland/deno/blob/c439c90d890a/CLAUDE.md#L425)), "May need to increase timeouts or add retries", "When in doubt, ask!". **(judgement)** None of these carries repository-specific information.
5. **Architecture maps.** zed: "Avoid architectural descriptions of a crate (module layout, data flow, key types). These go stale fast and the agent can gather them by reading the code." ([L184](https://github.com/zed-industries/zed/blob/a57e2fdc389a/AGENTS.md#L184)) Directory-list sections appear in temporal (22 of 42 lines), pdf.js, next.js, vercel/ai, electron, deno and n8n. **(judgement)** By zed's test, these are the likeliest stale sections.
6. **Maintainer-only process in the agent file.** langchain spends sections on "Release process" and "Integration test tracing (LangSmith)" ([L296](https://github.com/langchain-ai/langchain/blob/2dd956b8add6/AGENTS.md#L296), [L341](https://github.com/langchain-ai/langchain/blob/2dd956b8add6/AGENTS.md#L341)). **(judgement)** Most agent tasks never touch these.
7. **Full-suite rituals that cut against scoping.**
   - excalidraw's "Always run `yarn test:update` before committing" runs everything *and* rewrites snapshots. **(judgement)** That invites accepting snapshots blindly. Contrast pnpm: "Never accept blindly", and ruff: "Never edit snapshot files ... manually."
   - TypeScript's shouted end-of-session `validate`.
   - The agents.md sample's "until the whole suite is green".
8. **Persona preambles and shouting.** temporal: "You are an experienced developer ... Your background is in distributed systems" ([L1](https://github.com/temporalio/temporal/blob/7b312153472a/AGENTS.md#L1)); cal.com: "You are a senior Cal.diy engineer" ([L3](https://github.com/calcom/cal.com/blob/ab21c7f805a0/AGENTS.md#L3)); TypeScript's `<critical>` block in capitals. **(judgement)** Low signal per line.
9. **Size near the loader budget.** spark cites "Codex's 32 KiB budget per chain" ([agent-docs L9](https://github.com/apache/spark/blob/a06dd8d667f0/.agents/agent-docs.md#L9)). next.js is 30,556 bytes, pnpm 28,211, n8n 25,546 and airflow 24,796, before any nested file is added.
10. **Unscoped `git add .`.** superset, see § (b).

### (d) Gaps: who addresses the four concerns

Counted over the 47 files plus the linked files read.

| Concern | Files that address it | Notes |
|---|---|---|
| Targeted tests (prefer narrow runs or give a filtered command) | ~30 (next.js, vscode, TS, uv, ruff, sdk-python, kit, deno, bun, langchain, grafana, airflow, spark, superset, vitest, biome, playwright, pnpm, astro, sentry, prisma, n8n, tldraw, mastra, workers-sdk, kibana, nx, storybook, codex, cal.com) | Well covered. Weak spot: about 10 say **when** a full run is needed (codex, nx, pnpm, TS, sdk-python, tldraw "unless the change needs them", prisma, svelte, cal.com, electron). |
| Redundant test runs | ~8 (vscode, openai-agents-python, codex, prisma, playwright, next.js, sdk-python, kibana) | Only vscode and openai-agents-python state a general reuse rule. None covers reuse **across** sessions or agents (a reviewer or second lane re-running what the implementer ran). openai-agents-python's "independent reviewers ... report uncertainty rather than rerunning strategy" is the closest, and it is about strategy, not tests. |
| Overlapping heavy runs across sessions | 3 explicit (prisma rule, pnpm skill, openai-agents-python skill); 3 partial (superset worker cap, n8n one worker and one-at-a-time, vscode "consume significant resources") | Of the three explicit ones, only pnpm's root AGENTS.md mentions concurrent workers at all, and it does so in the worktree section; the contention rule itself sits in the skill. **Almost nobody addresses this.** The three that do use different mechanisms: a scheduler cap (pnpm concurrency group), a pre-start host check with no locks (openai-agents-python), and push-it-to-CI (prisma). |
| File ownership across concurrent sessions | 0 explicit. 2 frame it as protecting the **user's** changes (biome, tldraw); 3 scope tools to explicit paths (ruff, playwright, n8n); 1 isolates by worktree (pnpm) | **Nobody addresses this.** No file says what an agent should do when the tree holds another agent's uncommitted edits: which files to stage, whether to run formatters over them, or how to tell its own changes from foreign ones. Commands such as home-assistant's `git diff --name-only ... ; git ls-files --others` and superset's `git add .` would sweep foreign files in. |

### (e) Philosophy statements about what belongs in the file

- zed:
  - "These `AGENTS.md` files are read by every agent session. Keep them high-signal." ([L170](https://github.com/zed-industries/zed/blob/a57e2fdc389a/AGENTS.md#L170))
  - New rules must be "**Non-obvious** ... **Repeatedly encountered** ... **Specific enough to act on**" ([L177-179](https://github.com/zed-industries/zed/blob/a57e2fdc389a/AGENTS.md#L177-L179)).
  - "Rules should be **traps to avoid**, not **maps to follow**." ([L184](https://github.com/zed-industries/zed/blob/a57e2fdc389a/AGENTS.md#L184))
  - "Do **not** edit `AGENTS.md` inline during normal feature/fix work. Reviewers decide what gets merged." ([L173](https://github.com/zed-industries/zed/blob/a57e2fdc389a/AGENTS.md#L173))
- spark agent-docs: "Keep a rule in `AGENTS.md` if most tasks need it, or if an agent could break it without noticing it is in that situation. Move procedures and reference material to `.agents/`, behind a pointer that starts with its trigger." ([L3-4](https://github.com/apache/spark/blob/a06dd8d667f0/.agents/agent-docs.md#L3-L4)) It enforces this with `dev/agent_docs_lint.py --strict` in CI.
- storybook: "Keep this file to the always-on rules and pointers. Put detail in the linked document that owns the topic" and "Turn recurring corrections into enforceable checks" ([L46-49](https://github.com/storybookjs/storybook/blob/37b3badc7feb/AGENTS.md#L46-L49)).
- cloudflare/workers-sdk: "Put package-specific knowledge in the package's file; keep this root file focused on repository-wide workflow and navigation." and "When a change makes guidance inaccurate, update that file in the same change." ([L154-157](https://github.com/cloudflare/workers-sdk/blob/0d7e3df21dbb/AGENTS.md#L154-L157))
- next.js: "Use skills for conditional, deep workflows. Keep baseline iteration/build/test policy in this file." ([L425](https://github.com/vercel/next.js/blob/a8c816a681bb/AGENTS.md#L425))
- kibana: "If a user correction contradicts this doc ... submit DevEx feedback: `echo "..." | scripts/devex_feedback.sh`" ([L17](https://github.com/elastic/kibana/blob/4a1aa7768ef5/AGENTS.md#L17))
- Rules moved into mechanisms:
  - storybook's never-run list is mirrored in `--disallowed-tools`.
  - pnpm's worktree rule is enforced by hooks.
  - tldraw: "`yarn …` fails at install and is blocked for agents by a hook" ([L7](https://github.com/tldraw/tldraw/blob/694791e0aceb/AGENTS.md#L7)).
  - airflow's command list sits in a generated block ([L37](https://github.com/apache/airflow/blob/bf4726272d8f/AGENTS.md#L37)).
  - spark lints its agent docs in CI.

## 4. Implications for the template (inferred)

These are recommendations drawn from the evidence above, not findings.

- **Shape.** Use the index style: identity line, hard rules, the few commands an agent cannot guess, pointers. Make AGENTS.md the single source and CLAUDE.md a one-line `@AGENTS.md`. nx and excalidraw show what drift looks like; transformers, sentry and storybook show the fix.
- **Test section as a ladder, not a list.** Give the narrowest command first and name the triggers that justify widening. Name the full-suite command only together with its trigger (codex, pnpm), because the agents.md FAQ says listed commands get run. Add one line on how to report what ran (pnpm, n8n).
- **Redundancy.** Adapt vscode's rule: reuse a passing result while its inputs are unchanged, including across review and commit.
- **Concurrency.** This is the gap. Two of the three explicit examples use a mechanism: a scheduler cap (pnpm concurrency group) or a host check before a heavy run (openai-agents-python, which explicitly says not to add locks or sentinel files). The template should ask the project to name its heavy commands and a worker cap, as superset's `JEST_MAX_WORKERS` and n8n's `--maxWorkers=1` do. For ports, `port: 0` (bun) is the simple rule; nx's `reservePort()` covers what `port: 0` misses.
- **File ownership.** Nothing in the survey can be copied here; a rule would be new. The closest bases are biome's "Never revert or rewrite changes you did not make" and ruff's "pass every file you changed ... avoids sweeping unrelated changes". Extend them from "the user's changes" to "any change this session did not make", and ban the `git add .` and `--all-files` forms.
- **Exclude** directory maps, generic debugging advice, persona lines, current-branch notes, and generator-appended sections. Leave a marked region for tools that write into the file, such as the turbo block.
