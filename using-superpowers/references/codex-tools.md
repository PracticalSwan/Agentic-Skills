# Codex tools

Tool names, configuration, agent roles, and model options vary by host and
session. Check the active tool inventory and current official documentation
before relying on a capability. Do not copy commands or model names from an
older skill or session without rechecking them.

## Skills

The current [Codex skill guide](https://learn.chatgpt.com/docs/build-skills)
documents `.agents/skills` for repository and user skills. This catalog also
maintains `.codex/skills` as a legacy mirror; follow the active client's
documented location. Reload or restart the client only if a skill update does
not appear.

## Subagents

- Use delegation only when the task and applicable instructions allow it.
- Check the active tool schema, supported roles, and model options before
  dispatch. Choose a specialist role and model only when available and suited
  to the task; if the user requests a specific model, use a supported match or
  report that it is unavailable.
- Give each child a bounded goal, explicit file ownership, and clear read/write
  scope. Avoid duplicate work and follow the active tools' context-sharing and
  lifecycle rules.
- The parent agent remains responsible for reviewing results, integrating
  changes, running the required checks, and closing or interrupting completed
  children as the current interface requires.

## Worktrees

Prefer a native worktree tool when the active host provides one. Otherwise,
follow the repository's and host's documented path, branch, and attachment
rules. A shell command that creates a worktree may not move the Codex session
into it; verify the returned path and base before editing. Preserve uncommitted
and ignored user work, and follow the approved cleanup process.

## Git operations

Check the current branch, worktree, status, target base, and permissions before
branch, commit, push, or pull-request actions. If the host blocks an operation,
report the exact blocker. Do not claim an App control or external action ran
unless the active interface confirms it.
