---
name: clarify-requirement
trigger: clarify|requirement|ambigu|missing edge|edge case
version: 1.0.0
release: local-demo
source: local-project
allowed-tools: read,state,interrupt
---

# Clarify Requirement

## Trigger
Run after Phase 1 reconciliation when requirements contain ambiguities or missing edge cases.

## Workflow
1. Read reconciled requirement and codebase findings.
2. Produce questions grouped by Functional, Non-functional, Ambiguities, and Missing Edge Cases.
3. Pause for human answers.
4. Store answers in workflow state.

## Test cases
- `test_clarify_skill_trigger` verifies trigger matching.
- `test_workflow_auto` verifies answers are stored and execution resumes.

## Release
This local release is suitable for demo. It is versioned in frontmatter and loaded by the orchestrator.

