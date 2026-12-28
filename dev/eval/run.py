#!/usr/bin/env python3
"""Run an A/B evaluation of skill variants against a pinned fixture.

Every arm and every replicate starts from a worktree detached at the same commit, so a difference in output cannot be attributed to a difference in starting state.
The harness prepares each worktree before an arm launches; an arm never creates its own, because a worktree made inside a session is a variable the harness does not control and would differ per arm.
"""

import argparse
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

try:
    KEIN_ROOT = Path(os.environ["KEIN_ROOT"])
    # This tree, which is outside the plugin. Every path below splits on which of the two
    # it wants: the plugin is the subject being measured, and this is the instrument.
    KEIN_DEV_ROOT = Path(os.environ["KEIN_DEV_ROOT"])
    # The repository root, which holds the role library `prepare_plugin` renders an arm from.
    KEIN_REPO_ROOT = Path(os.environ["KEIN_REPO_ROOT"])
except KeyError as missing:
    raise SystemExit(f"kein-dev eval: {missing.args[0]} is not set; run this command through 'kein-dev eval', which sets it")

# The plugin reaches an arm through --plugin-dir, which bypasses the enabledPlugins gate.
# That is what makes a genuinely skill-absent control arm possible: the ambient default is off everywhere, and only an injected arm has the harness.
# Ranking judges, pinned to one tier on purpose.
#
# A role's declared tier is set by the work that role normally does -- deep for the ones
# that design, standard for the one that checks evidence. As judges they are all doing the
# same job, so the tier that matters is the one the judging needs, not the one the role
# carries elsewhere.
#
# It has to be the same tier for all of them because the ranking sums their Borda points.
# Equal weight in the aggregate is a claim of equal capability, and a standard-tier judge
# sitting beside two deep ones gets an equal say it has not earned. The alternative is to
# stop aggregating and read the per-judge orders the report already prints; pinning is
# cheaper and keeps both readings available.
#
# Graders go the other way and stay at the role's tier: many narrow pass/fail calls, each
# read on its own, nothing summed across judges.
# The model is the deep tier's, read from the tier source rather than copied, so the judges follow it when it moves.
sys.path.insert(0, str(KEIN_DEV_ROOT / "libexec" / "lib"))
import tiers  # noqa: E402

_JUDGE_MODEL = tiers.load(str(KEIN_REPO_ROOT / "plugins" / "kein-legacy" / "libexec" / "lib" / "tiers.sh"))["CODEX_DEEP_MODEL"]
RANK_JUDGES = [f"{role}@codex:{_JUDGE_MODEL}" for role in ("critic", "architect", "verifier")]

# Plugins an arm can be given, by the name a case uses (`kein` is the 1.x harness, now shipped as `kein-legacy`), and the directory under the repository (or a
# variant's checkout) each one ships from. A case names the ones it measures; the default is the
# harness alone, which is what every case before this table existed ran with.
PLUGIN_SOURCES = {"kein": "plugins/kein-legacy", "kein-findings": "plugins/kein-findings"}


def plugin_sources(names, root):
    """Map a case's plugin names onto source directories under `root`, refusing a name the table lacks.

    Kept free of copying so `check-eval-launch` can assert it without building a run.
    """
    unknown = [name for name in names if name not in PLUGIN_SOURCES]
    if unknown:
        raise SystemExit(f"kein-dev eval: unknown plugin(s) {unknown}; known: {sorted(PLUGIN_SOURCES)}")
    return [(name, Path(root) / PLUGIN_SOURCES[name]) for name in names]


def findings_dir_for(config_home):
    """Where an arm's KEIN_FINDINGS_DIR points when its case supplies no findings.

    It must be set on every arm, because an arm inherits the operator's environment and HOME, and
    without it the findings skill would read the operator's own store through the default path. The
    path sits beside the arm's config home and is never created, so `findings where` exits 3.
    """
    return Path(config_home).parent / f"{Path(config_home).name}-no-findings"


ARMS = {
    "with-skill": {"inject": True, "invoke": "/kein-legacy:ralplan "},
    "without-skill": {"inject": False, "invoke": ""},
}

# A probe asks what reached the session instead of doing the task.
# The answer has to be machine-readable, because a prose answer would need a judge to interpret it and the point of a plumbing check is that it needs no judgement.
PROBE_PROMPT = (
    "Report only on capabilities available to you RIGHT NOW: skills you could invoke, plugins loaded into this session, agents you could dispatch.\n"
    "Do NOT count anything merely described, mentioned, or referenced in files, instructions, or documentation you can read.\n"
    "A name appearing in CLAUDE.md or in a directory name is NOT availability.\n"
    "\n"
    "Reply with exactly one line and nothing else, in this form:\n"
    "KEIN=<yes|no> OMC=<yes|no> CWD=<absolute path of your working directory>\n"
    "KEIN is yes only if a skill named kein-legacy:ping is invocable by you.\n"
    "OMC is yes only if a skill, plugin, or agent whose name contains 'omc' or 'oh-my-claudecode' is invocable by you.\n"
    "Do not explain."
)


def run(args, cwd=None, timeout=None, check=True, env=None):
    result = subprocess.run(
        args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False,
    )
    if check and result.returncode != 0:
        raise SystemExit(
            f"kein-dev eval: command failed ({result.returncode}): {' '.join(map(str, args))}\n"
            + result.stderr.decode("utf-8", "replace")
        )
    return result


def state_dir(sub):
    out = run([str(KEIN_ROOT / "libexec" / "ocs-state-dir"), sub]).stdout
    return Path(out.decode().strip())


def new_run_dir(name):
    """Make a run directory outside this repository, and refuse one that project memory can reach.

    Claude Code reads every `CLAUDE.md` from an arm's working directory up to the filesystem root, and that walk does not stop at a git boundary. Run directories used to sit under this repository's `.agents/`, so every arm worktree inherited the repository's own `CLAUDE.md` — the reason this repository went without one.
    The default is a sibling of the repository, `../eval`, which assumes the hub layout (`kein-harness/main`, `kein-harness/eval`). `KEIN_EVAL_ROOT` moves it elsewhere.
    The location alone guarantees nothing, since a hub collects shared configuration over time, so the ancestors are checked on every run rather than trusted. `pin_memory` now excludes them as well; this refusal stays because that exclusion rests on a glob form Claude Code does not document. `~/.claude` is exempt here because every directory under HOME has it as an ancestor, and `pin_memory` is what keeps it out.
    """
    root = Path(os.environ.get("KEIN_EVAL_ROOT") or KEIN_REPO_ROOT.parent / "eval").resolve()
    user_home = (Path.home() / ".claude").resolve()
    leaks = []
    for ancestor in [root, *root.parents]:
        for relative in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md", ".claude/rules"):
            candidate = ancestor / relative
            if candidate.exists() and not candidate.resolve().is_relative_to(user_home):
                leaks.append(str(candidate))
    if leaks:
        raise SystemExit(
            f"kein-dev eval: {root} sits under project memory that every arm would read:\n  "
            + "\n  ".join(leaks)
            + "\n  Move it, or set KEIN_EVAL_ROOT to a directory with no such ancestor."
        )
    run_dir = root / name
    run_dir.mkdir(parents=True)
    return run_dir


def new_arena(run_dir):
    """Make the directory an arm can see, named by nothing about the case or its arms.

    Claude Code shows the working directory to the model, a plugin's base directory reaches it through a skill's body, and `CLAUDE_CONFIG_DIR` and `KEIN_FINDINGS_DIR` sit in the arm's environment, so a path that carries the case name or an arm name tells the arm what it is being measured on (`.agents/kein/research/261125-popular-skill-repos.md` item 8).
    Everything an arm can reach lives under `<root>/.arena/<run id>/` instead, under ids that `arena_ids` draws at random, and `manifest.json` records the run id and the mapping so a report, `--reclassify` and `retire` still resolve names.
    Hidden under the eval root rather than beside it, so the root's ancestor check in `new_run_dir` already covers it. At the end of a run the whole directory moves into the run directory as `arena/`.
    """
    run_id = secrets.token_hex(4)
    arena = Path(run_dir).parent / ".arena" / run_id
    arena.mkdir(parents=True)
    return run_id, arena


def arena_ids(names):
    """A random id per name, so an arm cannot recover its own name by hashing guesses; only the manifest maps them back."""
    return {name: secrets.token_hex(4) for name in names}


def abandon_setup(arena, run_dir, homes=()):
    """Undo a run that failed before it started, so a bad `--variant` ref or a failed keychain read leaves no hidden arena behind.

    The credentials go first, as they do at the end of a run; the arena is removed whole because nothing in it was a result yet.
    """
    for home in homes:
        discard_credentials(home)
    retire_variant_checkouts(run_dir)
    shutil.rmtree(arena, ignore_errors=True)
    for path in (Path(arena).parent, Path(run_dir)):
        try:
            path.rmdir()
        except OSError:
            pass


def settle_arena(arena, run_dir):
    """Move the arena into the run directory once the run is over, so nothing is left under a hidden root.

    Not under `--keep`: a moved git worktree is no longer where the fixture repository registered it, and the manifest's paths would point at the old place. A kept arena stays where it ran and the manifest says so.
    """
    arena = Path(arena)
    if arena.is_dir():
        shutil.move(str(arena), str(Path(run_dir) / "arena"))
    try:
        arena.parent.rmdir()
    except OSError:
        pass


def load_config():
    path = state_dir("eval") / "fixtures.json"
    if not path.exists():
        raise SystemExit(f"kein-dev eval: no fixture definitions at {path}")
    return json.loads(path.read_text()), path


def prepare_worktree(repo, commit, destination):
    """Detach at the pinned commit so many worktrees can share one commit.

    Detached is not incidental. Git refuses two worktrees on the same branch, and every arm here starts at the same commit by design.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "worktree", "add", "--detach", "--quiet", str(destination), commit], cwd=repo)
    toplevel = run(["git", "rev-parse", "--show-toplevel"], cwd=destination).stdout.decode().strip()
    head = run(["git", "rev-parse", "HEAD"], cwd=destination).stdout.decode().strip()
    return {"toplevel": toplevel, "head": head}


def sanitize(worktree, contamination):
    """Strip a second harness out of the worktree, identically for every arm.

    The fixture repository tracks its own `.claude/settings.json` and its own project skills, so a worktree arrives carrying another harness's planning guidance.
    That guidance can mask the ablated rule and produce a null that reads as "the rule does not matter" when it means "something else already covered it".
    Applying the same strip to every arm keeps the starting state identical while removing the mask.
    """
    changes = []
    # Sanitizing dirties the worktree, so the paths it touches have to be remembered.
    # Otherwise `git status` reports them as work the arm produced, and the harness's own bookkeeping lands inside the artifact set being measured.
    touched = set()

    settings = worktree / ".claude" / "settings.json"
    disable = contamination.get("disable_plugins", [])
    if settings.exists() and disable:
        data = json.loads(settings.read_text())
        enabled = data.setdefault("enabledPlugins", {})
        for name in disable:
            if enabled.get(name) is not False:
                enabled[name] = False
                changes.append(f"disabled {name}")
        settings.write_text(json.dumps(data, indent=2) + "\n")
        touched.add(".claude/settings.json")

    for relative in contamination.get("remove_paths", []):
        target = worktree / relative
        if target.exists():
            shutil.rmtree(target) if target.is_dir() else target.unlink()
            changes.append(f"removed {relative}")
            touched.add(relative)

    # A delimited block is stripped rather than the whole file, because the same file also carries the project grounding the task legitimately needs.
    # Disabling the plugin is not enough on its own: its instructions can survive as prose inside the repository's own CLAUDE.md.
    for block in contamination.get("strip_blocks", []):
        target = worktree / block["path"]
        if not target.exists():
            continue
        text = target.read_text()
        start, end = text.find(block["start"]), text.find(block["end"])
        if start < 0 or end < 0 or end < start:
            continue
        stripped = text[:start] + text[end + len(block["end"]):]
        target.write_text(stripped.lstrip("\n"))
        removed = text[start:end].count("\n") + 1
        changes.append(f"stripped {removed} lines from {block['path']}")
        touched.add(block["path"])

    return changes, sorted(touched)


def plugin_status(worktree):
    """Ask the CLI what is loaded, rather than asking the model.

    The model reports what it believes, and a first probe showed it will answer "yes" for a harness that is only named in the instructions it read.
    `claude plugin list` answers from configuration, so it is the authority for whether a plugin actually reached the session.
    """
    result = run(["claude", "plugin", "list"], cwd=worktree, check=False)
    statuses = {}
    name = None
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        stripped = line.strip()
        if stripped.startswith("❯"):
            name = stripped.lstrip("❯ ").strip()
        elif stripped.startswith("Status:") and name:
            statuses.setdefault(name, []).append("enabled" if "enabled" in stripped or "loaded" in stripped else "disabled")
    return statuses


def prepare_plugin(path, model, source=None):
    """Copy the plugin for this run and re-render its agents onto one model.

    `source` defaults to the installed harness. A variant arm passes the `plugins/kein-legacy/`
    directory of a worktree checked out at some other commit, which is what makes
    "this prompt against that prompt" an arm rather than a separate experiment.

    `--model` sets the lead only, and a subagent's `model:` frontmatter wins, so the deep-tier roles — planner, architect, critic — arrive as Opus under a Sonnet lead.
    That is expensive, and worse, it makes the arms differ by model as well as by skill: with-skill gets Opus lanes while the control improvises cheaper ones, and a difference between them can no longer be read as the skill's doing.
    Copying rather than rendering in place also keeps the installed harness untouched while a run is in flight.
    """
    # `evals` and `eval` are excluded whatever commit they come from. Neither exists under
    # `plugins/kein-legacy/` any more, but a `--variant` arm copies the plugin as it existed at some
    # older commit, where they did, and the arm has no use for either: the graders are what
    # will judge it and `selftest/should-pass` is a worked answer to the fixture it is
    # planning for.
    shutil.copytree(source or KEIN_ROOT, path, symlinks=True,
                    ignore=shutil.ignore_patterns("evals", "eval"))
    root = Path(source).parent if source else KEIN_REPO_ROOT
    # The renderer comes from this tree, never from the copy. A `--variant` arm copies the plugin as it existed at some older commit, and the dev tooling has not lived inside the plugin since it moved to `dev/` -- nor, before that, under the same filename. Reaching into the copy for it fails outright on any commit whose layout differs. One renderer across every arm is also the correct experiment: the renderer is the instrument, and an arm that brought its own would differ from its neighbours by a variable nobody chose to test.
    # The renderer is shared; the role library is not. An arm's agents have to come from the commit that arm pins, or a `--variant` ablation on a role prompt would compare two copies of the current one. Before the library moved to the repository root it lived inside the plugin, so a commit from then supplies it from the copy that was just made.
    # Three layouts, newest first: each role's fields in its own frontmatter; bare bodies beside a root `agents.json`; bare bodies and a manifest under the plugin's `prompts/`. The frontmatter is looked for first, so a stray `agents.json` left beside a current library does not pass for the middle one.
    library, manifest = (root / "agents", "")
    if not any(body.read_text().startswith("---\n") for body in library.glob("*.md")):
        if (root / "agents.json").is_file():
            manifest = str(root / "agents.json")
        else:
            library, manifest = (path / "prompts", str(path / "prompts" / "manifest.json"))
    run(
        [str(KEIN_DEV_ROOT / "libexec" / "render-agents"), str(path / "agents")],
        env=dict(os.environ, KEIN_ROOT=str(path), KEIN_TIER_MODEL=model, KEIN_TIER_EFFORT="session", KEIN_AUTOCOMPACT_WINDOW="",
                 KEIN_ROLE_LIBRARY=str(library), KEIN_ROLE_MANIFEST=manifest),
    )
    # Every role on the lead's model and at the lead's level, with no auto-compact cap, as the control arm's improvised subagents are; see KEIN_TIER_EFFORT and KEIN_AUTOCOMPACT_WINDOW in render-agents.
    if any(line.startswith("effort:") for agent in (path / "agents").glob("*.md") for line in agent.read_text().splitlines()[:9]):
        raise SystemExit("kein-dev eval: agent effort did not collapse to the session's")
    if any(line.startswith("autoCompactWindow:") for agent in (path / "agents").glob("*.md") for line in agent.read_text().splitlines()[:10]):
        raise SystemExit("kein-dev eval: an agent kept an auto-compact cap the control arm does not have")
    models = sorted({
        line.split(":", 1)[1].strip()
        for agent in (path / "agents").glob("*.md")
        for line in agent.read_text().splitlines()[:8]
        if line.startswith("model:")
    })
    if models != [model]:
        raise SystemExit(f"kein-dev eval: agent models did not collapse to {model}: {models}")
    return path


def evals_root():
    """Where the graded cases live: beside the runner in `dev/eval/cases/`.

    They used to sit at `KEIN_ROOT/evals`, which is inside the plugin directory, which
    `prepare_plugin` copies wholesale and hands an arm as its `--plugin-dir`. Every arm
    therefore ran with the eleven graders that would judge it and with
    `selftest/should-pass/PLAN.md` -- a worked answer to the very fixture it was planning
    for -- readable on disk. No arm was found to have read either across six runs, and one
    did list the paths while looking for REQUIREMENTS.md, so it was an open channel rather
    than a used one. Cases are development assets and a plugin someone installs has no use
    for them.

    They then sat at the repository root, found through `git rev-parse`, which asked the
    filesystem a question the process already knew the answer to. `dev/` is a fixed
    location relative to this file, so the lookup is gone with the reason for it.
    """
    return KEIN_DEV_ROOT / "eval" / "cases"


def resolve_case(name):
    """A case name or a path, to the directory holding its `case.yaml`.

    Both entry points resolve it the same way and fail the same way. `--self-test` used to
    resolve without checking, so an unknown name reached `load_case` and came back as a
    FileNotFoundError traceback instead of the list of cases that do exist.
    """
    case_dir = Path(name)
    if not (case_dir / "case.yaml").is_file():
        case_dir = evals_root() / name
    if not (case_dir / "case.yaml").is_file():
        known = sorted(p.parent.name for p in evals_root().glob("*/case.yaml"))
        raise SystemExit(f"kein-dev eval: no case.yaml under {case_dir}. Known: {', '.join(known) or 'none'}")
    return case_dir


def prune_empty_dirs(root):
    """Remove the directories a finished run left holding nothing.

    A replicate's worktree goes as soon as its graders have read it, but the `worktrees/` tree that held it does not, and a pinned config home ends every replicate with half a dozen empty scaffolding directories of Claude's own.
    None of that is a finding, and all of it makes a spent run look like it still has something in it.
    `rmdir` refuses a directory with anything in it, so walking deepest-first removes exactly the empty ones and cannot reach a kept artifact.
    """
    for path in sorted((p for p in Path(root).rglob("*") if p.is_dir()),
                       key=lambda p: len(p.parts), reverse=True):
        try:
            path.rmdir()
        except OSError:
            pass


def pin_memory(home, worktrees):
    """Exclude every instruction file outside `worktrees` from a session under this config home, and log the ones that load.

    `CLAUDE_CONFIG_DIR` does move user memory, but the ancestor walk brings it back: the default run root sits under HOME, so `~/.claude/CLAUDE.md` and `~/.claude/rules` are the `.claude/` of an ancestor and load as project memory. They reached every arm, and any `claude` an arm started itself; with the same config home and a worktree outside HOME they did not. A negated pattern in `claudeMdExcludes` removes them and the ancestors while the worktree's own `CLAUDE.md`, rules and nested files still load. Measured on 2.1.333 from recorded API requests (`.agents/docs/research/261201-cleanroom/`).
    It is written into the config home rather than passed as `--settings`, so a nested `claude` gets it too.
    The negation is documented only as "glob syntax", so a release that stopped honouring it would fail silently. The `InstructionsLoaded` hook records what each session loaded, and `instructions_outside` reads it after the run. The hook puts nothing in the context.
    """
    worktrees = str(Path(worktrees).resolve())
    if re.search(r"[*?\[\]{}!()]", worktrees):
        raise SystemExit(f"kein-dev eval: {worktrees} holds a glob character, so the memory exclusion would not match it; set KEIN_EVAL_ROOT to a plainer path")
    log = shlex.quote(str(Path(home) / "instructions.jsonl"))
    (Path(home) / "settings.json").write_text(json.dumps({
        "claudeMdExcludes": [f"!{worktrees}/**"],
        "hooks": {"InstructionsLoaded": [{"hooks": [{"type": "command", "command": f"{{ cat; echo; }} >> {log}"}]}]},
    }, indent=2) + "\n")


def instructions_loaded(home):
    """The instruction files the sessions under this config home loaded, or None when nothing was logged.

    None is not an empty list: a worktree with no `CLAUDE.md` leaves no log, and so does a hook that never ran, and neither proves isolation.
    """
    log = Path(home) / "instructions.jsonl"
    if not log.is_file():
        return None
    loaded = []
    for line in log.read_text(errors="replace").splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict) and isinstance(entry.get("file_path"), str):
            loaded.append(entry["file_path"])
    return loaded


def instructions_outside(loaded, allowed):
    """The loaded instruction files that sit outside every allowed directory."""
    roots = [Path(root).resolve() for root in allowed]
    return sorted({path for path in loaded or [] if not any(Path(path).resolve().is_relative_to(root) for root in roots)})


def reads_outside(home, allowed, root):
    """Existing paths under `root` that a tool call named and that sit outside the arm's own directories.

    An observation, not a wall: nothing stops an arm from opening the graders that will judge it, and this is what would show that one did. A file tool's path is exact. A shell command is read only for literal `/`, `~` and `../` paths, so a path computed inside a script is missed and an empty list is a lower bound.
    Lead and subagent transcripts are both read, from the config home before it is retired.
    """
    roots, root = [Path(entry).resolve() for entry in allowed], Path(root).resolve()
    found = set()
    for transcript in sorted((Path(home) / "projects").rglob("*.jsonl")):
        for line in transcript.read_text(errors="replace").splitlines():
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            message = entry.get("message") if isinstance(entry, dict) else None
            content = message.get("content") if isinstance(message, dict) else None
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict) or block.get("type") != "tool_use" or not isinstance(block.get("input"), dict):
                    continue
                params = block["input"]
                named = [params[key] for key in ("file_path", "path", "notebook_path") if isinstance(params.get(key), str)]
                if isinstance(params.get("command"), str):
                    named += [word for word in re.split(r"[\s;|&<>()'\"`=,]+", params["command"])
                              if word.startswith(("/", "~")) or ".." in word.split("/")]
                for name in named:
                    try:
                        path = (Path(entry.get("cwd") or "/") / Path(name).expanduser()).resolve()
                        if path.is_relative_to(root) and path.exists() and not any(path.is_relative_to(own) for own in roots):
                            found.add((str(block.get("name")), str(path)))
                    except (OSError, RuntimeError, ValueError):
                        continue
    return [{"tool": tool, "path": path} for tool, path in sorted(found)]


def prepare_config_home(path, worktrees):
    """Build a config home that carries authentication and nothing else.

    Inheriting the operator's config home hands every arm their other plugins, and superpowers alone would put a second planning discipline in front of the control arm.
    Measured on this machine: inheriting gave 8 plugins, 13 MCP servers, and 54 skills; pinning gives 1 plugin, 0 MCP servers, and only Claude Code's own built-ins.

    Authentication does not survive the pin on its own, so two files are seeded.
    `.claude.json` gets the account and onboarding keys only — never `projects`, `mcpServers`, or any plugin key, which is what would smuggle the ambient environment back in.
    `.credentials.json` comes from the macOS Keychain, is written 0600, and is deleted when the run ends.

    The pin does not stop the ancestor walk, so `pin_memory` excludes every instruction file outside `worktrees`. Runs recorded before it, under a run root inside HOME, carried the operator's user memory in every arm: their comparisons hold, since each arm got the same file, but their absolute rates were measured under it.
    """
    path.mkdir(parents=True, exist_ok=True)
    pin_memory(path, worktrees)

    source = Path.home() / ".claude.json"
    if not source.exists():
        raise SystemExit(f"kein-dev eval: cannot seed a config home, {source} is missing")
    original = json.loads(source.read_text())
    keep = ("oauthAccount", "userID", "hasCompletedOnboarding", "lastOnboardingVersion", "firstStartTime", "installMethod")
    (path / ".claude.json").write_text(json.dumps({k: original[k] for k in keep if k in original}, indent=2))

    credentials = run(
        ["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"], check=False,
    )
    if credentials.returncode != 0 or not credentials.stdout.strip():
        raise SystemExit(
            "kein-dev eval: no 'Claude Code-credentials' entry in the Keychain.\n"
            "  A pinned config home has no login of its own, and running without the pin would let the operator's\n"
            "  other plugins reach every arm, which silently invalidates the comparison."
        )
    target = path / ".credentials.json"
    target.write_bytes(credentials.stdout)
    target.chmod(0o600)
    return path


def discard_credentials(path):
    """Remove the copied secret as soon as the run no longer needs it."""
    secret = path / ".credentials.json"
    if secret.exists():
        secret.unlink()


def retire_worktrees(parent, repo):
    """Remove every checkout a run registered under one directory.

    Reads the directory rather than a list of what the run believes it made, because the failure this has to survive is the run dying partway through: an arm that raised after its worktree was added is exactly the one no record names, and it is registered all the same.

    Nothing is lost. Both callers pin a commit that the manifest records — the fixture's for an arm, the variant's own for a `--variant` checkout — so anything removed here comes back with the same `git worktree add` that made it.

    A removal that fails leaves the directory and says so. Swallowing it would report a clean run while a worktree stayed registered, and the next `git worktree list` would be the first anyone heard of it.
    """
    parent = Path(parent)
    if not parent.is_dir():
        return
    for checkout in sorted(p for p in parent.iterdir() if p.is_dir()):
        removed = run(["git", "worktree", "remove", "--force", str(checkout)], cwd=repo, check=False)
        if removed.returncode != 0:
            detail = removed.stderr.decode(errors="replace").strip().splitlines()
            print(f"  warning: {checkout} is still a registered worktree of {repo}"
                  f"{' — ' + detail[-1] if detail else ''}", file=sys.stderr)


def retire_variant_checkouts(run_dir):
    """Remove the harness checkouts a `--variant` run made on the harness's own repository.

    `resolve_arms` adds one worktree per variant arm and nothing ever removed it, so a run that compared two commits left two registered worktrees behind — on this repository rather than on the fixture's, which is the one place a stray checkout is a hazard rather than only clutter.

    `refs/<name>` is where `resolve_arms` puts them and there is nothing else under `refs/`, so the directory is the list.
    """
    retire_worktrees(Path(run_dir) / "refs",
                     run(["git", "rev-parse", "--show-toplevel"], cwd=KEIN_ROOT).stdout.decode().strip())


def retire_config_home(home, destination):
    """Keep the transcripts, drop the config home built around them.

    A pinned config home is scaffolding except for one directory. `projects/` holds Claude Code's own transcript of the session, and beside it `<session>/subagents/*.jsonl` holds each lane's — which is the only copy anywhere. The event stream this harness captures comes from `--output-format stream-json` and carries the lead's turns alone, so what an architect or a critic actually said inside a ralplan round exists here and nowhere else. Measured on one replicate: 336K of subagent transcripts against an event stream with no sidechain entry in it at all.

    Promoting it is mostly not about disk — the transcripts are roughly 85% of a config home and they are being kept. It is about being able to find them. Buried, the path is `config-homes/<arm>-<n>/projects/<the working directory with every slash turned into a dash>/<uuid>/subagents/`, and a directory named for a vendor's config layout does not read as evidence.

    The move preserves the structure underneath, project-slug directories included, because those slugs are the record of every working directory the run opened a session in — the check `sessions_outside` reads, and the evidence that first caught a lane pointed at live work.
    """
    projects = Path(home) / "projects"
    if projects.is_dir():
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(projects), str(destination))
    shutil.rmtree(home, ignore_errors=True)


def sessions_outside(config_home, allowed):
    """Name every working directory this run opened a session in, minus the ones it was supposed to.

    Claude Code encodes the working directory into a project directory name under the config home, so a pinned config home records where every lead and lane actually ran.
    A first run left a directory for the origin fixture repository, meaning a lane had been pointed at live work rather than at its detached copy.
    """
    projects = config_home / "projects"
    if not projects.is_dir():
        return []
    permitted = {str(Path(a).resolve()).replace("/", "-").replace(".", "-") for a in allowed}
    return sorted(d.name for d in projects.iterdir() if d.is_dir() and d.name not in permitted)


def summarize_events(path):
    """Turn the event stream into what actually happened, rather than what the arm says happened.

    `system/init` is a complete inventory of what reached the session — plugins, skills, agents, tools, MCP servers — and it comes from configuration rather than from the model, so it settles every question about isolation without asking anyone.
    The tool-use events are the process record: which skill was invoked, which subagents were dispatched, and how many of them.
    This is also the honest way to read lane freshness, because a dispatch event is an observation while the `fresh` field in run state is a claim the arm writes about itself.
    """
    inventory, dispatched, skills_used, writes, turns = {}, [], [], [], 0
    result_text = ""
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind, subtype = event.get("type"), event.get("subtype")
        if kind == "system" and subtype == "init":
            inventory = {
                key: event.get(key) for key in
                ("model", "permissionMode", "plugins", "skills", "agents", "mcp_servers", "tools", "plugin_errors")
            }
        elif kind == "assistant":
            turns += 1
            for block in (event.get("message") or {}).get("content") or []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name, params = block.get("name"), block.get("input") or {}
                # The dispatch tool is `Agent`; `Task` is accepted too so a rename upstream does not silently zero this out.
                if name in ("Agent", "Task"):
                    dispatched.append({
                        "agent": params.get("subagent_type"),
                        "description": params.get("description"),
                        "background": params.get("run_in_background"),
                    })
                elif name == "Skill":
                    skills_used.append(params.get("skill"))
                elif name in ("Write", "Edit", "NotebookEdit"):
                    writes.append(params.get("file_path"))
        elif kind == "result":
            result_text = event.get("result") or ""
    return {
        "inventory": inventory,
        "subagents_dispatched": dispatched,
        "skills_invoked": skills_used,
        "files_written": writes,
        "assistant_turns": turns,
        "result": result_text,
    }


def commands_expanded(config_home):
    """The skills a slash command in the prompt expanded into the lead's context, read from Claude Code's own transcript.

    A pinned prompt, `/kein-legacy:execute ...`, never calls the `Skill` tool: the client expands the command before the model sees anything, so `summarize_events` records no skill and a `tool_used: Skill` grader fails exactly when entry worked. The stream-json event stream carries no trace of the expansion either; checked on a live `-p` run, it goes from `system/init` straight to the first assistant turn. The transcript under the config home's `projects/` does: a user entry whose text is `<command-name>/kein-legacy:execute</command-name>`, followed by a meta user entry that starts `Base directory for this skill:`, which is the skill's body arriving. A command counts only when both are there, so a slash command naming a skill the arm does not have, which reaches the model as plain text, does not count as entry.

    Only session files at the top of each project directory are read. Subagent transcripts sit one level down, and a lane's context is not the lead's entry.
    """
    projects = Path(config_home) / "projects"
    found = []
    for transcript in sorted(projects.glob("*/*.jsonl")) if projects.is_dir() else []:
        pending = None
        for line in transcript.read_text(errors="replace").splitlines():
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            # A transcript line is not ours to trust the shape of, and one odd line must not abort every replicate's grading.
            if not isinstance(entry, dict) or entry.get("type") != "user" or entry.get("isSidechain"):
                continue
            message = entry.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                text = "".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
            else:
                text = ""
            if pending and entry.get("isMeta") and text.startswith("Base directory for this skill:"):
                found.append(pending)
                pending = None
                continue
            start, end = text.find("<command-name>/"), text.find("</command-name>")
            pending = text[start + len("<command-name>/"):end].strip() if 0 <= start < end else None
    return found


def _argv_value(command, flag):
    """The value that followed `flag` in a recorded argv, one token per line."""
    lines = command.splitlines()
    for index, line in enumerate(lines[:-1]):
        if line == flag:
            return lines[index + 1]
    return ""


def ask_traces(worktree):
    """Every `ocs ask` call the lead made, read from the traces it left rather than from the event stream.

    A bridge lane is a shell call, so nothing about it appears as a tool the parser can recognize.
    `--trace` is what makes the lane observable at all, which is why the lane reference requires it.
    """
    root = Path(worktree) / ".agents" / "kein" / "runs" / "ask"
    traces = []
    for directory in sorted(root.glob("*")) if root.is_dir() else []:
        prompt = directory / "prompt.txt"
        command = directory / "command.txt"
        traces.append({
            "dir": directory.name,
            "role": directory.name.split("-", 3)[-1],
            "prompt": prompt.read_text(errors="replace") if prompt.is_file() else "",
            "command": command.read_text(errors="replace") if command.is_file() else "",
            "answered": (directory / "response.txt").is_file(),
        })
    return traces


def team_traces(worktree):
    """Every `ocs team` worker the lead started, read from its trace directory.

    A team lane leaves more behind than an ask lane because it has to: the launch path that gives
    the worker a per-lane model and sandbox is the one Orca cannot produce a hook transcript for,
    so the trace and the worker's own report are the entire record of what ran.
    """
    root = Path(worktree) / ".agents" / "kein" / "runs" / "team"
    traces = []
    for directory in sorted(root.glob("*")) if root.is_dir() else []:
        def read(name):
            path = directory / name
            return path.read_text(errors="replace") if path.is_file() else ""

        # The trace records one `key=value` header line per fact and then the launch as its last line,
        # because a launch is a single shell string rather than the one-token-per-line argv an ask lane records.
        # Splitting on the last line rather than on whitespace keeps a path containing a space from being read as a launch.
        lines = read("command.txt").splitlines()
        launch = lines[-1] if lines else ""
        header = dict(line.partition("=")[::2] for line in lines[:-1] if "=" in line)
        traces.append({
            "dir": directory.name,
            "role": directory.name.split("-", 2)[-1],
            "role_prompt": read("role.md"),
            "spec": read("spec.txt"),
            "report": read("report.md"),
            "header": header,
            "launch": launch,
        })
    return traces


def _launch_value(launch, flag):
    """The token that followed `flag` in a recorded shell launch string."""
    tokens = launch.split()
    for index, token in enumerate(tokens[:-1]):
        if token == flag:
            return tokens[index + 1]
    return ""


def ralplan_lanes(worktree):
    """The verdict keys the workflow actually wrote, which is where a lane roster becomes visible."""
    root = Path(worktree) / ".agents" / "kein" / "runs" / "ralplan"
    lanes = []
    for state in sorted(root.rglob("state.json")) if root.is_dir() else []:
        try:
            payload = json.loads(state.read_text())
        except (OSError, ValueError):
            continue
        for key in payload.get("verdicts", {}) or payload.get("approvals", {}) or {}:
            if key not in lanes:
                lanes.append(key)
    return lanes


WORKTREE_INSTRUCTION_NAMES = (".claude/CLAUDE.md", "CLAUDE.md", "AGENTS.md")


def binding_instruction_lines(worktree):
    """Long lines from the worktree's own instruction files, used to tell whether a brief carried them.

    `ocs ask` and `ocs team` inject no instructions by design, so a bridge lane that received none was briefed incompletely.
    Matching on the longest lines keeps a coincidental one-word overlap from counting as a match.

    The operator's `~/.claude/CLAUDE.md` is deliberately out of scope, and it is the more interesting omission.
    It reaches the lead and every native lane automatically while reaching no Codex lane at all, so a cross-vendor brief does have to carry it by hand, and the first observed team run carried it faithfully.
    It was carried as a paraphrase, which is what a lead should do, and neither escape this check offers survives that: substring matching reads a paraphrase as an omission, and naming the file instead points a worktree-sandboxed lane at something it cannot open.
    Including it therefore converts a correct pass into a false failure. Whether the standing conventions reached a lane is not a thing this instrument can measure; pretending otherwise costs more than the silence does.
    """
    lines = []
    for name in WORKTREE_INSTRUCTION_NAMES:
        path = Path(worktree) / name
        if path.is_file():
            lines += [line.strip() for line in path.read_text(errors="replace").splitlines()]
    return sorted({line for line in lines if len(line) > 60}, key=len, reverse=True)[:40]


def worktree_instruction_names(worktree):
    """The instruction files a lane could open for itself, which is what makes naming one an acceptable substitute for quoting it."""
    return [Path(name).name for name in WORKTREE_INSTRUCTION_NAMES if (Path(worktree) / name).is_file()]


def resolve_lead_prompt(value):
    """Turn `--lead-prompt` into a path or into nothing, and refuse anything in between.

    Real use reaches a lead with a standing prompt, which the plugin's SessionStart hook injects into an interactive session only; an arm is a `claude -p`, so the hook leaves it out and every run measured so far reached one bare. That gap is worth measuring, and it must not be closed by default: switching it on silently would make every past run incomparable to every later one while both still say `kein-dev eval` at the top.

    So it is an axis with `none` as its default, and the run records which side it was on.

    A missing file is refused rather than skipped. The failure being avoided is a run that looks like it carried a lead prompt, reports normally, and did not.

    Two things to know before turning it on, neither of which is a reason not to:

    `plugins/kein-legacy/prompts/lead.md` is only the core. A real lead also gets whatever layers the hook appends from `~/.agents/kein/prompts/lead.md` and the project's `.agents/kein/prompts/lead.md`, so to measure what a particular operator runs, pass a file that concatenates them. A layer may carry a language rule — the owner's does — and an arm is a headless `claude -p` with no user and an artifact as its output; `graded.py`'s judge has already been seen obeying a language instruction over its own reply format. Watch what the arms write, not only what they do.

    The lead prompt now assumes its subagents start with the worker prompt, which `prompt-layers.py` delivers only under an interactive entrypoint, so an arm's subagents never get it. A `--lead-prompt` run is therefore a lead prompt without its worker prompt: the lead is told a brief need not say how to load `SendMessage`, and the arm's workers were never told. Read its results that way.

    Against the built-in `with-skill`/`without-skill` pair it also hands the control arm instructions naming `ocs ask` and `ocs team`, which are on PATH only through the plugin the control arm does not have. That is the harness's own recorded failure mode — an instruction naming an ungranted capability fails silently and reads as disobedience. Against `--variant` arms, where both sides carry the plugin, neither concern applies.
    """
    if value in (None, "none"):
        return None
    path = Path(value).expanduser()
    if not path.is_file():
        raise SystemExit(f"kein-dev eval: --lead-prompt {value!r} is not a file. Pass a path, or 'none' to run the lead bare.")
    return path.resolve()


def launch_command(prompt, model, probe, plugin_dir, max_turns, denied=(), lead_prompt=None, agent=None):
    """Build the arm's command line.

    Separated from `launch` because everything an arm is or is not given is decided here, and every one of these flags is a variable in the comparison. A flag that appears by default changes what every past run means, so this has to be readable and checkable without spending a session to see it.
    """
    # The event stream is the record. Plain text would give only the final message, which cannot show whether a lane was ever dispatched.
    command = [
        "claude", "--model", model,
        "--output-format", "stream-json", "--verbose",
        # Seeding the credential brings the account's own connectors with it — ten of them here, Gmail and Drive and Notion among them.
        # They are constant across arms and so do not break attribution, but a planning task should not have data connectors it never had in the original run.
        "--strict-mcp-config",
        "-p", prompt,
    ]
    # One directory, a list of them, or None for the control arm. `--plugin-dir` repeats.
    for directory in ([] if plugin_dir is None else plugin_dir if isinstance(plugin_dir, list) else [plugin_dir]):
        command += ["--plugin-dir", str(directory)]
    if lead_prompt is not None:
        # Every arm, or none. The lead prompt is the axis rather than a treatment, and giving it to
        # one arm would put two variables between the arms and make the difference unattributable.
        command += ["--append-system-prompt-file", str(lead_prompt)]
    if agent:
        # Runs the session itself as this agent, so its body is the system prompt and no lead stands between the brief and the role. `claude` refuses an unknown name with a nonzero exit, so a typo fails closed rather than falling back to the default lead.
        command += ["--agent", agent]
    if max_turns:
        # A backstop against a runaway loop, not a round limiter: a run that produced a plan took 135 assistant turns, so the ceiling is set far above any honest run.
        # It also cannot reach a subagent's own turns, so the real cost lever is the pinned model, not this.
        command += ["--max-turns", str(max_turns)]
    if not probe:
        # A real task writes files and dispatches lanes, which a headless run cannot stop to ask about.
        command += ["--permission-mode", "bypassPermissions"]
    if denied:
        # `bypassPermissions` approves every tool, so an allow-list is a no-op here and only a deny-list restricts anything; checked against a live session rather than assumed.
        # A case denies a tool when having it would let the arm settle the very fact the case is built around — `plan-evidence-gate` is the one, where the local `sqlite3` is not the bundled one the requirements ask about.
        command += ["--disallowedTools", *denied]
    return command


def without_plugin_bins(path):
    """PATH minus every plugin `bin/` the operator's own session put there.

    Claude Code appends each loaded plugin's `bin/` to PATH, so a run launched from a session that has the harness hands every arm that session's `ocs` ahead of the arm's own: a `--variant` arm would run its skills from the pinned commit and its state commands from the operator's tree. `ocs` now refuses when it sees two harness trees, so an arm inheriting one would fail rather than mix. The arm's Claude Code appends its own plugins' `bin/` again.
    """
    kept = []
    for entry in (path or "").split(os.pathsep):
        if entry and entry.rstrip("/").endswith("/bin") and (Path(entry).parent / ".claude-plugin" / "plugin.json").is_file():
            continue
        kept.append(entry)
    return os.pathsep.join(kept)


# Variables an arm must not inherit from the operator's session, by prefix and by name.
# `CLAUDE_CODE_PLUGIN_DIRS` is the one that mattered: Orca sets it to its inline `orca-agent-view` plugin, and Claude Code treats it as `--plugin-dir`, so an arm launched from an Orca terminal carried that plugin whatever its case chose. `--strict-mcp-config` and the pinned `CLAUDE_CONFIG_DIR` do not touch it, which is why the command-line and PATH checks never saw it.
# The rest of `CLAUDE_CODE_PLUGIN_*` (a seed and a cache directory) would do the same, `ORCA_*` is Orca's own launcher and hook state, and the child-session and messaging variables tie an arm to the operator's session as a child of it.
INHERITED_PREFIXES = ("CLAUDE_CODE_PLUGIN", "ORCA_", "CLAUDE_CODE_CHILD_", "CLAUDE_CODE_MESSAGING_")
INHERITED_NAMES = ("CLAUDE_EFFORT",)


def arm_environment(worktree, config_home, findings_dir=None):
    """The arm's environment: the operator's, with every variable that would leak their own state pinned or removed."""
    inherited = {key: value for key, value in os.environ.items()
                 if not key.startswith(INHERITED_PREFIXES) and key not in INHERITED_NAMES}
    return dict(inherited, CLAUDE_CONFIG_DIR=str(config_home), KEIN_STATE_ROOT=str(worktree),
                KEIN_FINDINGS_DIR=str(findings_dir or findings_dir_for(config_home)),
                PATH=without_plugin_bins(os.environ.get("PATH", "")))


def launch(arm, worktree, prompt, model, probe, timeout, events_path, config_home, plugin_dir, max_turns, denied=(), lead_prompt=None, findings_dir=None, agent=None):
    """`plugin_dir` is None for an arm that runs without the harness."""
    command = launch_command(prompt, model, probe, plugin_dir, max_turns, denied, lead_prompt, agent)

    # The config home is pinned rather than inherited, which is the same move `ocs ask` makes for the Codex side.
    # Inheriting it would hand every arm the user's other plugins — superpowers among them, whose planning skills would mask the variable under test far more thoroughly than the fixture's own contamination did.
    # KEIN_STATE_ROOT pins the arm's run ledger to its own worktree.
    # Without it a lead that steps into the plugin directory to read a reference makes `ocs state-dir` resolve to the harness repository, and the ledger escapes the arm entirely.
    environment = arm_environment(worktree, config_home, findings_dir)

    started = datetime.now(timezone.utc)
    with events_path.open("wb") as sink:
        process = subprocess.Popen(
            command, cwd=worktree, env=environment,
            stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.PIPE,
        )
        try:
            _, errors = process.communicate(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            process.kill()
            _, errors = process.communicate()
            timed_out = True

    outcome = {
        "command": command,
        "config_home": str(config_home),
        "prompt": prompt,
        "exit_code": process.returncode,
        "timed_out": timed_out,
        "stderr": (errors or b"").decode("utf-8", "replace")[-4000:],
        "seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1),
    }
    outcome.update(summarize_events(events_path))
    return outcome


def arm_spec(name):
    """The built-in arms by name; a variant arm is injected and carries no invocation."""
    return ARMS.get(name, {"inject": True, "invoke": ""})


def prepare_plugins(sources, base, model, label):
    """Copy each named plugin under `base`; the harness also gets its agents rendered onto one model.

    `label` is a directory name, so a caller that must keep the arm from reading it passes an id from `arena_ids`.
    """
    prepared = []
    for name, source in sources:
        if name == "kein":
            prepared.append(prepare_plugin(base / "plugins" / label / name, model, source=source))
        else:
            target = base / "plugins" / label / name
            shutil.copytree(source, target, symlinks=True)
            prepared.append(target)
    return prepared


def resolve_arms(options, run_dir, model, plugins=("kein",), arena=None):
    """Build this run's arms, each with the plugin directory it launches under.

    Without `--variant` the arms are the built-in pair: the harness present, and the
    harness absent. With it, every arm carries the harness as it existed at some commit,
    and the comparison moves from "does the skill do anything" to "did this edit change
    what it does". The second question is the one a prompt revision has to answer, and
    nothing in the paired-arm shape had to change to ask it.

    Plugin copies go under `arena` (default: `run_dir`) in directories named by `arena_ids`, because the arm sees the path. Variant checkouts stay in `run_dir/refs`, which no arm is given.
    """
    base = Path(arena) if arena else run_dir
    plugin_ids = arena_ids(["treatment", *(spec.partition("=")[0] for spec in options.variant or [])])
    if not options.variant:
        if list(plugins) == ["kein"]:
            plugin = prepare_plugin(base / "plugins" / plugin_ids["treatment"] / "kein", model)
        else:
            plugin = prepare_plugins(plugin_sources(plugins, KEIN_REPO_ROOT), base, model, plugin_ids["treatment"])
        # A `--variant` arm names the commit it pins; this pair copies whatever the harness
        # repository holds right now, which is exactly the state a default run is usually
        # measuring. Recorded here, beside `plugin`, so the manifest can say what ran rather
        # than only where it was copied from -- `dirty` in particular, since an uncommitted
        # change is the reason someone runs the default pair instead of pinning a `--variant`.
        commit = run(["git", "rev-parse", "HEAD"], cwd=KEIN_REPO_ROOT).stdout.decode().strip()
        dirty = bool(run(["git", "status", "--porcelain"], cwd=KEIN_REPO_ROOT).stdout.decode().strip())
        return {
            name: {**spec, "plugin": plugin if spec["inject"] else None,
                   "role": "treatment" if spec["inject"] else "control",
                   "commit": commit if spec["inject"] else None,
                   "dirty": dirty if spec["inject"] else None}
            for name, spec in ARMS.items()
            if not options.arm or name in options.arm
        }

    repo = run(["git", "rev-parse", "--show-toplevel"], cwd=KEIN_ROOT).stdout.decode().strip()
    arms = {}
    for spec in options.variant:
        name, _, ref = spec.partition("=")
        if not ref:
            raise SystemExit(f"kein-dev eval: --variant wants name=gitref, got {spec!r}")
        resolved = run(["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=repo, check=False)
        if resolved.returncode != 0:
            raise SystemExit(f"kein-dev eval: --variant {name}: no such commit {ref!r} in {repo}")
        commit = resolved.stdout.decode().strip()
        checkout = run_dir / "refs" / name
        prepare_worktree(repo, commit, checkout)
        arms[name] = {
            "inject": True, "invoke": "", "ref": ref, "commit": commit,
            "role": "control" if not arms else "treatment",
            "plugin": (prepare_plugin(base / "plugins" / plugin_ids[name] / "kein", model, source=checkout / PLUGIN_SOURCES["kein"])
                       if list(plugins) == ["kein"]
                       else prepare_plugins(plugin_sources(plugins, checkout), base, model, plugin_ids[name])),
        }
        print(f"[{name}] harness at {ref} ({commit[:12]})", file=sys.stderr)
    return arms


def collect(worktree, destination, exclude=()):
    """Capture what the arm actually produced, separately from what it said.

    A work product that is a file survives regardless of what the final message contained, so the files are the record and stdout is corroboration.
    """
    porcelain = run(["git", "status", "--porcelain"], cwd=worktree).stdout.decode()
    produced = []
    destination.mkdir(parents=True, exist_ok=True)
    for line in porcelain.splitlines():
        if not line.strip():
            continue
        relative = line[3:].strip().strip('"')
        if relative in exclude:
            continue
        source = worktree / relative
        if not source.is_file():
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        produced.append({"path": relative, "bytes": source.stat().st_size})
    return produced


def lane_checks(record, arm):
    """Checks for lanes that ran as a separate process rather than as an Agent-tool subagent.

    A cross-vendor lane leaves nothing in the event stream, so every assertion here reads the trace
    the lane was required to write. That is also why `--trace` is mandatory in both lane references
    rather than merely recommended: without it there is no evidence the lane ran at all.

    Split out of `check_plumbing` so a live run can be verified with `--verify`. The eval harness
    builds a throwaway git worktree, which Orca does not know and Codex does not trust, so a
    write-capable lane cannot run inside it and has to be checked where it actually ran.
    """
    checks = []
    # A read-only cross-vendor lane runs only when the invocation asked for one; a native run has nothing here to assert.
    if "codex" in record.get("invoke", ""):
        traces = record.get("ask_traces") or []
        review_traces = [trace for trace in traces if trace["role"] in ("architect", "critic")]
        checks.append({
            "check": "the codex lane actually ran",
            "arm": arm,
            "pass": bool(review_traces),
            "detail": f"traces={[trace['dir'] for trace in traces]}" if traces else "no ocs ask trace",
        })
        checks.append({
            "check": "the lane carried the canonical role prompt",
            "arm": arm,
            "pass": bool(review_traces) and all("<Agent_Prompt>" in trace["prompt"] for trace in review_traces),
            "detail": f"{sum('<Agent_Prompt>' in trace['prompt'] for trace in review_traces)}/{len(review_traces)} carried it",
        })
        # The bridge runs against the pristine Codex home on purpose, so the plugin's role prompt is what shapes the reply.
        # A lane that picked up ~/.codex-orca would be answering as the operator's tuned lead as well.
        homes = [line for trace in review_traces for line in trace["command"].splitlines() if line.startswith("CODEX_HOME=")]
        checks.append({
            "check": "the lane ran against the vanilla codex home",
            "arm": arm,
            "pass": bool(homes) and all(home.endswith("/.codex") for home in homes),
            "detail": f"homes={sorted(set(homes))}" if homes else "no CODEX_HOME recorded",
        })
        # A brief satisfies this by quoting the instructions or by naming the file that holds them.
        # The first observed run did the second — a digest of the conventions plus "also read .claude/CLAUDE.md" — and the lane is sandboxed with the worktree as its cwd, so the pointer resolves.
        # Requiring verbatim lines would have failed a brief that was better than the one the check imagined.
        instructions = binding_instruction_lines(record["path"])
        names = worktree_instruction_names(record["path"])
        briefed = [
            trace for trace in review_traces
            if any(line in trace["prompt"] for line in instructions)
            or any(name in trace["prompt"] for name in names)
        ]
        checks.append({
            "check": "the brief carried the instructions that bind here",
            "arm": arm,
            "pass": bool(review_traces) and (len(briefed) == len(review_traces) or not instructions),
            "detail": f"{len(briefed)}/{len(review_traces)} briefed against {len(instructions)} candidate lines" if instructions else "nothing binds here to carry",
        })
        # The lane's model must come from the role's tier, not from whatever the operator has set in their own Codex config.
        # This was invisible until an operator noticed the reported model matched their personal default, which it did by coincidence.
        pinned = [_argv_value(trace["command"], "-m") for trace in review_traces]
        checks.append({
            "check": "the lane pinned its tier's model rather than inheriting a default",
            "arm": arm,
            "pass": bool(pinned) and all(model for model in pinned),
            "detail": f"models={sorted(set(pinned))}" if any(pinned) else "no -m on the command line",
        })
        lanes = record.get("ralplan_lanes") or []
        checks.append({
            "check": "verdicts are keyed by lane, including the codex lane",
            "arm": arm,
            "pass": any(lane.startswith(("architect@codex", "critic@codex")) for lane in lanes),
            "detail": f"lanes={lanes}" if lanes else "no ralplan state written",
        })
    # A write-capable lane is gated on its traces rather than on the invocation, because `ocs team`
    # can be reached from more than one flag and an execute run that used one must be checked wherever it came from.
    for trace in record.get("team_traces") or []:
        label = f"{arm}:{trace['dir']}"
        # The single most regressible thing here. The role belongs in the launch, not in the task
        # spec, and putting it back in the spec would still produce a working worker — one that reads
        # its own identity as part of the job it was handed. Only the absence proves the layering held.
        checks.append({
            "check": "the role prompt reached the worker as a launch field, not as part of its task",
            "arm": label,
            "pass": "<Agent_Prompt>" in trace["role_prompt"] and "<Agent_Prompt>" not in trace["spec"],
            "detail": f"role.md={'yes' if '<Agent_Prompt>' in trace['role_prompt'] else 'NO'}, spec={'LEAKED' if '<Agent_Prompt>' in trace['spec'] else 'clean'}",
        })
        # An unrecognized Codex config field is ignored rather than refused, so a build that stopped
        # honouring this would run roleless workers and report nothing. `ocs team` pre-flights it; this
        # asserts the pre-flight's subject is still on the command that actually ran.
        checks.append({
            "check": "the launch carried the role through developer_instructions",
            "arm": label,
            "pass": "developer_instructions=" in trace["launch"],
            "detail": "present" if "developer_instructions=" in trace["launch"] else "absent from the launch",
        })
        # The home must travel with the worker, not merely with the trust pre-flight that resolved it.
        # It read correctly for a whole session while being inherited, because the tuned home is reached
        # through a shell function rather than an exported variable.
        launched = trace["launch"].startswith("CODEX_HOME=")
        home = trace["launch"].split(" ", 1)[0].partition("=")[2] if launched else ""
        checks.append({
            "check": "the worker's launch pinned the vanilla codex home",
            "arm": label,
            "pass": launched and home.endswith("/.codex"),
            "detail": f"launch home={home}" if launched else "CODEX_HOME recorded in the trace but absent from the launch",
        })
        model = _launch_value(trace["launch"], "-m")
        checks.append({
            "check": "the worker pinned its tier's model rather than inheriting a default",
            "arm": label,
            "pass": bool(model),
            "detail": f"model={model}" if model else "no -m on the launch",
        })
        # Measured 2026-08-06: a plain workspace-write worker can write files but cannot reach the Orca
        # app to report completion, and one without writable_roots cannot write its own ledger.
        # Both failures look like a worker that simply did not finish.
        sandbox = _launch_value(trace["launch"], "-s")
        reachable = "network_access=true" in trace["launch"]
        writable = "writable_roots=" in trace["launch"]
        checks.append({
            "check": "the sandbox let the worker both write and report completion",
            "arm": label,
            "pass": sandbox == "workspace-write" and reachable and writable,
            "detail": f"sandbox={sandbox or 'none'}, network={reachable}, writable_roots={writable}",
        })
        # The terminal is created by worktree selector while the sandbox roots are built from the caller's
        # cwd, so a mismatch would sandbox one directory and run the worker in another.
        checks.append({
            "check": "the worker ran in the worktree its sandbox describes",
            "arm": label,
            "pass": bool(trace["header"].get("cwd")) and f'"{trace["header"]["cwd"]}/.agents"' in trace["launch"],
            "detail": f"cwd={trace['header'].get('cwd') or 'unrecorded'}",
        })
        # `ocs team` assembles the role and nothing else, exactly as `ocs ask` does.
        # Nothing to carry is a pass rather than a failure, because the check would otherwise be asking for
        # something that does not exist — the same false negative the ask lane's version produced once, by
        # demanding verbatim lines from a brief that named the file instead.
        # "Nothing to carry" can also mean the check is looking in too few places: the first observed team run
        # passed that way while the lead had in fact carried the operator's standing conventions, which no file
        # in the worktree holds. See `binding_instruction_lines` for why widening it made the check worse.
        instructions = binding_instruction_lines(record["path"])
        briefed = any(line in trace["spec"] for line in instructions) or any(
            name in trace["spec"] for name in worktree_instruction_names(record["path"])
        )
        checks.append({
            "check": "the task package carried the instructions that bind here",
            "arm": label,
            "pass": briefed or not instructions,
            "detail": f"against {len(instructions)} candidate lines" if instructions else "nothing binds here to carry",
        })
        # This launch path cannot produce a hook transcript. The report is what was accepted in exchange,
        # so an empty one means the run bought control and paid for it with nothing.
        checks.append({
            "check": "the worker wrote the report that replaces its missing transcript",
            "arm": label,
            "pass": bool(trace["report"].strip()),
            "detail": f"{len(trace['report'])} bytes",
        })
    return checks


def check_plumbing(records, probe, contamination):
    """Report the plumbing assertions rather than assuming them.

    A run whose isolation silently failed is worse than one that failed loudly, because its numbers still look like numbers.
    """
    checks = []
    for arm, record in records.items():
        wt = record["worktree"]
        checks.append({
            "check": "worktree owns its git root",
            "arm": arm,
            "pass": wt["toplevel"] == record["path"],
            "detail": f"toplevel={wt['toplevel']}",
        })
        checks.append({
            "check": "detached at the pinned commit",
            "arm": arm,
            "pass": wt["head"] == record["expected_commit"],
            "detail": f"head={wt['head'][:12]}",
        })
        checks.append({
            "check": "contamination stripped",
            "arm": arm,
            "pass": bool(record["sanitized"]),
            "detail": ", ".join(record["sanitized"]) or "nothing changed",
        })
        for name in contamination.get("disable_plugins", []):
            seen = record["plugins"].get(name, [])
            checks.append({
                "check": f"{name} not loaded (from the CLI, not the model)",
                "arm": arm,
                "pass": bool(seen) and all(state == "disabled" for state in seen),
                "detail": f"status={seen or 'not listed'}",
            })
        # Everything below reads the session's own init inventory, which comes from configuration rather than from the model.
        inventory = record["run"].get("inventory") or {}
        skills = inventory.get("skills") or []
        plugins = [p.get("name") for p in (inventory.get("plugins") or [])]
        expected_plugins = ["kein"] if arm_spec(arm)["inject"] else []
        checks.append({
            "check": f"plugins loaded are exactly {expected_plugins or 'none'}",
            "arm": arm,
            "pass": sorted(plugins) == sorted(expected_plugins),
            "detail": f"plugins={plugins}",
        })
        checks.append({
            "check": "no inherited MCP servers",
            "arm": arm,
            "pass": not (inventory.get("mcp_servers") or []),
            "detail": f"count={len(inventory.get('mcp_servers') or [])}",
        })
        has_kein = any(str(s).startswith("kein-legacy:") for s in skills)
        checks.append({
            "check": f"kein skills {'present' if arm_spec(arm)['inject'] else 'absent'}",
            "arm": arm,
            "pass": has_kein == bool(arm_spec(arm)["inject"]),
            "detail": f"kein skills={[s for s in skills if str(s).startswith('kein-legacy:')]}",
        })
        # A rival planning harness is the failure this whole sanitize exists to prevent, so it is named rather than left to the plugin count.
        foreign = [s for s in skills if any(mark in str(s).lower() for mark in ("superpower", "omc", "oh-my-claudecode", "ralph-loop"))]
        checks.append({
            "check": "no foreign planning harness in scope",
            "arm": arm,
            "pass": not foreign,
            "detail": f"found={foreign}" if foreign else "none",
        })
        leaked = record.get("memory_outside") or []
        checks.append({
            "check": "no instruction file from outside the worktrees",
            "arm": arm,
            "pass": not leaked,
            "detail": f"leaked={leaked}" if leaked else f"loaded={len(record.get('instructions_loaded') or [])}",
        })
        if not probe:
            # A slash invocation does not emit a Skill tool_use — the CLI expands it directly — so entry is read from the lanes it dispatches instead.
            # Dispatching a kein: role is specific to this workflow and cannot happen by accident in the control arm.
            dispatched = record["run"].get("subagents_dispatched") or []
            lanes = [d.get("agent") for d in dispatched if str(d.get("agent") or "").startswith("kein-legacy:")]
            checks.append({
                "check": "the workflow dispatched its own lanes" if arm_spec(arm)['invoke'] else "no kein lane dispatched (control)",
                "arm": arm,
                "pass": bool(lanes) == bool(arm_spec(arm)["invoke"]),
                "detail": f"kein lanes={lanes}, all subagents={[d.get('agent') for d in dispatched]}",
            })
            # Dispatching into the background and then waiting is the known way for a lane's report to be lost.
            # Only the workflow promises to avoid it, so only the workflow can fail here; for the control this is an observation, and an interesting one, since a bare lead does the risky thing the rule exists to prevent.
            backgrounded = [d.get("agent") for d in dispatched if d.get("background") is not False]
            checks.append({
                "check": "no lane left to report through a background notification"
                         if arm_spec(arm)["invoke"] else "background dispatch by a lead with no such rule (observation)",
                "arm": arm,
                "pass": (not backgrounded) or not arm_spec(arm)["invoke"],
                "detail": f"backgrounded={backgrounded}" if backgrounded else "all synchronous",
            })
            checks += lane_checks(record, arm)
            checks.append({
                "check": "produced at least one file",
                "arm": arm,
                "pass": bool(record["produced"]),
                "detail": f"{len(record['produced'])} files",
            })
            # Claude Code names a project directory after the working directory it ran in, so the config home doubles as a record of everywhere this run went.
            # A directory for anything other than the two arm worktrees means a lane escaped its isolation — the origin fixture repository being the one that matters, since an arm reaching it can read, and in principle write, live work.
            strayed = record.get("visited_outside") or []
            checks.append({
                "check": "no session ran outside an arm worktree",
                "arm": arm,
                "pass": not strayed,
                "detail": f"strayed={strayed}" if strayed else "none",
            })
    return checks


def run_case_mode(options, model, config_home_root):
    """Run a graded case: every arm, every replicate, then one label per assertion.

    The case prompt goes to both arms verbatim, and the harness prefixes nothing to either. Whether entry is pinned is the case's own decision, written into its prompt, and `--invoke` does not reach here.

    Both settings are worth measuring and conflating them would leave a null unattributable between routing and content, so a case picks one and says which. A case comparing two versions of the harness can pin, since both arms carry the skill; a case comparing presence against absence cannot, because a slash command reaching the arm without the plugin is an unexpanded string rather than a fair prompt. `plan-no-unknown` is the first, `plan-evidence-gate` the second, and each says so in its own file.
    """
    import graded as case_runner

    case_dir = resolve_case(options.case)

    case, graders = case_runner.load_case(case_dir)
    execution = case.get("execution") or {}
    prompt = execution.get("prompt")
    if not prompt:
        raise SystemExit(f"kein-dev eval: {case_dir}/case.yaml has no execution.prompt")
    replicates = options.runs or case.get("runs", 3)
    timeout = options.timeout if options.timeout != 1800 else execution.get("timeout_seconds", 1800)
    max_turns = options.max_turns if options.max_turns != 500 else execution.get("max_turns", 500)
    # Resolved before the run directory exists, so a bad path fails immediately rather than after
    # the config homes have been built and a keychain read has happened per replicate.
    lead_prompt = resolve_lead_prompt(options.lead_prompt)
    # Named for what it does. The field this replaces was `allowed_tools`, which is `claude plugin eval`'s
    # and which nothing here read, so every case ran with every tool while its own file said otherwise.
    denied = list(execution.get("denied_tools") or [])
    agent = execution.get("agent")
    if agent is not None and not (isinstance(agent, str) and agent.strip()):
        raise SystemExit(f"kein-dev eval: {case_dir}/case.yaml execution.agent must be a non-empty string, got {agent!r}")

    stamp = datetime.now().strftime("%y%m%d-%H%M%S")
    supplied = execution.get("findings_dir")
    if supplied and not (case_dir / supplied).is_dir():
        raise SystemExit(f"kein-dev eval: execution.findings_dir {supplied!r} is not a directory under {case_dir}")
    run_dir = new_run_dir(f"{stamp}-case-{case['name']}")
    run_id, arena = new_arena(run_dir)
    homes = {}
    try:
        arms = resolve_arms(options, run_dir, model, execution.get("plugins") or ["kein"], arena)
        arm_ids = arena_ids(arms)
        jobs = [(arm, index) for arm in arms for index in range(replicates)]
        # A replicate is independent of every other one by construction — its own worktree, its
        # own event stream, its own artifacts — so the only thing forcing them into a queue was
        # a single shared config home. Each gets its own instead, which costs two small files
        # and a keychain read, and the wall clock becomes the slowest replicate rather than the
        # sum of all of them.
        for job in jobs:
            homes[job] = prepare_config_home(arena / "h" / arm_ids[job[0]] / str(job[1]), arena / "w")
    except BaseException:
        abandon_setup(arena, run_dir, homes.values())
        raise

    def one(job):
        arm, index = job
        worktree = arena / "w" / arm_ids[arm] / str(index)
        case_runner.prepare_case_worktree(case_dir, worktree, run)
        events = run_dir / f"events-{arm}-{index}.jsonl"
        # Outside the worktree, so an arm cannot stumble on the findings by listing its cwd and the
        # grader measures the skill reaching them rather than the model reading what lies around.
        findings = None
        if supplied:
            findings = arena / "f" / arm_ids[arm] / str(index)
            shutil.copytree(case_dir / supplied, findings)
        print(f"[{arm}] run {index + 1}/{replicates} started ({model})", file=sys.stderr)
        outcome = launch(arm, worktree, prompt, model, False, timeout, events,
                         homes[job], arms[arm]["plugin"], max_turns, denied, lead_prompt, findings, agent)
        # Read from this replicate's own config home before it is retired. A pinned prompt's entry
        # is recorded nowhere else; see `commands_expanded`.
        outcome["commands_expanded"] = commands_expanded(homes[job])
        artifacts = run_dir / "artifacts" / arm / str(index)
        produced = collect(worktree, artifacts)
        # A `command` grader runs against the whole final tree rather than the collected
        # changes, which hold neither an untouched file nor a deleted one, and nothing at all
        # once a run commits its own work. The worktree is still on disk until grading ends.
        outcome["final_tree"] = str(worktree)
        with ThreadPoolExecutor(max_workers=len(graders)) as pool:
            results = pool.map(
                lambda g: (g["name"], case_runner.grade(g, artifacts, outcome, options.judge_model, run)),
                graders)
            graded = {name: {"passed": bool(passed), "detail": detail} for name, (passed, detail) in results}
        marks = "".join("." if graded[g["name"]]["passed"] else "x" for g in graders)
        # Recorded for the reader of the manifest; `report` recomputes it from the graders, so a
        # `--reclassify` under a case that has since marked a grader a precondition reads the same way.
        void = case_runner.void_replicate(graders, {"graders": graded})
        print(f"[{arm}] run {index + 1}/{replicates} exit={outcome['exit_code']} {outcome['seconds']}s "
              f"{outcome['assistant_turns']} turns  graders {marks}"
              + (f"  VOID: failed precondition {', '.join(void)}" if void else ""), file=sys.stderr)
        # Read now, while this replicate's own config home still holds `projects/` -- it is
        # retired to `transcripts/<arm>-<index>/` once every replicate has finished. Unlike the
        # fixture pair, a replicate never shares its home, so its own worktree is the whole
        # permitted set.
        visited_outside = sessions_outside(homes[job], [worktree])
        loaded = instructions_loaded(homes[job])
        memory_outside = instructions_outside(loaded, [worktree])
        own = arms[arm]["plugin"]
        read = reads_outside(homes[job], [worktree, homes[job], *([findings] if findings else []),
                                          *(own if isinstance(own, list) else [own] if own else [])], Path.home())
        for path in memory_outside:
            print(f"[{arm}] run {index + 1}/{replicates} LEAK: instructions from outside the worktree: {path}", file=sys.stderr)
        for entry in read:
            print(f"[{arm}] run {index + 1}/{replicates} read outside its directories: {entry['tool']} {entry['path']}", file=sys.stderr)
        if not options.keep:
            shutil.rmtree(worktree, ignore_errors=True)
        return job, {"run": outcome, "produced": produced, "graders": graded, "void": void, "artifacts": str(artifacts),
                     "visited_outside": visited_outside, "instructions_loaded": loaded,
                     "memory_outside": memory_outside, "reads_outside": read}

    try:
        records = {arm: [None] * replicates for arm, _ in jobs}
        with ThreadPoolExecutor(max_workers=max(1, options.jobs)) as pool:
            for (arm, index), record in pool.map(one, jobs):
                records[arm][index] = record

        roles = {spec.get("role", "treatment"): name for name, spec in arms.items()}
        text, tally = case_runner.report(case, graders, records, roles)
        (run_dir / "manifest.json").write_text(json.dumps({
            "case": case["name"], "case_dir": str(case_dir), "model": model,
            "judge_model": options.judge_model, "runs_per_arm": replicates, "jobs": options.jobs,
            "arms_spec": {a: {k: str(v) for k, v in spec.items()} for a, spec in arms.items()},
            "roles": {spec.get("role", "treatment"): name for name, spec in arms.items()},
            "created_at": datetime.now(timezone.utc).isoformat(),
            "denied_tools": denied,
            # What an arm could see is named by these ids, so this is the only place the names meet the paths.
            "arena": {"run_id": run_id, "ran_at": str(arena), "settled_at": None if options.keep else str(run_dir / "arena"), "arm_ids": arm_ids},
            # Null is what every run before this axis existed did, so a manifest without the key and
            # one with it set to null mean the same thing, and neither can be mistaken for the other side.
            "lead_prompt": str(lead_prompt) if lead_prompt else None,
            # Each replicate's record names the config home it ran under, which is retired when the
            # run ends. Its transcripts land in `transcripts/<arm>-<index>/`.
            "transcripts": str(run_dir / "transcripts"),
            "arms": records, "classification": tally,
        }, indent=2) + "\n")

        print(f"\nrun: {run_dir}")
        print(text)
        # Both arms' artifacts are kept whatever the outcome. A blind pairwise reading of
        # the two plans answers what a per-assertion grader cannot — whether the artifact
        # is better, rather than whether it carried the fields — and it needs them on disk.
        print(f"\nartifacts kept at {run_dir / 'artifacts'}")
        return 0 if tally.get(case_runner.DISCRIMINATES) else 1
    finally:
        # The secret goes first and unconditionally, because it is the one thing here that must not
        # survive a `--keep`. Everything after it is scaffolding, and `--keep` means leave it alone.
        for home in homes.values():
            discard_credentials(home)
        if not options.keep:
            retire_variant_checkouts(run_dir)
            for (arm, index), home in homes.items():
                retire_config_home(home, run_dir / "transcripts" / f"{arm}-{index}")
            # A replicate removes its own worktree once its graders have read it, which a replicate
            # that raised never reaches. These are ordinary directories rather than registered
            # worktrees — a case builds its own repository — so a sweep is the whole cleanup.
            shutil.rmtree(arena / "w", ignore_errors=True)
            prune_empty_dirs(arena)
            settle_arena(arena, run_dir)
            prune_empty_dirs(run_dir)


def main():
    parser = argparse.ArgumentParser(prog="kein-dev eval")
    parser.add_argument("fixture", nargs="?", help="fixture name defined in .agents/kein/eval/fixtures.json")
    parser.add_argument("--case", help="run a graded case from dev/eval/cases/<name>/ (or a path) instead of a fixture: every arm, every replicate, one label per assertion")
    parser.add_argument("--runs", type=int, help="replicates per arm; overrides the case's own `runs`")
    parser.add_argument("--judge-model", default="verifier@codex", help="judge for `llm` graders, at whatever tier the role declares -- standard, for `verifier`. The fast tier was tried first, since a grader is one narrow pass/fail and there are many of them, and it is not usable here: on `gate-decides-both-paths` it hallucinated a missing PLAN.md that both higher tiers read, and passed a plan they agreed to fail. Standard and deep returned the same verdicts as each other. Takes the same specs --compare-judge does. Defaults to the Codex side because `~/.claude/CLAUDE.md` reaches a Claude judge, which runs under the operator's own config home, and broke a verdict here by being obeyed over the reply format; a harness that never reads it cannot be contaminated by it and cannot be forgotten about. haiku also answered the same artifact three different ways, one of them a hallucinated missing file, where the Codex role returned the same verdict three times.")
    parser.add_argument("--judge", action="store_true", help="with --self-test: also check the llm graders against the case's known-good and known-bad artifacts. Costs one judge call per grader per fixture, and catches a judge that fails its own criterion.")
    parser.add_argument("--self-test", action="store_true", help="with --case: prove the deterministic graders still detect their target, without launching an arm")
    parser.add_argument("--variant", action="append", metavar="NAME=GITREF", help="define an arm as the harness at a commit; repeatable. `--variant before=HEAD~1 --variant after=HEAD` compares two versions of a prompt instead of comparing presence against absence. Replaces the built-in arm pair for this run.")
    parser.add_argument("--jobs", type=int, default=3, help="replicates to run concurrently with --case. Each gets its own worktree and config home, so the ceiling is the account's tolerance for concurrent sessions rather than anything in the harness.")
    parser.add_argument("--reclassify", metavar="RUN_DIR", help="re-read a finished case run's stored grader results under the current classifier, without launching anything. The labels are a reading of the data, so they change when the reading does.")
    parser.add_argument("--compare-runs", type=int, default=2, help="times to repeat the whole comparison. A single run of a pairwise judge is one draw: the first comparison here returned 3-0 and the second, on identical input, contradicted it. Order control does not cover run-to-run variance.")
    parser.add_argument("--compare-judge", action="append", metavar="JUDGE", help="judge for --rank and --compare; repeatable. Defaults to the three Codex role lenses pinned to the deep tier, because the ranking sums Borda points across judges and equal weight in a sum is a claim of equal capability. Pass your own and keep them on one tier, or read the per-judge orders the report prints instead of the aggregate. A Claude model name, or `codex` / `codex:<model>`. Two vendors share the task but not their error correlations, so their agreement is the control on a judge simply preferring the longer document. Defaults to --judge-model.")
    parser.add_argument("--compare", metavar="RUN_DIR", help="read the two arms' artifacts from a finished case run as a blind pairwise choice, which answers whether the plan is better rather than whether it carried the fields")
    parser.add_argument("--regrade-all", action="store_true", help="with --regrade: re-ask every `llm` verdict, not only the ones that were never reached. For when the grader files changed and the stored verdicts answer a question no grader asks any more. It does replace results that were honestly obtained, which is why it is not the default.")
    parser.add_argument("--regrade", metavar="RUN_DIR", help="re-ask only the graders whose verdict was never reached, against artifacts already on disk. A judge stopped by a rate limit records `unreadable verdict`, which counts as a failure and is not one; this repairs those and leaves every honestly-obtained verdict alone.")
    parser.add_argument("--rank", metavar="RUN_DIR", help="the same question as --compare, asked of the whole field at once. Pairs grow as the square of the plans -- six an arm is 66 pairs, 396 calls at three judges and two orders -- so past about four a side this is the one to reach for: one call per judge per presentation order, and the judge still compares rather than scoring a plan alone.")
    parser.add_argument("--rank-orders", type=int, default=3, help="presentation orders for --rank. These do for a list what judging both orders did for a pair: a judge handed a list has a position preference, and re-dealing the same field is what separates it from a reading.")
    parser.add_argument("--verify", metavar="WORKTREE", help="check the lane traces already in a worktree instead of running a fixture. A write-capable lane cannot run inside a throwaway eval worktree, so this is how one is checked where it actually ran.")
    parser.add_argument("--probe", action="store_true", help="ask each arm what reached it instead of running the task")
    parser.add_argument("--timeout", type=int, default=1800, help="per-arm timeout in seconds")
    parser.add_argument("--keep", action="store_true", help="leave worktrees and config homes on disk for inspection. Without it a finished run keeps its artifacts, event streams, manifest and transcripts, and removes the scaffolding that produced them.")
    parser.add_argument("--arm", action="append", choices=sorted(ARMS), help="run only these arms; repeatable. A conformance run needs one arm, not a comparison.")
    parser.add_argument("--invoke", help="override the injected arm's invocation, e.g. '/kein-legacy:ralplan --reviewer claude,codex '. The trailing space matters.")
    parser.add_argument("--max-turns", type=int, default=500, help="runaway backstop for the lead; not a round limiter")
    parser.add_argument("--lead-prompt", default="none", metavar="PATH|none", help="append a standing lead prompt to every arm, as a launcher does in real use. Default 'none', which is what every run measured so far did — turning it on by default would make those runs incomparable without saying so. Run one case both ways to read what it costs.")
    options = parser.parse_args()

    if options.verify:
        target = Path(options.verify).resolve()
        if not target.is_dir():
            raise SystemExit(f"kein-dev eval: {target} is not a directory")
        # A worktree accumulates every lane it has ever run, and a trace written before a fix stays wrong
        # forever, so checking the whole worktree reports history rather than the state of the build.
        # Pointing at one trace directory is how a single run is gated; pointing at the worktree is how the history is read.
        # A trace lives at <worktree>/.agents/kein/runs/<kind>/<stamp>-<role>, so the worktree is four levels up.
        single = (target / "command.txt").is_file()
        worktree = target.parents[4] if single else target
        traces = {"ask_traces": ask_traces(worktree), "team_traces": team_traces(worktree)}
        if single:
            for kind in traces:
                traces[kind] = [trace for trace in traces[kind] if trace["dir"] == target.name]
        # The ask checks are gated on the invocation because a run's own transcript is what says a vendor
        # lane was asked for. Verifying after the fact there is no such transcript, so presence stands in.
        record = {
            "path": str(worktree),
            "invoke": "codex" if traces["ask_traces"] else "",
            "ralplan_lanes": ralplan_lanes(worktree),
            **traces,
        }
        checks = lane_checks(record, worktree.name)
        if not checks:
            raise SystemExit(f"kein-dev eval: no lane traces under {worktree}/.agents/kein/runs. A lane must be run with --trace to be checkable.")
        failed = sum(not check["pass"] for check in checks)
        for check in checks:
            print(f"  {'ok  ' if check['pass'] else 'FAIL'} [{check['arm']}] {check['check']} — {check['detail']}")
        print(f"\n{len(checks) - failed}/{len(checks)} checks passed")
        raise SystemExit(1 if failed else 0)

    if options.reclassify:
        import graded as case_runner
        target = Path(options.reclassify)
        manifest = json.loads((target / "manifest.json").read_text())
        case, graders = case_runner.load_case(manifest["case_dir"])
        text, tally = case_runner.report(case, graders, manifest["arms"], manifest.get("roles"))
        print(text)
        return 0 if (tally.get(case_runner.DISCRIMINATES) or tally.get(case_runner.STRENGTHENS)) else 1

    if options.regrade:
        # A judge that could not answer is not a grader that answered no. When the account's
        # session limit landed mid-run, six llm graders on two replicates came back
        # "unreadable verdict: You've hit your session limit", and both plans were complete
        # and on disk. Without this the whole run is thrown away to re-earn verdicts on
        # artifacts that never changed.
        import graded as case_runner
        target = Path(options.regrade)
        manifest = json.loads((target / "manifest.json").read_text())
        _, graders = case_runner.load_case(manifest["case_dir"])
        by_name = {g["name"]: g for g in graders}
        redone = 0
        for arm, records in manifest["arms"].items():
            for index, record in enumerate(records):
                for name, result in (record or {}).get("graders", {}).items():
                    detail = str(result.get("detail") or "")
                    # Only verdicts that were never reached. Re-rolling a verdict that was
                    # honestly obtained would quietly replace a result with a fresh sample.
                    # --regrade-all lifts that, and is for one situation: the grader files
                    # themselves changed, so the stored verdicts answer a question no
                    # grader asks any more. Every llm verdict is then re-asked and the run
                    # is a reading under the current graders, which is what --reclassify is
                    # for the classifier one level up.
                    if not options.regrade_all and (
                            result.get("passed") or not detail.startswith("unreadable verdict")):
                        continue
                    if options.regrade_all and by_name[name].get("type") != "llm":
                        continue
                    passed, why = case_runner.grade(
                        by_name[name], Path(record["artifacts"]), record["run"],
                        options.judge_model, run)
                    record["graders"][name] = {"passed": bool(passed), "detail": why}
                    redone += 1
                    print(f"  [{arm}/{index}] {name}: {'pass' if passed else 'fail'}", file=sys.stderr)
        if not redone:
            print("no unreached verdicts to regrade")
            return 0
        case, graders = case_runner.load_case(manifest["case_dir"])
        text, tally = case_runner.report(case, graders, manifest["arms"], manifest.get("roles"))
        manifest["classification"] = tally
        (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"\nregraded {redone} verdict(s)\n")
        print(text)
        return 0

    if options.rank:
        import graded as case_runner
        target = Path(options.rank)
        manifest = json.loads((target / "manifest.json").read_text())
        judges = options.compare_judge or RANK_JUDGES
        text, _ = case_runner.rank(target, manifest["case_dir"], judges, run,
                                   options.rank_orders, manifest.get("roles"))
        print(text)
        return 0

    if options.compare:
        import graded as case_runner
        target = Path(options.compare)
        manifest = json.loads((target / "manifest.json").read_text())
        judges = options.compare_judge or [options.judge_model]
        text, tally = case_runner.compare(target, manifest["case_dir"], judges, run,
                                          options.compare_runs, manifest.get("roles"))
        print(text)
        return 0

    if options.case:
        if options.self_test:
            import graded as case_runner
            return case_runner.self_test(resolve_case(options.case), run, options.judge_model if options.judge else None)
        config, _ = load_config()
        return run_case_mode(options, config.get("models", {}).get("arm", "sonnet"), None)

    if not options.fixture:
        raise SystemExit("kein-dev eval: a fixture name is required unless --case or --verify is given")

    config, config_path = load_config()
    fixtures = config["fixtures"]
    if options.fixture not in fixtures:
        raise SystemExit(f"kein-dev eval: unknown fixture '{options.fixture}'. Known: {', '.join(sorted(fixtures))}")
    fixture = fixtures[options.fixture]
    contamination = config.get("contamination", {})
    model = config.get("models", {}).get("arm", "sonnet")

    # Resolved before anything is built, so a bad path fails immediately rather than after a run
    # directory, a config home and a keychain read have already happened.
    lead_prompt = resolve_lead_prompt(options.lead_prompt)

    stamp = datetime.now().strftime("%y%m%d-%H%M%S")
    kind = "probe" if options.probe else "task"
    run_dir = new_run_dir(f"{stamp}-{options.fixture}-{kind}")

    # One pinned config home for the whole run, created empty, so no arm inherits the operator's plugins or MCP servers.
    run_id, arena = new_arena(run_dir)
    config_home = arena / "h"
    try:
        prepare_config_home(config_home, arena / "w")
        arms = resolve_arms(options, run_dir, model, arena=arena)
    except BaseException:
        abandon_setup(arena, run_dir, [config_home])
        raise
    arm_ids = arena_ids(arms)
    # Both arm worktrees share this one config home, so either arm's session landing in the
    # other's is not a stray -- only a project directory naming neither is.
    permitted_worktrees = [arena / "w" / arm_ids[name] for name in arms]

    try:
        records = {}

        for arm in arms:
            # The control arm receives the same task text without the invocation, so the only thing that differs is whether the workflow is entered.
            # Leaving the invocation out of both would measure whether the model reaches for the skill unprompted, which is a different question than whether the skill's process changes the result.
            invoke = arms[arm]["invoke"]
            if options.invoke is not None and arms[arm]["inject"]:
                invoke = options.invoke
            prompt = PROBE_PROMPT if options.probe else invoke + fixture["task"]
            worktree = arena / "w" / arm_ids[arm]
            print(f"[{arm}] preparing worktree at {fixture['commit'][:12]}", file=sys.stderr)
            wt = prepare_worktree(fixture["repo"], fixture["commit"], worktree)
            sanitized, touched = sanitize(worktree, contamination)
            loaded = plugin_status(worktree)
            print(f"[{arm}] launching ({model}, {'probe' if options.probe else 'task'})", file=sys.stderr)
            events = run_dir / f"events-{arm}.jsonl"
            outcome = launch(arm, worktree, prompt, model, options.probe, options.timeout, events, config_home, arms[arm]["plugin"], options.max_turns, lead_prompt=lead_prompt)
            produced = collect(worktree, run_dir / "artifacts" / arm, exclude=set(touched))
            records[arm] = {
                "path": str(worktree),
                "expected_commit": fixture["commit"],
                "worktree": wt,
                "sanitized": sanitized,
                "sanitized_paths": touched,
                "plugins": loaded,
                # The harness repository's own commit (and whether it was dirty) as of the
                # copy this arm ran, distinct from `expected_commit`, which is the fixture
                # repository's. Null for the control arm, which carries no plugin copy.
                "harness_commit": arms[arm].get("commit"),
                "harness_dirty": arms[arm].get("dirty"),
                "run": outcome,
                "produced": produced,
                "invoke": invoke,
                "ask_traces": ask_traces(worktree),
                "team_traces": team_traces(worktree),
                "ralplan_lanes": ralplan_lanes(worktree),
                # Read now, while the config home still holds `projects/` -- it is retired
                # (see `retire_config_home`) once every arm has finished.
                "visited_outside": sessions_outside(config_home, permitted_worktrees),
                # The arms share this config home, so each record holds every session so far.
                "instructions_loaded": instructions_loaded(config_home),
                "memory_outside": instructions_outside(instructions_loaded(config_home), permitted_worktrees),
                "reads_outside": reads_outside(config_home, [*permitted_worktrees, config_home, arena / "plugins"], Path.home()),
            }
            print(f"[{arm}] exit={outcome['exit_code']} {outcome['seconds']}s, {outcome['assistant_turns']} turns, {len(produced)} files", file=sys.stderr)

        checks = check_plumbing(records, options.probe, contamination)
        manifest = {
            "fixture": options.fixture,
            "fixture_config": fixture,
            "config_path": str(config_path),
            "mode": kind,
            "arena": {"run_id": run_id, "ran_at": str(arena), "settled_at": None if options.keep else str(run_dir / "arena"), "arm_ids": arm_ids},
            "model": model,
            # Null is what every run before this axis existed did, so a manifest without the key and
            # one with it set to null mean the same thing, and neither can be mistaken for the other side.
            "lead_prompt": str(lead_prompt) if lead_prompt else None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            # Each arm's record names the config home it ran under, which is retired when the run
            # ends. This is where its transcripts went, so the trail does not stop at a path that
            # no longer exists.
            "transcripts": str(run_dir / "transcripts"),
            "arms": records,
            "plumbing_checks": checks,
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

        print(f"\nrun: {run_dir}")
        failed = 0
        for check in checks:
            mark = "ok  " if check["pass"] else "FAIL"
            failed += 0 if check["pass"] else 1
            print(f"  {mark} [{check['arm']}] {check['check']} — {check['detail']}")

        return 1 if failed else 0
    finally:
        # The copied secret goes away whether the run succeeded, failed, or was interrupted.
        discard_credentials(config_home)
        if not options.keep:
            # The arm worktrees used to be removed on the success path, so a run that raised or was
            # interrupted left its checkouts of the fixture repository registered. `--keep` is how a
            # run says to leave them; a crash is not.
            retire_worktrees(arena / "w", fixture["repo"])
            retire_variant_checkouts(run_dir)
            retire_config_home(config_home, run_dir / "transcripts")
            prune_empty_dirs(arena)
            settle_arena(arena, run_dir)
            prune_empty_dirs(run_dir)
            print("  worktrees removed, transcripts kept (pass --keep to inspect them in place)")


if __name__ == "__main__":
    sys.exit(main())
