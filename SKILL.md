---
name: package-agent
description: Package Seth's main Hermes agent or a named Hermes profile as a safe GitHub-ready profile distribution.
version: 1.0.0
author: Max
license: MIT
metadata:
  hermes:
    tags: [hermes, profiles, distribution, packaging, github]
    related_skills: [hermes-agent]
---

# Package Agent

Use this when Seth asks to package, publish, export, share, distribute, or GitHub-upload a Hermes agent/profile.

Source of truth: Hermes profile distribution docs at `https://hermes-agent.nousresearch.com/docs/user-guide/profile-distributions`.

## What a profile distribution is

A distribution is a git repo containing the agent-owned parts of a Hermes profile:

```text
repo/
  distribution.yaml   # manifest: name, version, requirements
  SOUL.md             # personality/system prompt
  config.yaml         # model/tool/default config, scrubbed
  skills/             # bundled skills
  cron/               # scheduled tasks
  mcp.json            # MCP server definitions
  README.md           # human docs, optional but strongly preferred
  .gitignore          # keeps secrets/runtime data out
```

Installers use:

```bash
hermes profile install github.com/<owner>/<repo> --alias
hermes profile update <name>
hermes profile info <name>
```

Do not use this for local-only backups. Use `hermes profile export` / `import` for that.

## Critical safety rules

Never commit or package these:

- `.env`, `.env.*` except `.env.EXAMPLE` generated for installers
- `auth.json`, OAuth tokens, API keys, credentials
- `memories/`, `sessions/`, `logs/`, `state.db*`, `hermes_state.db*`, `response_store.db*`
- `workspace/`, `plans/`, `home/`, `local/`, `*_cache/`, `checkpoints/`, `sandboxes/`, `backups/`
- `gateway.pid`, `gateway_state.json`, `processes.json`, lock files
- `.git/` from the source profile

Also scrub `config.yaml` for hardcoded keys. Prefer env vars and `.env.EXAMPLE`.

## Target resolution

When Seth says:

- `main`, `default`, `root`, `my main agent` → source is `~/.hermes/`
- profile name like `servicenow_agent` → source is `~/.hermes/profiles/<name>/`
- absolute or `~` path → source is that directory

If the target is ambiguous, inspect before asking:

```bash
hermes profile list
```

## Preferred workflow

1. Load this skill and `hermes-agent`.
2. Resolve the source directory.
3. Create a staging repo outside the profile, usually under `~/Developer/active/<distribution-name>/` or a temp directory Seth requested.
4. Copy only distribution-owned files.
5. Generate/update:
   - `distribution.yaml`
   - `.gitignore`
   - `.env.EXAMPLE`
   - `README.md` if missing
6. Scrub/inspect for secrets and runtime state.
7. Initialize git, stage, then show `git status` and suspicious scan results before committing/pushing.
8. Commit only after the package is clean. Do not push unless Seth asked for a remote or gave the repo URL.

## Helper script

This skill ships `scripts/package_agent.py`. Use it unless there is a reason not to.

Examples:

```bash
# Package main/default Hermes agent
python ~/.hermes/skills/autonomous-ai-agents/package-agent/scripts/package_agent.py \
  --target default \
  --out ~/Developer/active/hermes-default-agent \
  --name hermes-default-agent \
  --version 1.0.0

# Package a named profile
python ~/.hermes/skills/autonomous-ai-agents/package-agent/scripts/package_agent.py \
  --target servicenow_agent \
  --out ~/Developer/active/servicenow-agent-dist \
  --name servicenow-agent \
  --version 1.0.0

# Package an explicit directory
python ~/.hermes/skills/autonomous-ai-agents/package-agent/scripts/package_agent.py \
  --target ~/.hermes/profiles/research-bot \
  --out ~/Developer/active/research-bot-dist \
  --name research-bot \
  --version 1.0.0
```

Then verify:

```bash
cd <out>
git status --short
git diff --cached --stat || true
find . -maxdepth 3 -type f | sort
```

## Manifest template

`distribution.yaml` minimum:

```yaml
name: my-agent
version: 1.0.0
description: "Hermes agent distribution"
hermes_requires: ">=0.12.0"
author: "Seth Rose"
license: "MIT"
env_requires: []
```

If model/search/MCP/platform keys are needed, add them as requirements but never include values:

```yaml
env_requires:
  - name: OPENROUTER_API_KEY
    description: "OpenRouter API key for model access"
    required: true
  - name: SERPAPI_KEY
    description: "Search API key"
    required: false
    default: ""
```

## Required `.gitignore`

Use this minimum. Add project-specific scratch or large asset patterns as needed.

```gitignore
# Credentials and secrets
auth.json
.env
.env.*
!.env.EXAMPLE

# Runtime databases and state
state.db
state.db-shm
state.db-wal
hermes_state.db
hermes_state.db-shm
hermes_state.db-wal
response_store.db
response_store.db-shm
response_store.db-wal
gateway.pid
gateway_state.json
processes.json
auth.lock
active_profile.update_check

# User data
memories/
sessions/
logs/
plans/
workspace/
home/
local/

# Caches and generated artifacts
image_cache/
audio_cache/
document_cache/
browser_screenshots/
cache/
*_cache/

# Infrastructure and dependencies
hermes-agent/
.worktrees/
profiles/
bin/
node_modules/

# Checkpoints and backups
checkpoints/
sandboxes/
backups/

# Misc logs/history
errors.log
.hermes_history
.DS_Store
```

## Secret/runtime-state inspection

Run these from the packaged repo before commit:

```bash
# These should return nothing
find . \( -name '.env' -o -name 'auth.json' -o -name 'state.db*' -o -path './memories/*' -o -path './sessions/*' -o -path './logs/*' \) -print

# Search for likely hardcoded secrets. Review hits manually, don't blindly delete.
grep -RInE '(api[_-]?key|secret|token|password|Authorization:|Bearer |sk-[A-Za-z0-9]|OPENROUTER_API_KEY=|ANTHROPIC_API_KEY=|OPENAI_API_KEY=)' . --exclude-dir=.git
```

If grep finds real secrets, stop and scrub. If it finds placeholders in README or `.env.EXAMPLE`, that's fine.

## GitHub-ready flow

Only push if Seth asked for it or supplied the remote.

```bash
cd <out>
git init
git add .
git status --short
# verify no bad files staged
git commit -m "v1.0.0"
git tag v1.0.0
git remote add origin git@github.com:<owner>/<repo>.git
git push -u origin main --tags
```

If the repo already exists, inspect remotes and branches first:

```bash
git remote -v
git branch --show-current
git status --short
```

## Local install test before GitHub

Always test install from the local staging repo if Hermes has the distribution commands available:

```bash
hermes profile install <out> --name <name>-test --alias -y
hermes profile info <name>-test
hermes profile delete <name>-test --yes
```

If the current Hermes build does not support `profile install`, say that directly and still deliver the GitHub-ready repo.

## Notes from the docs

- Distributions use git because tags, commits, private auth and updates are already solved.
- `config.yaml` is preserved by default on installer update. `--force-config` overwrites it.
- Installer hard-excludes secrets/runtime/user data at install/update time, but that does not protect the author's git history. Authors still need `.gitignore` before first commit.
- Cron jobs from a distribution are not auto-enabled without installer action. SOUL and skills are active once the profile starts, so installing from strangers is like installing a browser extension: high power, trust the source.
