---
name: tech-proposal
trigger: proposal|architect|technical design|plan|suggest files|create and modify
version: 1.0.0
release: local-demo
source: local-project
allowed-tools: read,state,interrupt
---

# Technical Proposal

## Trigger
Run after clarification answers are stored and before the approval gate.

## Workflow
1. Combine approved requirements, codebase conventions, and answers.
2. Produce overview, architecture, files to create/modify, test plan, coverage, and risks.
3. Pass the proposal to the evaluator.
4. Stop at approval gate until the user approves or rejects.

## Test cases
- `test_tech_proposal_skill_trigger` verifies trigger matching.
- `test_workflow_auto` verifies proposal and evaluation are present.

## Release
This local release is suitable for demo. It is versioned in frontmatter and loaded by the orchestrator.
