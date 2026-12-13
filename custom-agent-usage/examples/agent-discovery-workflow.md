# Agent Discovery and Delegation

## Find definitions

Run the finder from a workspace root to inspect that workspace and the current
user's default agent folders:

```powershell
node .\path\to\agent-finder.js
```

To scan another folder, pass its path:

```powershell
node .\path\to\agent-finder.js .\shared-agents
```

For a manual Windows listing, use profile-derived paths rather than a person's
account path:

```powershell
$workspaceRoot = (Get-Location).Path
$userProfilePath = [Environment]::GetFolderPath('UserProfile')
$agentRoots = @(
    @{ Client = 'Copilot'; Path = Join-Path $workspaceRoot '.github\agents' },
    @{ Client = 'Claude Code'; Path = Join-Path $workspaceRoot '.claude\agents' },
    @{ Client = 'Copilot'; Path = Join-Path $userProfilePath '.copilot\agents' },
    @{ Client = 'Claude Code'; Path = Join-Path $userProfilePath '.claude\agents' }
)

foreach ($agentRoot in $agentRoots) {
    if (Test-Path -LiteralPath $agentRoot.Path -PathType Container) {
        Get-ChildItem -LiteralPath $agentRoot.Path -Filter '*.md' -File -Recurse |
            Select-Object @{ Name = 'Client'; Expression = { $agentRoot.Client } }, FullName
    }
}
```

## Check the definition for the active client

For a VS Code Copilot workspace agent, check that `description` is present and
that the listed tools match the active harness. `name` defaults to the
filename. `user-invocable` controls dropdown visibility; it does not turn off
subagent invocation. `disable-model-invocation` defaults to `false` and can be
set to `true` to prevent subagent invocation.

For Claude Code, check that both `name` and `description` are present and that
the `tools` field uses Claude tool names. Claude uses the description to select
agents automatically and also accepts a direct request by name.

The helper extracts only simple frontmatter scalars. Review the original file
and current client documentation for lists, nested objects, hooks, tool
availability, and schema validity.

## Ask the client to delegate

In Copilot Chat, request the helper by name and state the expected result:

> Use the Codebase Researcher subagent to trace the login flow. Return the
> relevant files, the sequence of calls, and anything you could not verify.

In Claude Code, make a focused request by the subagent name:

> Use the code-improver agent to review the session handling for concrete
> reliability issues. Cite the relevant files and do not edit them.

Then inspect the active client's transcript or tool activity. Confirm the
intended agent actually ran and review its findings before using them.
