#!/usr/bin/env python3
"""Refresh the GUA-W AI master index with current monitored repository heads."""
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "automation" / "MONITORED-SOURCES.json"
INDEX = ROOT / "AI-MASTER-ENTRY-POINT.md"
START = "<!-- AUTO-INDEX:START -->"
END = "<!-- AUTO-INDEX:END -->"

def get_json(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "GUA-W-Living-Index",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    token = os.environ.get("GH_READ_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def main():
    config = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows = []
    for item in config["tracked_repositories"]:
        repo, branch = item["repository"], item["branch"]
        try:
            data = get_json(f"https://api.github.com/repos/{repo}/commits/{branch}")
            sha = data["sha"]
            commit = data["commit"]
            message = commit["message"].splitlines()[0].replace("|", "\\|")
            date = commit["committer"]["date"]
            url = data["html_url"]
            rows.append(
                f"| [{item['name']}]({url}) | `{repo}` | "
                f"`{sha[:12]}` | {date} | {message} |"
            )
        except Exception as exc:
            rows.append(
                f"| {item['name']} | `{repo}` | CHECK REQUIRED | "
                f"Unavailable | {type(exc).__name__}: {str(exc)[:120]} |"
            )

    checked = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    block = "\n".join([
        START,
        "## Live source status (automatically refreshed)",
        "",
        f"Last successful workflow check: **{checked}**.",
        "",
        "This table reports the latest commit visible on each monitored default branch. "
        "A new commit is a signal to inspect changed files; it is not proof that the "
        "architecture, methods, or tool definitions changed in a meaningful way.",
        "",
        "| Source | Repository | Latest commit | Commit date | Latest commit message |",
        "|---|---|---|---|---|",
        *rows,
        "",
        "If a row says **CHECK REQUIRED** or **Unavailable**, verify access and the "
        "repository's default branch manually. Do not infer that the source is deleted "
        "or empty.",
        "",
        "The training files monitored for push-triggered refreshes are listed in "
        "`automation/MONITORED-SOURCES.json`. Update that manifest when a new GUA-W "
        "repository, tool, or governing method becomes part of the research environment.",
        END,
    ])
    original = INDEX.read_text(encoding="utf-8")
    if START not in original or END not in original:
        raise SystemExit("Auto-index markers are missing; refusing to overwrite the master index.")
    before, remainder = original.split(START, 1)
    _, after = remainder.split(END, 1)
    updated = before.rstrip() + "\n\n" + block + "\n" + after.lstrip("\n")
    INDEX.write_text(updated, encoding="utf-8")

if __name__ == "__main__":
    main()
