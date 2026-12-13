# Blender MCP Execution and Reliability

The live Blender MCP schemas are authoritative. If an older skill uses legacy tool names, use the closest current official read/write tool.

## Before Every Write Phase

1. inspect current scene/hierarchy;
2. name exact target objects/collections;
3. preserve a rollback copy for destructive work;
4. isolate requested scope;
5. avoid save/render/export unless requested.

Prefer dedicated read tools for screenshots, object details, scene hierarchy, missing files, and path state. Use `execute_blender_code` for scoped geometry operations when necessary.

## Write in Verifiable Batches

For long operations, split work into coherent batches:

- body cleanup;
- smoothing/sculpt pass;
- wheel/detail pass;
- interior/underbody pass;
- LOD generation.

After each batch return measurable state and screenshot evidence.

## Transport Failure Rule

If a Blender MCP write times out, disconnects, or returns ambiguous status:

**Do not rerun the same write immediately.**

First:

- query object hierarchy;
- inspect exact object names/counts;
- check whether temporary or joined objects exist;
- verify transforms/materials if relevant.

Then resume from the verified state. This prevents double-delete, duplicate joins, and repeated transforms.

## Destructive Operation Rule

Before deleting/cutting/smoothing large regions:

- duplicate or snapshot the working mesh;
- record bounds/triangle count;
- perform one scoped change;
- verify the target view and adjacent views;
- revert if the fix creates a worse artifact.

## Camera Use

Do not rely only on viewport navigation. Create named QA cameras for repeatable before/after comparisons. Reuse identical lens and transforms when evaluating a fix.

## Diagnostic Code Safety

Blender Python must:

- target explicit names or selected objects intentionally;
- avoid `bpy.data.objects` global deletes unless filtered precisely;
- return JSON-serializable metrics in `result`;
- avoid saving the blend file unless explicitly requested;
- clean up only its own temporary data after validation.

## Completion Rule

Before reporting completion, re-query:

- final hierarchy;
- source backup visibility/existence;
- texture/image linkage;
- missing external files;
- final camera screenshot;
- dirty/saved state when relevant.

Never infer success from code execution alone.
