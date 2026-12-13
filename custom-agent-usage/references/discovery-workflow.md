# Agent Discovery Reference

## VS Code and Copilot locations

| Scope | Folder | Files |
| --- | --- | --- |
| Workspace Copilot | `.github/agents` | `.agent.md` or `.md` |
| User Copilot | `~/.copilot/agents` | `.agent.md` or `.md` |
| Workspace Claude format | `.claude/agents` | `.md` |
| User Claude format | `~/.claude/agents` | `.md` |

Claude Code scans both Claude folders recursively. VS Code may also load custom
editor locations when configured; these settings are editor-specific and do
not make those files available to Copilot CLI or the Copilot app. Run the
[agent finder](../scripts/agent-finder.js) from the workspace root to inspect
the standard roots, or pass extra directory paths as arguments.

## Frontmatter by client

### VS Code Copilot

`description` is required; `name` is optional and defaults to the filename.
`user-invocable` controls dropdown visibility. `disable-model-invocation`
controls subagent invocation and defaults to `false`; setting it to `true`
prevents other agents from invoking it. These are separate controls. Tool names,
model fields, and other options depend on the selected harness. The helper only
reads simple scalar values; it cannot validate the complete YAML schema.

### Claude Code

`name` and `description` are required. `tools` is optional and accepts Claude
tool names or a YAML list. Claude Code uses the description for automatic
delegation and accepts direct requests by agent name. A missing `name` or
`description` is a definition problem; a filename is not a shared fallback.
Claude does not use `disable-model-invocation` as an invocation switch.

### Other clients

Do not infer Codex or another client’s paths, frontmatter, or delegation API
from either format. Check its active documentation and tool inventory.

## Examples

VS Code Copilot agent (`.github/agents/codebase-researcher.agent.md`):

```yaml
---
name: Codebase Researcher
description: Find relevant code and explain existing patterns without modifying files
user-invocable: false
tools: ['read', 'search']
---
Investigate the delegated question and return relevant files, findings, and
anything you could not verify.
```

Claude Code subagent (`.claude/agents/code-improver.md`):

```yaml
---
name: code-improver
description: Suggest improvements for readability, performance, and maintainability
tools: Read, Grep, Glob
model: sonnet
---
Review the requested code and explain each actionable improvement.
```

Confirm that the actual active client accepts each field. Similar syntax does
not guarantee shared semantics.

## Current documentation

- [VS Code custom agent file reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference)
- [VS Code subagents](https://code.visualstudio.com/docs/agents/run/subagents)
- [Claude Code subagents](https://code.claude.com/docs/en/sub-agents)
