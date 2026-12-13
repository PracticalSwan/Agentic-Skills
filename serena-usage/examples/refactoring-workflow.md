# Serena Refactoring Workflow

Use this workflow for a small, bounded symbol refactor. Adapt the tool names
and parameters to the active Serena server; examples are illustrative.

## Example task

Rename `CatalogService.listAll` to `CatalogRepository.findAll` in a TypeScript
project.

## Steps

1. Confirm Serena's active project and tool schema. Check the repository's
   instructions and working-tree state before editing.
2. Use `get_symbols_overview` on the relevant module to locate the public
   surface.
3. Use `find_symbol` to inspect the definition and `find_referencing_symbols`
   to identify callers. Scope searches to the relevant source area.
4. Review the caller list and plan every affected import, call site, test, and
   documentation reference.
5. Use Serena's rename operation only if it is available and supports the
   exact symbol. Otherwise, make the edits with the project's normal editor.
6. Re-query the new symbol and search the scoped source area for the old name.
   Confirm the remaining references match the plan.
7. Run focused checks, then inspect the diff for unrelated edits or contract
   changes.
8. Update project memory only if the decision or remaining work will help a
   future session. Read the exact target first; do not create a memory just to
   record a routine completed edit.

If a Serena write times out or returns an ambiguous result, inspect the current
source and symbol state before retrying. Never repeat a mutation blindly.
