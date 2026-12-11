"""Render the launch pack: marketing/*.md -> marketing/out/*.md with real facts baked in.

    python automation/marketing.py            # render
    python automation/marketing.py --check    # fail on any unresolved {{TOKEN}}

Python is used here (not PowerShell) purely because it handles UTF-8 identically on
every console code page - the copy is full of en dashes and â‰¤, and PS 5.1 mangles them.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_RE = re.compile(r"\{\{[A-Z_]+\}\}")


def run(cmd: list[str]) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return (p.stdout or "").strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def bench_table(readme: Path) -> str:
    if not readme.is_file():
        return ""
    rows, inside = [], False
    for line in readme.read_text(encoding="utf-8").splitlines():
        if line.startswith("## Measured performance"):
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        if inside and line.startswith("|"):
            rows.append(line)
    return "\n".join(rows)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    tool = json.loads((ROOT / "tool.json").read_text(encoding="utf-8"))
    owner = os.environ.get("GITHUB_OWNER") or run(["gh", "api", "user", "--jq", ".login"]) or "OWNER"
    repo_url = f"https://github.com/{owner}/{tool['repo']}"

    exe = ROOT / tool["assets"]["exe"]
    if not exe.is_file():
        print(f"build first: {exe} missing", file=sys.stderr)
        return 1
    sha = hashlib.sha256(exe.read_bytes()).hexdigest()

    tokens = {
        "{{NAME}}": tool["name"],
        "{{SLUG}}": tool["slug"],
        "{{VERSION}}": tool["version"],
        "{{TAGLINE}}": tool["tagline"],
        "{{DESCRIPTION}}": tool["description"],
        "{{REPO_URL}}": repo_url,
        "{{DOWNLOAD_URL}}": f"{repo_url}/releases/latest",
        "{{EXE_NAME}}": exe.name,
        "{{SIZE_MB}}": f"{exe.stat().st_size / (1024 * 1024):.2f}",
        "{{SHA256}}": sha,
        "{{DATE}}": date.today().isoformat(),
        "{{BENCH_TABLE}}": bench_table(ROOT / "README.md"),
        "{{LICENSE}}": tool["license"],
        "{{PLATFORM}}": tool["platform"],
    }

    out_dir = ROOT / "marketing" / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered, leftovers = 0, []
    for src in sorted((ROOT / "marketing").glob("*.md")):
        text = src.read_text(encoding="utf-8")
        for k, v in tokens.items():
            text = text.replace(k, str(v))
        (out_dir / src.name).write_text(text, encoding="utf-8", newline="\n")
        rendered += 1
        hits = sorted(set(TOKEN_RE.findall(text)))
        if hits:
            leftovers.append(f"{src.name}: {', '.join(hits)}")

    links = f"""# Launch links - {tool['name']} {tool['version']}

| What | URL |
|---|---|
| Repository | {repo_url} |
| Release | {repo_url}/releases/tag/v{tool['version']} |
| Direct download | {repo_url}/releases/latest |
| Issues | {repo_url}/issues |
| Clone | `git clone {repo_url}.git` |

## Facts to quote

- Version: {tool['version']} (built {tokens['{{DATE}}']})
- Binary: {tokens['{{EXE_NAME}}']} - {tokens['{{SIZE_MB}}']} MB, portable, no installer
- SHA256: `{sha}`
- Platform: {tool['platform']}
- License: {tool['license']}
- Topics: {', '.join(tool['topics'])}

## Benchmarks quoted in the launch copy

{tokens['{{BENCH_TABLE}}'] or '(run tests/bench.py and paste the table into README.md)'}
"""
    (out_dir / "LINKS.md").write_text(links, encoding="utf-8", newline="\n")

    print(f"rendered {rendered} files -> marketing/out")
    print(f"  version {tool['version']} | {tokens['{{SIZE_MB}}']} MB | sha {sha[:12]}...")
    for l in leftovers:
        print(f"  ! unresolved token in {l}")
    if check and leftovers:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
