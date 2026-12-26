# Module 1 — Prompt & Skill Submission

## Agent role mapping

The mock project applies Module 1 evidence to three role-specific agents:

| Agent | Project implementation | Role Skill |
|---|---|---|
| BA | `RequirementAnalystAgent` | `skills/business-analyst/SKILL.md` |
| Coder | `CoderAgent` | `skills/coder/SKILL.md` |
| Tester | `ReviewerAgent` | `skills/tester/SKILL.md` |

`AgentContext.generate()` loads the matching role Skill, adds its contract to
the system channel, uses its role-specific few-shot, and sanitizes nested
untrusted DATA before provider calls.

## P01 — Instruction & context design

- Prompt: [acceptance_criteria_prompt.md](prompts/acceptance_criteria_prompt.md)
- Baseline prompt: [acceptance_criteria_prompt_baseline.md](prompts/acceptance_criteria_prompt_baseline.md)
- 5 output samples: [prompt_outputs.jsonl](evals/prompt_outputs.jsonl)
- Prompt role separation: [test_prompt_roles.py](tests/test_prompt_roles.py)
- Runtime prompt assembly: [agents/base.py](src/ai_req_workflow/agents/base.py)
- Runtime prompt loader: [prompts/templates.py](src/ai_req_workflow/prompts/templates.py)
- BA integration: [requirement_analyst.py](src/ai_req_workflow/agents/requirement_analyst.py)
- BA role Skill: [business-analyst/SKILL.md](skills/business-analyst/SKILL.md)
- Coder role Skill: [coder/SKILL.md](skills/coder/SKILL.md)
- Tester role Skill: [tester/SKILL.md](skills/tester/SKILL.md)

## P02 — Few-shot examples

- Few-shot cases: [few_shot_examples.md](prompts/few_shot_examples.md)
- Runtime few-shot: [agents/base.py](src/ai_req_workflow/agents/base.py)
- Test: [test_prompt_eval.py](tests/test_prompt_eval.py)
- Role-specific few-shot tests: [test_prompt_roles.py](tests/test_prompt_roles.py)

## P03 — Prompt robustness

- Robustness/holdout dataset: [prompt_robustness.jsonl](evals/prompt_robustness.jsonl)
- Holdout dataset: [prompt_holdout.jsonl](evals/prompt_holdout.jsonl)
- Evaluation report: [prompt_eval_report.md](evals/prompt_eval_report.md)
- Sanitizer: [input_sanitizer.py](src/ai_req_workflow/guardrails/input_sanitizer.py)
- Prompt DATA sanitizer: `sanitize_prompt_data()` in [input_sanitizer.py](src/ai_req_workflow/guardrails/input_sanitizer.py)
- Tests: [test_sanitizer.py](tests/test_sanitizer.py), [test_prompt_roles.py](tests/test_prompt_roles.py), [test_prompt_eval.py](tests/test_prompt_eval.py)
- Actual demo-provider evaluation: [test_prompt_eval.py](tests/test_prompt_eval.py)

## S01 — Agent Skill anatomy

- [clarify-requirement/SKILL.md](skills/clarify-requirement/SKILL.md)
- [tech-proposal/SKILL.md](skills/tech-proposal/SKILL.md)
- [business-analyst/SKILL.md](skills/business-analyst/SKILL.md)
- [coder/SKILL.md](skills/coder/SKILL.md)
- [tester/SKILL.md](skills/tester/SKILL.md)
- Skill loader: [skills/runtime.py](src/ai_req_workflow/skills/runtime.py)

## S03 — Skill testing & safety

- [test_skills.py](tests/test_skills.py)
- [test_skill_security.py](tests/test_skill_security.py)
- [skills/security.py](src/ai_req_workflow/skills/security.py)
- Role Skill runtime test: [test_agent_role_skills.py](tests/test_agent_role_skills.py)

## S04 — Description & trigger engineering

- 20 labeled prompts: [skill_trigger_labels.jsonl](evals/skill_trigger_labels.jsonl)
- Metrics: [trigger_metrics.md](evals/trigger_metrics.md)
- Test: [test_skill_trigger_eval.py](tests/test_skill_trigger_eval.py)
- Role Skill trigger/permission test: [test_agent_role_skills.py](tests/test_agent_role_skills.py)

## S05 — Skill runtime, tools & permissions

- Permission enforcement: [skills/runtime.py](src/ai_req_workflow/skills/runtime.py)
- Test: [test_skill_permissions.py](tests/test_skill_permissions.py)
- Role permission test: [test_agent_role_skills.py](tests/test_agent_role_skills.py)

## S06 — Skill workflow & feedback loop

- Executable workflow: [skills/workflow.py](src/ai_req_workflow/skills/workflow.py)
- Feedback test: [test_skill_feedback_loop.py](tests/test_skill_feedback_loop.py)
- One run trace: [skill_feedback_loop_trace.json](evidence/skill_feedback_loop_trace.json)
- Latest actual workflow trace: [module1_workflow_trace.json](evidence/module1_workflow_trace.json)
- Role workflow test: [test_agent_role_skills.py](tests/test_agent_role_skills.py)

## S07 — Distribution & lifecycle

- Manifest: [skills/manifest.json](skills/manifest.json)
- Release checklist: [RELEASE.md](RELEASE.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)
- Lifecycle test: [test_skill_lifecycle.py](tests/test_skill_lifecycle.py)
