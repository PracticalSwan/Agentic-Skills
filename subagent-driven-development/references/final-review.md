# Final Review and Finish

Part of superpowers:subagent-driven-development. Every task in the plan is
complete.

Before building the review package, finish the plan's closing sections. The
last task brief ends at the first plan-level heading after that task, so read
the remaining sections and run their checks against each Expected line.
Plan-authoring notes are not execution steps.

Build the final review package with Bash from the working tree, using
scripts/review-package PLAN_FILE MERGE_BASE HEAD. MERGE_BASE is the commit the
branch started from, such as the result of git merge-base main HEAD. Keep the
default package under the ignored plan workspace; any optional output must be
a new file inside that workspace. The package contains source diffs, so keep
it local and private.

Dispatch the final reviewer on the most capable available model using
superpowers:requesting-code-review's code-reviewer.md. Point it at the
ledger's deferred-minor and parked lines.

If the final review returns findings, dispatch one fix subagent with the full
list, then run one scoped re-review of that fix range with
scripts/review-package and re-review-prompt.md. Adjudicate residual findings
as described in references/fix-loop.md. Do not repeat the fix wave.

Before cleanup, collect every ledger Ruling line under "Rulings I made" and
every deferred minor under "Deferred minors" in the final message. Preserve
the ledger and required evidence. When cleanup is authorized, use the active
host's approved process for this exact task-owned workspace only. Leave
sibling workspaces and unrelated repository paths untouched. If ownership or
scope is unclear, retain the workspace and report the blocker.

Use superpowers:finishing-a-development-branch.