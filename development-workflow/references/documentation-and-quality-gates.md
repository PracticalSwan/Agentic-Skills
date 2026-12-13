# Documentation and Quality Gate Details

Documentation templates and release-quality checks moved from the main skill for progressive disclosure.

## Part 4: Documentation Standards

### Documentation Templates

#### Action Documentation
```markdown
### [TYPE] - [ACTION] - [TIMESTAMP]

**Objective**: [Goal being accomplished]

**Context**: [Current state, requirements, reference to prior steps]

**Decision**: [Approach chosen and rationale]

**Execution**: [Steps taken with parameters and commands]

**Output**: [Complete results, logs, metrics]

**Validation**: [Success verification and results]

**Next**: [Continuation plan to next action]
```

#### Decision Record
```markdown
### Decision - [TIMESTAMP]

**Decision**: [What was decided]

**Context**: [Situation and driving data]

**Options**:
- Option 1: [Description] - [Pros/Cons]
- Option 2: [Description] - [Pros/Cons]
- Option 3: [Description] - [Pros/Cons]

**Rationale**: [Why selected option is superior]

**Impact**: [Anticipated consequences]

**Review**: [Reassessment conditions]
```

#### Summary Formats

**Streamlined Action Log (for changelogs):**
`[TYPE][TIMESTAMP] Goal: [X] → Action: [Y] → Result: [Z] → Next: [W]`

**Quick Summary (for updates):**
**What**: [Brief description]
**Why**: [Context/rationale]
**How**: [Approach taken]
**Status**: [Current state]
**Next**: [Upcoming step]

---

## Dependency Management

- Pin the runtime, package manager, and critical libraries in the design doc before implementation starts.
- Record upgrade constraints, required codemods, and any package that needs special review because it changes build, auth, or persistence behavior.
- Prefer a small scheduled update cadence over infrequent large jumps so the test surface stays understandable.

## Vulnerability Scanning

- Run dependency scans as part of the normal quality gate, not only before release.
- Triage findings by exploitability and reachability instead of blindly applying every patch immediately.
- Track accepted risks with owners and revisit dates when a fix cannot ship in the current cycle.

## Accessibility Testing

- Add keyboard, focus-order, semantic HTML, and screen-reader expectations to the feature definition instead of treating accessibility as a polishing pass.
- Pair automated tooling such as axe or Playwright accessibility checks with manual review of the critical flows.
- Keep accessibility bugs inside the same Definition of Done as functional bugs for the feature.

## Internationalization (i18n) Considerations

- Identify translatable strings, locale-aware formatting, and right-to-left layout risks during planning.
- Keep UI copy, date or number formatting, and fallback language behavior outside hard-coded components.
- Verify overflow, truncation, and validation messages in at least one non-default locale before release.


## Part 5: Quality Gates

### Cross-Skill Gates

- Use [systematic-debugging](../../systematic-debugging/SKILL.md) when a build, test, or rollout gate fails and the root cause is not yet proven.
- Use [code-quality](../../code-quality/SKILL.md) when the feature works but the gate is blocked by maintainability, readability, duplication, or review-quality concerns.

### Definition of Done

```markdown
## Definition of Done (DoD)

### Development
- [ ] Code written and committed
- [ ] Code follows project style guide
- [ ] Code compiles without errors
- [ ] No console errors or warnings
- [ ] Self-review completed

### Testing
- [ ] Unit tests written and passing
- [ ] Integration tests written and passing
- [ ] Manual testing completed
- [ ] Edge cases identified and handled
- [ ] Test coverage meets project threshold (>80%)

### Documentation
- [ ] README updated if API changed
- [ ] API documentation updated
- [ ] Code comments added/updated
- [ ] User documentation updated if needed

### two-stage review (spec compliance first, then code quality)
- [ ] Pull request created
- [ ] At least one approval received
- [ ] All review comments addressed
- [ ] CI/CD pipeline passes
- [ ] Merged to appropriate branch

### Deployment
- [ ] Deployment tested in staging
- [ ] Smoke tests passed
- [ ] Performance validated
- [ ] Monitoring/alerting configured
- [ ] Rollback procedure documented
```

### Quality Checklist

```markdown
## Code Quality Checklist

### Functionality
- [ ] All acceptance criteria met
- [ ] Requirements from design document fulfilled
- [ ] Edge cases handled
- [ ] Error states handled gracefully

### Usability
- [ ] User-friendly error messages
- [ ] Clear feedback for actions
- [ ] Accessible (keyboard, screen reader)
- [ ] Responsive design verified

### Performance
- [ ] Meet performance requirements
- [ ] No memory leaks
- [ ] Efficient algorithms used
- [ ] Appropriate caching

### Security
- [ ] Input validation
- [ ] Output encoding (prevent XSS)
- [ ] Authentication/authorization implemented
- [ ] No sensitive data in logs
- [ ] Dependencies audited and up-to-date

### Maintainability
- [ ] Code is readable
- [ ] Good variable/function names
- [ ] Appropriate abstractions
- [ ] No code duplication
- [ ] Adequate comments

### Testing
- [ ] Unit tests for critical paths
- [ ] Integration tests for API
- [ ] E2E tests for user flows
- [ ] Tests are reliable and not flaky
```

---
