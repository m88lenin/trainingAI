# Prompt Evaluation Report

## Output schema

- 5 output samples in `prompt_outputs.jsonl`.
- All 5 samples have the required `acceptance_criteria` schema.
- Schema pass rate: **100%**.
- `acceptance_criteria_prompt.md` is loaded by the BA runtime.
- The demo workflow adds acceptance criteria to `requirement_analysis`.

## Robustness

- 7 robustness rows.
- 3 injection cases are sanitized.
- Normal, ambiguous and empty inputs are covered.
- Actual demo-provider execution is tested for every robustness row.

## Holdout

- 10 holdout prompts.
- The test requires at least 90% schema pass rate.
- Actual demo-provider holdout pass rate: **100%**.
- Baseline prompt holdout pass rate: **0%**.
- Current prompt improves the holdout pass rate by **100 percentage points**.
- The test calls `AgentContext.generate_acceptance_criteria()` and validates
  the returned schema rather than only checking dataset metadata.

Run:

```powershell
python -m pytest tests/test_prompt_eval.py tests/test_sanitizer.py tests/test_prompt_roles.py tests/test_workflow.py -q
```
