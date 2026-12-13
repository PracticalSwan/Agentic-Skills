# Notebook Structure

Jupyter notebooks are JSON documents with this high-level shape:

- `nbformat` and `nbformat_minor`
- `metadata`
- `cells` (a list of markdown and code cells)

When editing `.ipynb` files programmatically:

- Preserve `nbformat` and `nbformat_minor` from the template.
- Keep `cells` as an ordered list; do not reorder unless intentional.
- For code cells, set `execution_count` to `null` when unknown.
- For code cells, set `outputs` to an empty list when scaffolding.
- For markdown cells, keep `cell_type="markdown"` and `metadata={}`.

Prefer the bundled templates or `new_notebook.py` from the active skill folder instead of hand-authoring raw notebook JSON. Codex user skills normally live under `~/.agents/skills`; resolve the path from the active client on other hosts.

Before executing a notebook from an external source, review its code and side effects. Do not execute a user notebook in place unless overwriting its saved outputs is intended.
