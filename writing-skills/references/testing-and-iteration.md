# Skill Testing and Iteration

Detailed testing, rationalization handling, and iteration guidance moved from the entrypoint for progressive disclosure.

## Testing All Skill Types

Different skill types need different test approaches:

### Discipline-Enforcing Skills (rules/requirements)

**Examples:** TDD, verification-before-completion, designing-before-coding

**Test with:**
- Academic questions: Do they understand the rules?
- Pressure scenarios: Do they comply under stress?
- Multiple pressures combined: time + sunk cost + exhaustion
- Identify rationalizations and add explicit counters

**Success criteria:** Agent follows rule under maximum pressure

### Technique Skills (how-to guides)

**Examples:** systematic-debugging, test-driven-development, documentation-verification

**Test with:**
- Application scenarios: Can they apply the technique correctly?
- Variation scenarios: Do they handle edge cases?
- Missing information tests: Do instructions have gaps?

**Success criteria:** Agent successfully applies technique to new scenario

### Pattern Skills (mental models)

**Examples:** reducing-complexity, information-hiding concepts

**Test with:**
- Recognition scenarios: Do they recognize when pattern applies?
- Application scenarios: Can they use the mental model?
- Counter-examples: Do they know when NOT to apply?

**Success criteria:** Agent correctly identifies when/how to apply pattern

### Reference Skills (documentation/APIs)

**Examples:** API documentation, command references, library guides

**Test with:**
- Retrieval scenarios: Can they find the right information?
- Application scenarios: Can they use what they found correctly?
- Gap testing: Are common use cases covered?

**Success criteria:** Agent finds and correctly applies reference information

## Common Rationalizations for Skipping Testing

| Excuse | Reality |
|--------|---------|
| "Skill is obviously clear" | Clear to you ≠ clear to other agents. Test it. |
| "It's just a reference" | References can have gaps, unclear sections. Test retrieval. |
| "Testing is overkill" | Untested skills have issues. Always. 15 min testing saves hours. |
| "I'll test if problems emerge" | Problems = agents can't use skill. Test BEFORE deploying. |
| "Too tedious to test" | Testing is less tedious than debugging bad skill in production. |
| "I'm confident it's good" | Overconfidence guarantees issues. Test anyway. |
| "Academic review is enough" | Reading ≠ using. Test application scenarios. |
| "No time to test" | Deploying untested skill wastes more time fixing it later. |

**All of these mean: Test before deploying. No exceptions.**

## Bulletproofing Skills Against Rationalization

Use prohibition-based bulletproofing only when a baseline test shows that an
agent knows a rule but skips it under pressure. For output-shape or omission
failures, use the positive recipe or structural contract in the main skill's
**Match the Form to the Failure** section.

Skills that enforce discipline (like TDD) need to resist rationalization. Agents are smart and will find loopholes when under pressure.

**Psychology note:** Understanding WHY persuasion techniques work helps you apply them systematically. See persuasion-principles.md for research foundation (Cialdini, 2021; Meincke et al., 2025) on authority, commitment, scarcity, social proof, and unity principles.

### Close Every Loophole Explicitly

Don't just state the rule - forbid specific workarounds:

<Bad>
```markdown
Write implementation before the baseline test? Do not publish it; preserve the
current baseline and restart the test-first cycle in task-owned working files.
```
</Bad>

<Good>
```markdown
Write implementation before the baseline test? Do not publish it. Preserve the
existing baseline and restart in task-owned working files.

**No exceptions:**
- Don't keep it as "reference"
- Don't "adapt" it while writing tests
- Keep any draft separate from the preserved baseline
- Do not overwrite or remove user-owned files to satisfy the rule
```
</Good>

### Address "Spirit vs Letter" Arguments

Add foundational principle early:

```markdown
**Violating the letter of the rules is violating the spirit of the rules.**
```

This cuts off entire class of "I'm following the spirit" rationalizations.

### Build Rationalization Table

Capture rationalizations from baseline testing (see Testing section below). Every excuse agents make goes in the table:

```markdown
| Excuse | Reality |
|--------|---------|
| "Too simple to test" | Simple code breaks. Test takes 30 seconds. |
| "I'll test after" | Tests passing immediately prove nothing. |
| "Tests after achieve same goals" | Tests-after = "what does this do?" Tests-first = "what should this do?" |
```

### Create Red Flags List

Make it easy for agents to self-check when rationalizing:

```markdown
## Red Flags - STOP and Start Over

- Code before test
- "I already manually tested it"
- "Tests after achieve the same purpose"
- "It's about spirit not ritual"
- "This is different because..."

**All of these mean: stop the unverified change, preserve the known baseline,
and restart the test-first cycle in a separate, task-owned draft.**
```

### Update CSO for Violation Symptoms

Add violation symptoms to the skill's `description` field:

```yaml
description: Use when implementing any feature or bug fix before writing implementation code.
```

## RED-GREEN-REFACTOR for Skills

Follow the TDD cycle:

### RED: Write Failing Test (Baseline)

Run pressure scenario with subagent WITHOUT the skill. Document exact behavior:
- What choices did they make?
- What rationalizations did they use (verbatim)?
- Which pressures triggered violations?

This is "watch the test fail" - you must see what agents naturally do before writing the skill.

### GREEN: Write Minimal Skill

Write skill that addresses those specific rationalizations. Don't add extra content for hypothetical cases.

Run same scenarios WITH skill. Agent should now comply.

### REFACTOR: Close Loopholes

Agent found new rationalization? Add explicit counter. Re-test until bulletproof.

### Micro-Test Wording Before Full Scenarios

Before a costly pressure test, check behavior-shaping wording with fresh
contexts. Use an authorized model API or the active client's subagent tool when
available; otherwise record that this check was unavailable.

1. Test the full realistic context, not the sentence in isolation.
2. Include a no-guidance control. If it does not show the failure, stop and do
   not add guidance for that failure.
3. Use at least five runs per wording variant when feasible; a single response
   is not reliable evidence.
4. Read each flagged result manually to separate actual failures from quoted
   examples or template echoes.
5. Track variance. Divergent interpretations indicate the wording needs work.

Micro-tests check wording; they do not replace pressure scenarios for
discipline-enforcing skills.

See [testing-skills-with-subagents.md](../testing-skills-with-subagents.md) for:
- How to write pressure scenarios
- Pressure types (time, sunk cost, authority, exhaustion)
- Plugging holes systematically
- Meta-testing techniques

<!-- MCP:START -->

<!-- PORTABILITY:START -->

## Skill Creation Checklist (TDD Adapted)

Create a checklist appropriate to the task. Use a todo tool only when the
active client provides one and the task benefits from tracking separate items.

**RED Phase - Write Failing Test:**
- [ ] Create pressure scenarios (3+ combined pressures for discipline skills)
- [ ] Run scenarios WITHOUT skill - document baseline behavior verbatim
- [ ] Identify patterns in rationalizations/failures

**GREEN Phase - Write Minimal Skill:**
- [ ] `name` uses lowercase letters, digits, and single hyphens, matches the folder, and is at most 64 characters
- [ ] YAML frontmatter follows the Agent Skills specification and catalog rules
- [ ] `description` is at most 1,024 characters, starts with "Use when...", states triggers and symptoms only, and is third person
- [ ] Keywords throughout for search (errors, symptoms, tools)
- [ ] Clear overview with core principle
- [ ] Address specific baseline failures identified in RED
- [ ] Choose a prohibition, recipe, structural slot, or conditional that matches the failure type
- [ ] Micro-test behavior-shaping wording against a no-guidance control; use 5+ runs per variant when feasible
- [ ] Code is inline or linked to a local supporting file
- [ ] One excellent example (not multi-language)
- [ ] Run scenarios WITH skill - verify agents now comply

**REFACTOR Phase - Close Loopholes:**
- [ ] Identify NEW rationalizations from testing
- [ ] Add explicit counters (if discipline skill)
- [ ] Build rationalization table from all test iterations
- [ ] Create red flags list
- [ ] Re-test until bulletproof

**Quality Checks:**
- [ ] Small flowchart only if decision non-obvious
- [ ] Quick reference table
- [ ] Common mistakes section
- [ ] No narrative storytelling
- [ ] Supporting files only for tools or heavy reference

**Deployment:**
- [ ] Follow the source repository's validation, sync, and publication rules; do not assume commit or push is authorized
- [ ] Consider contributing back via PR (if broadly useful)
