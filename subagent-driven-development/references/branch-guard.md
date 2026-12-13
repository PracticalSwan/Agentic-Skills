# The Branch Guard

Read this before dispatching Task 1. Confirm the active repository, working
tree, branch, and status. Follow the active host and project instructions for
branch naming and worktree location. If the checkout is on a protected
default branch, move to an authorized task branch or isolated worktree before
editing; do not assume the plan request authorizes work on the default branch.

For Codex sessions, use the host-required codex/ prefix and designated
worktree location when those instructions apply. On other hosts, use the
project's branch convention. If no convention is stated, use a short,
portable slug derived from the plan title. Keep all task commits on that
branch.

Never auto-stage or commit a helper-created .gitignore. Do not create or
remove worktrees with ad hoc broad cleanup. Use only the host's approved
worktree and task-owned cleanup process. If branch or worktree policy is
unclear, stop before editing and resolve it from the active instructions.

| Excuse | Reality |
|--------|---------|
| "The request says implement it, and the repo is on main" | The request authorizes the work, not its branch destination. Follow host/project policy and keep protected branches unchanged. |