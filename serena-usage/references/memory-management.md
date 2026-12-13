# Serena Memory Management Reference

Use memories to preserve durable project context across sessions. Keep them focused, current, and appropriate for the workspace that owns them.

## Optional Memory Types

| Name | Purpose |
|---|---|
| `project-brief` | Goals, scope, and durable requirements |
| `active-context` | Current focus, recent decisions, and next steps |
| `system-patterns` | Architecture and conventions that affect future work |
| `tech-context` | Tools, dependencies, and setup constraints |
| `progress` | Completed work, remaining work, and blockers |
| `task-index` | Links to active task memories |
| `task-{id}` | Notes for a task that needs continuity |

These names are conventions. Follow the project's established memory structure when one exists.

## Create, Read, Update, Remove

### Create

Create a memory only for information likely to help later work. First list and read relevant existing memories. Keep new content limited to the durable decision or task state.

```text
Tool: write_memory
Parameters:
  name: "active-context"
  content: |
    ## Current Focus
    Compare the current search implementation with the agreed acceptance criteria.

    ## Decision
    Keep filtering in the existing query layer.

    ## Next Step
    Add the missing pagination check and update the relevant test.
```

### Read

Read only memories relevant to the current task or requested handoff.

```text
Tool: read_memory
Parameters:
  name: "system-patterns"
```

### Update

Read the target memory before editing it. Add the new fact, date it, and preserve prior context that remains useful.

```text
Tool: edit_memory
Parameters:
  name: "progress"
  content: |
    ## Update - YYYY-MM-DD
    - The requested behavior now has a regression check.
    - Remaining limitation: the integration environment was unavailable.
```

### Remove

Inspect the exact memory and its references before removal. Delete only when the user requests removal or approves the exact target. Preserve useful history when the new information can be consolidated safely.

## Content Guidelines

- Prefer short bullets over narrative logs.
- Separate confirmed behavior, decisions, and open questions.
- Keep timestamps and status current; remove obsolete next steps when they no longer apply.
- Store secrets, credentials, and private personal information only in approved secure systems, never in agent-readable memory.
- Do not copy one project's configuration, paths, data, or memory names into shared skills or unrelated workspaces.

## Example Project Brief

```markdown
## Goals
- Make the catalog easier to search.
- Keep existing integrations working.

## Constraints
- Preserve the public file format.
- Verify changes with the repository checks.

## Open Questions
- Which legacy clients still need explicit support?
```

## Example Task Memory

```markdown
# task-search

**Status:** In progress
**Updated:** YYYY-MM-DD

## Request
Add filtering to the item search page.

## Plan
- Inspect existing search code and tests.
- Implement the smallest compatible change.
- Run targeted checks and record any limitation.
```

## Common Failure Modes

- **Stale context:** Re-read before using a status or decision from an older date.
- **Duplicates:** Search existing memories before creating another one.
- **Overly broad records:** Split durable decisions from short-lived task progress.
- **Unclear ownership:** Keep project memories with the project that owns them.
- **Unapproved removal:** Preserve the exact target until its removal is authorized.
