# -*- coding: utf-8 -*-
"""Agents for DeepSWE (github.com/datacurve-ai/deep-swe) under Pier: Claude Code as it is, and with the plugin's `work` skill.

Both get the task's own prompt and the same last sentence, since nobody can answer a question there. The second also gets the plugin, uploaded into the container, and starts the prompt with the skill.
Run from a shell that has the subscription token, for example a new Orca tab:
    CLAUDE_CODE_OAUTH_TOKEN=... CLAUDE_FORCE_OAUTH=1 PYTHONPATH=dev/eval pier run -p <tasks> --agent-import-path deep_swe:Plain -m anthropic/claude-sonnet-5-6 --ak reasoning_effort=high
`deep_swe:Work` needs KEIN_PLUGIN, a copy of the plugin folder.
"""
import json
import os
from pathlib import Path

from pier.agents.installed.claude_code import ClaudeCode
from pier.models.agent.install import InstallStep

ALONE = "\n\nNobody is available to answer questions. Decide what the text leaves open yourself and carry the work to the end."
PLUGIN = "/opt/kein-plugin"


class Plain(ClaudeCode):
    def install_spec(self):
        """Python for the plugin's hooks, in both conditions so that they run in the same image."""
        spec = super().install_spec()
        need = "python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'"
        spec.steps.insert(0, InstallStep(user="root", env={"DEBIAN_FRONTEND": "noninteractive"}, run=f"{need} || (apt-get update && apt-get install -y python3); {need}"))
        return spec

    async def run(self, instruction, environment, context):
        await super().run(instruction + ALONE, environment, context)


class Work(Plain):
    def build_cli_flags(self):
        return f"{super().build_cli_flags()} --plugin-dir {PLUGIN}".strip()

    async def run(self, instruction, environment, context):
        plugin = Path(os.environ["KEIN_PLUGIN"])
        await self.exec_as_root(environment, command=f"mkdir -p {PLUGIN}")
        await environment.upload_dir(plugin, PLUGIN)
        await self.exec_as_root(environment, command=f"chmod -R a+rX {PLUGIN} && chmod a+x {PLUGIN}/bin/kein && ls {PLUGIN}/skills")
        self._resolved_env_vars["KEIN_PROMPTS"] = "1"
        name = json.loads((plugin / ".claude-plugin/plugin.json").read_text())["name"]
        await super().run(f"/{name}:work {instruction}", environment, context)
