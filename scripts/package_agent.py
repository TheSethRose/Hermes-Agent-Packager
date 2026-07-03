#!/usr/bin/env python3
"""Package a Hermes main agent or profile into a GitHub-ready profile distribution."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable

HARD_EXCLUDE_NAMES = {
    ".git",
    ".env",
    "auth.json",
    "memories",
    "sessions",
    "logs",
    "plans",
    "workspace",
    "home",
    "local",
    "image_cache",
    "audio_cache",
    "document_cache",
    "browser_screenshots",
    "cache",
    "hermes-agent",
    ".worktrees",
    "profiles",
    "bin",
    "node_modules",
    "checkpoints",
    "sandboxes",
    "backups",
    ".DS_Store",
}

HARD_EXCLUDE_PATTERNS = [
    re.compile(r"^\.env(\..*)?$"),
    re.compile(r"^state\.db.*$"),
    re.compile(r"^hermes_state\.db.*$"),
    re.compile(r"^response_store\.db.*$"),
    re.compile(r".*_cache$"),
    re.compile(r".*\.lock$"),
]

DEFAULT_COPY_PATHS = [
    "distribution.yaml",
    "SOUL.md",
    "AGENTS.md",
    "USER.md",
    "HEARTBEAT.md",
    "ACCESS_POLICY.md",
    "config.yaml",
    "mcp.json",
    "README.md",
    "skills",
    "cron",
]

GITIGNORE = """# Credentials and secrets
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
"""

SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|secret|token|password|authorization:|bearer\s+|sk-[A-Za-z0-9]|OPENROUTER_API_KEY=|ANTHROPIC_API_KEY=|OPENAI_API_KEY=)"
)


def expand(path: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path))).resolve()


def hermes_home() -> Path:
    return expand(os.environ.get("HERMES_HOME", "~/.hermes"))


def resolve_target(target: str) -> Path:
    home = hermes_home()
    if target in {"main", "default", "root", "~/.hermes"}:
        return home
    p = expand(target)
    if p.exists():
        return p
    profile = home / "profiles" / target
    if profile.exists():
        return profile.resolve()
    raise SystemExit(f"Target not found as path or profile: {target}")


def excluded(path: Path) -> bool:
    parts = path.parts
    for part in parts:
        if part == ".env.EXAMPLE":
            continue
        if part in HARD_EXCLUDE_NAMES:
            return True
        if any(rx.match(part) for rx in HARD_EXCLUDE_PATTERNS):
            return True
    return False


def copy_item(src: Path, dst: Path) -> None:
    if not src.exists() or excluded(Path(src.name)):
        return
    if src.is_dir():
        def ignore(dir_name: str, names: list[str]) -> set[str]:
            ignored = set()
            for name in names:
                rel = Path(name)
                if excluded(rel):
                    ignored.add(name)
            return ignored
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=ignore)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def write_if_missing(path: Path, text: str) -> None:
    if not path.exists():
        path.write_text(text, encoding="utf-8")


def infer_env_requires(source: Path, out: Path) -> list[str]:
    env_names: set[str] = set()
    for file in [source / "config.yaml", source / "mcp.json"]:
        if file.exists() and file.is_file():
            text = file.read_text(encoding="utf-8", errors="ignore")
            env_names.update(re.findall(r"\$\{?([A-Z][A-Z0-9_]*(?:API_KEY|TOKEN|SECRET|PASSWORD|KEY))\}?", text))
            env_names.update(re.findall(r"\b([A-Z][A-Z0-9_]*(?:API_KEY|TOKEN|SECRET|PASSWORD))\b", text))
    return sorted(env_names)


def write_distribution_yaml(out: Path, name: str, version: str, description: str, envs: list[str]) -> None:
    path = out / "distribution.yaml"
    if path.exists():
        return
    lines = [
        f"name: {name}",
        f"version: {version}",
        f"description: {description!r}",
        'hermes_requires: ">=0.12.0"',
        'author: "Seth Rose"',
        'license: "MIT"',
        "env_requires:",
    ]
    if envs:
        for env in envs:
            lines += [
                f"  - name: {env}",
                f"    description: \"{env} for this Hermes distribution\"",
                "    required: false",
                '    default: ""',
            ]
    else:
        lines.append("  []")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_env_example(out: Path, envs: list[str]) -> None:
    path = out / ".env.EXAMPLE"
    if path.exists():
        return
    lines = [
        "# Environment variables required by this Hermes distribution.",
        "# Copy to `.env` and fill in your own values before running.",
        "",
    ]
    for env in envs:
        lines += [f"# {env} for this Hermes distribution", f"# {env}=", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_readme(out: Path, name: str, description: str) -> None:
    write_if_missing(
        out / "README.md",
        f"# {name}\n\n{description}\n\n## Install\n\n```bash\nhermes profile install github.com/<owner>/{name} --alias\n```\n\n## Configure\n\nCopy `.env.EXAMPLE` to `.env` inside the installed profile and fill in required values.\n\n```bash\ncp ~/.hermes/profiles/{name}/.env.EXAMPLE ~/.hermes/profiles/{name}/.env\n```\n\n## Update\n\n```bash\nhermes profile update {name}\n```\n",
    )


def scan_bad_paths(out: Path) -> list[str]:
    bad = []
    for p in out.rglob("*"):
        rel = p.relative_to(out)
        if excluded(rel):
            bad.append(str(rel))
    return bad


def scan_secrets(out: Path) -> list[str]:
    hits = []
    for p in out.rglob("*"):
        if not p.is_file() or ".git" in p.parts:
            continue
        if p.name in {".env.EXAMPLE", ".gitignore", "distribution.yaml"}:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            # Env indirection is expected; hardcoded values are the risk.
            if "${" in stripped or stripped.endswith("=") or stripped.endswith(":"):
                continue
            if SECRET_RE.search(line):
                redacted = line[:220]
                hits.append(f"{p.relative_to(out)}:{i}: {redacted}")
    return hits


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return proc.returncode, proc.stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", required=True, help="default/main, profile name, or source path")
    ap.add_argument("--out", required=True, help="output staging repo directory")
    ap.add_argument("--name", required=True, help="distribution/profile name")
    ap.add_argument("--version", default="1.0.0")
    ap.add_argument("--description", default="Hermes agent distribution")
    ap.add_argument("--no-git", action="store_true", help="do not initialize git")
    ap.add_argument("--force", action="store_true", help="overwrite output directory if it exists")
    args = ap.parse_args()

    source = resolve_target(args.target)
    out = expand(args.out)

    if out.exists():
        if not args.force:
            raise SystemExit(f"Output exists. Re-run with --force to overwrite: {out}")
        shutil.rmtree(out)
    out.mkdir(parents=True)

    for rel in DEFAULT_COPY_PATHS:
        copy_item(source / rel, out / rel)

    envs = infer_env_requires(source, out)
    write_distribution_yaml(out, args.name, args.version, args.description, envs)
    (out / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    write_env_example(out, envs)
    write_readme(out, args.name, args.description)

    bad_paths = scan_bad_paths(out)
    secret_hits = scan_secrets(out)

    if not args.no_git:
        code, output = run(["git", "init"], out)
        print(output, end="")
        code, output = run(["git", "add", "."], out)
        print(output, end="")
        code, status = run(["git", "status", "--short"], out)
    else:
        status = "(git init skipped)\n"

    print("\nPACKAGED")
    print(f"source: {source}")
    print(f"out:    {out}")
    print(f"name:   {args.name}")
    print(f"envs:   {', '.join(envs) if envs else '(none inferred)'}")

    print("\nGIT STATUS")
    print(status.rstrip() or "clean/no staged files")

    print("\nBAD PATH SCAN")
    if bad_paths:
        print("FAILED: excluded paths present:")
        print("\n".join(bad_paths))
    else:
        print("ok")

    print("\nSECRET-LIKE HIT SCAN")
    if secret_hits:
        print("REVIEW REQUIRED:")
        print("\n".join(secret_hits[:80]))
        if len(secret_hits) > 80:
            print(f"... {len(secret_hits) - 80} more")
    else:
        print("ok")

    print("\nNEXT")
    print(f"cd {out}")
    print("# Review secret-like hits above before committing")
    print(f"git commit -m 'v{args.version}'")
    print(f"git tag v{args.version}")

    return 2 if bad_paths else 0


if __name__ == "__main__":
    raise SystemExit(main())
