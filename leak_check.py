#!/usr/bin/env python3
"""Stops private information from being committed and pushed by the agents.

talk.sh and ceo.sh run this after `git add -A` and before every commit:
  python3 -I leak_check.py           check what is staged
  python3 -I leak_check.py --ready   refuse to start while a block is unresolved

It looks at added lines and file names for email addresses, access tokens,
private keys, Tailscale addresses, the Claude account's own address, and
anything listed in ~/.config/klingon-agents/private.txt (one entry per line,
never in this repo). On a hit it unstages everything, leaves the files as they
are, and blocks further runs until Walter has looked.

It never prints what it found, because that output can end up in a log.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = {
    "email address": re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}"),
    "access token": re.compile(
        r"sk-ant-[\w-]{10,}|github_pat_\w{10,}|gh[pousr]_\w{16,}|AKIA[0-9A-Z]{16}|tskey-[\w-]{10,}|hf_\w{20,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY"),
    "Tailscale address": re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b"),
}
# Addresses that belong to no person.
SAFE_EMAIL = re.compile(r"@example\.(?:com|org|net|invalid)$|^git@github\.com$|^noreply@|@users\.noreply\.github\.com$", re.I)
PRIVATE_LIST = Path.home() / ".config/klingon-agents/private.txt"


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, check=True)
    return r.stdout.decode("utf-8", "replace")


def private_words():
    """Exact strings that must never appear, lowercase."""
    words = set()
    try:
        r = subprocess.run(["claude", "auth", "status", "--json"], capture_output=True, text=True, timeout=30)
        email = (json.loads(r.stdout).get("email") or "").lower()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        email = ""  # the general patterns still apply
    if email:
        words.add(email)
        name = email.split("@")[0]
        # Also catches "name at gmail dot com", unless it is the public GitHub name.
        if len(name) >= 6 and name not in git("remote", "get-url", "origin").lower():
            words.add(name)
    if PRIVATE_LIST.exists():
        lines = PRIVATE_LIST.read_text(encoding="utf-8").splitlines()
        words.update(w.strip().lower() for w in lines if w.strip() and not w.startswith("#"))
    return words


def findings(text, words):
    found = set()
    for kind, pattern in PATTERNS.items():
        for m in pattern.finditer(text):
            if kind != "email address" or not SAFE_EMAIL.search(m.group()):
                found.add(kind)
    if any(w in text.lower() for w in words):
        found.add("private entry")
    return found


def check():
    words = private_words()
    problems = []
    for name in filter(None, git("diff", "--cached", "--name-only", "--no-renames", "-z").split("\0")):
        if name == "leak_check.py":
            problems.append((name, "change to the leak check itself"))
            continue
        diff = git("diff", "--cached", "--no-renames", "--no-color", "--no-ext-diff", "--no-textconv",
                   "--text", "-U0", "--", f":(literal){name}")
        # Everything before the first hunk is the header, not content.
        body = diff.split("\n@@", 1)[1] if "\n@@" in diff else ""
        added = "\n".join(line[1:] for line in body.split("\n") if line.startswith("+"))
        problems += [(name, kind) for kind in sorted(findings(name + "\n" + added, words))]
    return problems, words


def main():
    marker = Path(git("rev-parse", "--absolute-git-dir").strip()) / "leak-blocked"
    if marker.exists():
        print(f"leak check: blocked until Walter reviews it. Details: {marker}", file=sys.stderr)
        return 1
    if "--ready" in sys.argv:
        return 0
    problems, words = check()
    if not problems:
        return 0
    git("reset", "-q")
    # A file name can itself be the leak, so hide it in that case.
    lines = [f"- {'(hidden file name)' if findings(n, words) else n}: {kind}" for n, kind in problems]
    marker.write_text("Not committed, because the changes contain:\n" + "\n".join(lines) +
                      "\nFix the files, then delete this file to let the agents run again.\n", encoding="utf-8")
    print(f"leak check: STOPPED, nothing was committed or pushed.\n" + "\n".join(lines) +
          f"\nFix the files, then: rm '{marker}'", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
