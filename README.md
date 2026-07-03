# Hermes Agent Packager

Hermes skill for packaging a main Hermes agent or named profile into a GitHub-ready profile distribution.

## Install the skill

```bash
hermes skills install https://raw.githubusercontent.com/TheSethRose/Hermes-Agent-Packager/main/SKILL.md --name package-agent
```

## Use the helper script directly

```bash
python ~/.hermes/skills/autonomous-ai-agents/package-agent/scripts/package_agent.py \
  --target default \
  --out ~/Developer/active/hermes-default-agent \
  --name hermes-default-agent \
  --version 1.0.0
```

For a named profile:

```bash
python ~/.hermes/skills/autonomous-ai-agents/package-agent/scripts/package_agent.py \
  --target servicenow_agent \
  --out ~/Developer/active/servicenow-agent-dist \
  --name servicenow-agent \
  --version 1.0.0
```

See `SKILL.md` for the full workflow, safety rules and verification steps.
