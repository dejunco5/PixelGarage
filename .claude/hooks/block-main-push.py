#!/usr/bin/env python3
"""PreToolUse gate on Bash: blocks `git push` that targets `main` in this repo.

Why: the user has confirmed multiple times (see project memory
pixelgarage_ci_deferred.md, "PR-based workflow adopted") that they want a
branch -> PR -> merge flow instead of direct pushes to main. Relying on
Claude to remember that from conversational memory alone kept lapsing, so
this makes it a mechanical gate instead. Only fires for Claude Code's own
Bash tool calls -- a human running `git push` in a real terminal is
unaffected.

Strips heredoc bodies and quoted-string contents before searching for a real
`git push` invocation, so mentioning "git push" in prose (e.g. inside a
`git commit -m "$(cat <<'EOF' ... EOF)"` commit message) doesn't false-trigger.
"""
import json
import re
import subprocess
import sys


def strip_noise(cmd: str) -> str:
    # Heredoc bodies: <<'EOF' ... EOF (also <<-, <<~, unquoted/double-quoted
    # delimiters). Non-greedy DOTALL span from the marker to the closing
    # delimiter line.
    cmd = re.sub(r"<<[-~]?\s*['\"]?(\w+)['\"]?.*?\n\s*\1\s*$", "", cmd,
                 flags=re.DOTALL | re.MULTILINE)
    # Single-quoted spans (bash allows no escaping inside '...', so this is exact).
    cmd = re.sub(r"'[^']*'", "''", cmd)
    # Double-quoted spans (approximate -- doesn't handle backslash-escaped
    # quotes inside "..."; fine for a heuristic safety net, not a parser).
    cmd = re.sub(r'"[^"]*"', '""', cmd, flags=re.DOTALL)
    return cmd


def is_main_target(cmd: str) -> bool:
    cleaned = strip_noise(cmd)
    if not re.search(r"\bgit\s+push\b", cleaned):
        return False

    push_args = re.sub(r"^.*\bgit\s+push\b", "", cleaned, count=1, flags=re.DOTALL)

    if re.search(r"(^|[\s:])main([\s]|$)", push_args):
        return True
    if re.search(r"(^|\s)(--all|--mirror)([\s]|$)", push_args):
        return True

    # No explicit target named -- strip flags/known remote names; if nothing
    # branch-like remains, this push relies on push.default (current branch).
    without_flags = re.sub(r"--[a-zA-Z-]+(=\S*)?", "", push_args)
    without_flags = re.sub(r"(^|\s)-[a-zA-Z]+", "", without_flags)
    without_flags = re.sub(r"\b(origin|upstream)\b", "", without_flags)
    if not without_flags.strip():
        try:
            branch = subprocess.run(
                ["git", "branch", "--show-current"],
                capture_output=True, text=True, timeout=5,
            ).stdout.strip()
        except Exception:
            branch = ""
        return branch == "main"

    return False


def main():
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}

    cmd = (payload.get("tool_input") or {}).get("command", "") or ""

    if is_main_target(cmd):
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    "Direct pushes to main are blocked in this repo -- the user has "
                    "repeatedly confirmed they want branch -> PR -> merge instead "
                    "(see project memory: pixelgarage_ci_deferred.md). Create a "
                    "feature branch (git checkout -b <name>), push that branch, and "
                    "open a PR with `gh pr create`."
                ),
            }
        }))


if __name__ == "__main__":
    main()
