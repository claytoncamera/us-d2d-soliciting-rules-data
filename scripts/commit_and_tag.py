#!/usr/bin/env python3
"""Commit regenerated dataset files to main and add a monthly tag, only when files changed.

Used by .github/workflows/monthly-sync.yml. Creates a git tag vYYYY.MM only; it does not
publish a GitHub Release. Set CREATE_TAGS=false to skip tagging.
"""
import datetime as dt
import os
import subprocess
import sys


def git(*args, check=True, capture=False):
    return subprocess.run(["git", *args], check=check, text=True, capture_output=capture)


def main():
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print("No file changes to commit.")
        return
    version = "v" + dt.datetime.now(dt.timezone.utc).strftime("%Y.%m")
    git("commit", "-m", f"Sync dataset from published CSV ({version})")
    git("push", "origin", "HEAD:main")
    print("Pushed dataset update to main.")
    if os.environ.get("CREATE_TAGS", "true").lower() != "true":
        print("Tagging disabled.")
        return
    git("fetch", "--tags", "origin", check=False)
    exists = git("rev-parse", "-q", "--verify", f"refs/tags/{version}", check=False, capture=True).returncode == 0
    if exists:
        print(f"Tag {version} already exists; leaving it unchanged.")
        return
    git("tag", "-a", version, "-m", f"Dataset mirror {version}")
    git("push", "origin", f"refs/tags/{version}")
    print(f"Created tag {version}.")


if __name__ == "__main__":
    sys.exit(main())
