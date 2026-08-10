# PixelGarage — working agreements

## Git workflow: no direct pushes to `main`

Substantive changes go through a branch → PR → CI checks → merge flow, not a
direct push to `main`. This applies even when the request is phrased simply
as "commit this" / "push it" — that phrasing describes the git mechanics
wanted, not a request to skip the branch.

This is enforced mechanically (not just by convention): a `PreToolUse` hook
in `.claude/settings.json` (`.claude/hooks/block-main-push.sh`) blocks any
`git push` that targets `main` when run through Claude Code's own Bash tool.
It does not affect manual `git push` from a real terminal.

Small, low-stakes, doc-only or memory-only changes are a judgment call — if
in doubt, ask rather than assume direct-to-main is fine.

Branch protection with *required* status checks isn't enabled (needs GitHub
Pro/Team for a private repo — confirmed unavailable), so CI checks
(`backend-tests`, `frontend-e2e`, `frontend-checks`) are currently advisory,
not a hard merge gate. Still open every PR through them.
