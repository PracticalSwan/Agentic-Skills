# Skill Design and Token Efficiency

Detailed activation, keyword, naming, and token-efficiency guidance moved from the entrypoint for focused lookup.

## Skill Discovery

Clients discover and load skills differently. Use the active client's documented
discovery mechanism; keep each skill's name and description specific enough for
available search or catalog tools to match it to a task.

### 1. Clear Description

**Purpose:** The `description` helps agents decide whether to load the skill.
Make it answer: "Does the current task match this skill?"

Start with `Use when...` and state only the trigger and symptoms. Do not
summarize the workflow. Write in third person. Follow the Agent Skills
specification and local catalog schema.

**Content:**
- Use concrete triggers, symptoms, and situations that signal this skill applies
- Describe the *problem* (race conditions, inconsistent behavior) not *language-specific symptoms* (setTimeout, sleep)
- Keep triggers technology-agnostic unless the skill itself is technology-specific
- If skill is technology-specific, make that explicit in the trigger

```yaml
name: async-condition-waiting
description: Use when tests are flaky, timing-dependent, or race-prone.
metadata:
  version: "1.0.0"
  last_updated: "YYYY-MM-DD"
  tags: "testing, reliability"
```

Keep descriptions under 1,024 characters (preferably under 500). Include
concrete triggers and searchable symptoms; avoid vague labels and unrelated
technology names.

### 2. Keyword Coverage

Use words agents may search for:
- Error messages: "Hook timed out", "ENOTEMPTY", "race condition"
- Symptoms: "flaky", "hanging", "zombie", "pollution"
- Synonyms: "timeout/hang/freeze", "cleanup/teardown/afterEach"
- Tools: Actual commands, library names, file types

### 3. Descriptive Naming

Use a concise name that identifies the task. Follow the catalog's enforced
syntax: lowercase letters, digits, and single hyphens; no leading, trailing,
or doubled hyphens; exact match with the folder; maximum 64 characters.

### 4. Token Efficiency (Critical)

Keep skills concise because loaded instructions compete for context. Follow the
current catalog and host size limits; move substantial or conditional reference
material into the nearest support file.

**Techniques:**

**Move details to tool help:**
```bash
# ❌ BAD: Document all flags in SKILL.md
search-conversations supports --text, --both, --after DATE, --before DATE, --limit N

# ✅ GOOD: Reference --help
search-conversations supports multiple modes and filters. Run --help for details.
```

**Use cross-references:**
```markdown
# ❌ BAD: Repeat workflow details
When searching, dispatch subagent with template...
[20 lines of repeated instructions]

# ✅ GOOD: Reference other skill
Follow the applicable workflow skill when delegation is part of the task.
```

**Compress examples:**
```markdown
# ❌ BAD: Verbose example (42 words)
your human partner: "How did we handle authentication errors in React Router before?"
You: I'll search past conversations for React Router authentication patterns.
[Dispatch subagent with search query: "React Router authentication error handling 401"]

# ✅ GOOD: Minimal example (20 words)
Partner: "How did we handle auth errors in React Router?"
You: Searching...
[Dispatch subagent → synthesis]
```

**Eliminate redundancy:**
- Don't repeat what's in cross-referenced skills
- Don't explain what's obvious from command
- Don't include multiple examples of same pattern

Verify file size using the catalog's supported validation tools.

**Name by what you DO or core insight:**
- ✅ `async-condition-waiting` > `async-test-helpers`
- ✅ `using-skills` not `skill-usage`
- ✅ `flatten-with-flags` > `data-structure-refactoring`
- ✅ `trace-bugs-to-root-cause` > `debugging-techniques`

**Gerunds (-ing) work well for processes:**
- `creating-skills`, `testing-skills`, `debugging-with-logs`
- Active, describes the action you're taking

### 4. Consistent Terms

Use the same terms for the same concepts across the description, headings, and
references. Include useful search terms naturally; avoid keyword stuffing.

### 5. Cross-Referencing Other Skills

**When writing documentation that references other skills:**

Use an accurate skill name or a relative Markdown link that resolves in the
catalog. Avoid client-specific force-load syntax unless the active client
documents it and the workflow needs it. Check local targets after editing.


## Flowchart Usage

```dot
digraph when_flowchart {
    "Need to show information?" [shape=diamond];
    "Decision where I might go wrong?" [shape=diamond];
    "Use markdown" [shape=box];
    "Small inline flowchart" [shape=box];

    "Need to show information?" -> "Decision where I might go wrong?" [label="yes"];
    "Decision where I might go wrong?" -> "Small inline flowchart" [label="yes"];
    "Decision where I might go wrong?" -> "Use markdown" [label="no"];
}
```

**Use flowcharts ONLY for:**
- Non-obvious decision points
- Process loops where you might stop too early
- "When to use A vs B" decisions

**Never use flowcharts for:**
- Reference material → Tables, lists
- Code examples → Markdown blocks
- Linear instructions → Numbered lists
- Labels without semantic meaning (step1, helper2)

See [graphviz-conventions.dot](../graphviz-conventions.dot) for graph style rules.

## Code Examples

**One excellent example beats many mediocre ones**

Choose most relevant language:
- Testing techniques → TypeScript/JavaScript
- System debugging → Shell/Python
- Data processing → Python

**Good example:**
- Complete and runnable
- Well-commented explaining WHY
- From real scenario
- Shows pattern clearly
- Ready to adapt (not generic template)

**Don't:**
- Implement in 5+ languages
- Create fill-in-the-blank templates
- Write contrived examples

You're good at porting - one great example is enough.

## File Organization

### Self-Contained Skill
```
layered-input-validation/
  SKILL.md    # Everything inline
```
When: All content fits, no heavy reference needed

### Skill with Reusable Tool
```
async-condition-waiting/
  SKILL.md    # Overview + patterns
  example.ts  # Working helpers to adapt
```
When: Tool is reusable code, not just narrative

### Skill with Heavy Reference
```
pptx/
  SKILL.md       # Overview + workflows
  pptxgenjs.md   # 600 lines API reference
  ooxml.md       # 500 lines XML structure
  scripts/       # Executable tools
```
When: Reference material too large for inline
