# Hermes Agent Packager

Hermes skill for packaging a main Hermes agent or named profile into a GitHub-ready profile distribution.

## Install the skill

Clone and install locally so the linked helper script is included:

```bash
git clone https://github.com/TheSethRose/Hermes-Agent-Packager.git
cd Hermes-Agent-Packager
./install.sh
```

This installs to:

```text
~/.hermes/skills/autonomous-ai-agents/package-agent/
```

## Use in Hermes

Ask Hermes to load/use the `package-agent` skill, then point it at either:

- `default` or `main` for the main Hermes agent
- a profile name like `servicenow_agent`
- an explicit profile path

## Use the helper script directly

Package the main/default Hermes agent:

```bash
python ~/.hermes/skills/autonomous-ai-agents/package-agent/scripts/package_agent.py \
  --target default \
  --out ~/Developer/active/hermes-default-agent \
  --name hermes-default-agent \
  --version 1.0.0
```

Package a named profile:

```bash
python ~/.hermes/skills/autonomous-ai-agents/package-agent/scripts/package_agent.py \
  --target servicenow_agent \
  --out ~/Developer/active/servicenow-agent-dist \
  --name servicenow-agent \
  --version 1.0.0
```

See `SKILL.md` for the full workflow, safety rules and verification steps.
