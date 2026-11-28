# Handoff: two runtime probes, recorded as findings

Date: 2026-11-28. From: the research session that is weighing a writer skill and a split of kein into a core plugin plus `kein-dev`, `kein-findings` and domain plugins.

## Goal

Measure two Claude Code behaviours that the official docs leave open. Record each as a finding with the `kein-findings:findings` skill; read its `references/record.md` before writing. Report the two finding paths and a one-line result for each to the owner in Korean 존댓말.

This is measurement only. Do not edit anything in this repository. Run every probe in a fresh scratch directory under your session scratchpad, never inside this repository. An ancestor `CLAUDE.md` or `AGENTS.md` would load into the probe and change what it measures.

## What the docs say (fetched 2026-11-28)

- `https://code.claude.com/docs/en/sub-agents.md`:
  - "Use the `skills` field to inject skill content into a subagent's context at startup."
  - "The full skill content is injected, not only the description."
  - Plugin subagents ignore `hooks`, `mcpServers` and `permissionMode` (and `initialPrompt`). `skills` is not in that list, but nothing says it works for a plugin agent or accepts a namespaced `plugin:skill` name.
- `https://code.claude.com/docs/en/plugins/components.md`:
  - Files in a plugin's `bin/` "are on the Bash tool's `PATH` while the plugin is enabled".
  - Nothing says which one runs when two enabled plugins ship the same name.
  - Nothing says any variable locates plugin directories from Bash. `CLAUDE_PLUGIN_ROOT` reaches hooks, MCP and LSP only.

## Probe 1: does a plugin agent's `skills:` preload a plugin skill?

- **Build** a scratch plugin `p1probe`:
  - `.claude-plugin/plugin.json`;
  - `skills/marker/SKILL.md`, whose body holds a unique token, for example a fresh random string;
  - `agents/reader.md`, whose frontmatter has `skills: [p1probe:marker]`. Its body says: report the marker token if it is in your context, and do not call any tool.
- **Variants:** the bare name `skills: [marker]`, and a control agent with no `skills` field.
- **Run** each with `claude -p --plugin-dir <plugin> --output-format stream-json --verbose`. Ask the main session to dispatch `p1probe:reader` and relay its answer.
- **What decides it** is the transcript, not the subagent's claim. The token appears in the subagent's answer, and the subagent made no Skill, Read or Bash call. The control must not know the token.
- **Also note** whether the injected text includes the SKILL.md frontmatter.

## Probe 2: two enabled plugins ship the same `bin/` name

- **Build** two scratch plugins, `p2a` and `p2b`. Each has `bin/kprobe`, executable, which prints its own plugin name.
- **Run** `claude -p --plugin-dir <p2a> --plugin-dir <p2b>` and have Bash run `kprobe; type -a kprobe; echo "$PATH" | tr ':' '\n' | grep -n p2`. Then swap the order of the two `--plugin-dir` flags.
- **Settle** two things: which one runs, and whether the winner follows flag order.
- **Note** that installed (marketplace) plugins may order differently from `--plugin-dir` ones. Say which you measured, and do not claim the other.

## Record

- One finding per probe. Each holds the Claude Code version (`claude --version`), the exact commands, and what came back, including a null or a refusal.
- An unexpected result is still the result. Do not re-run until it agrees with the docs.
- Run `findings check <file>` until it exits 0, then commit it in the findings root if that root is a git work tree.
