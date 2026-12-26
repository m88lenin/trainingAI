# Skill Trigger Evaluation

The labeled set contains 20 prompts:

- 9 positive `clarify-requirement`
- 6 positive `tech-proposal`
- 5 negative `none`

Run:

```powershell
python -m pytest tests/test_skill_trigger_eval.py -q
```

The test computes precision, recall, and false-positive rate. The pass threshold
is 0.90 for precision and recall, with no more than 0.10 false positives.

Latest evaluation result:

```json
{
  "prompts": 20,
  "precision": 1.0,
  "recall": 1.0,
  "false_positive": 0.0
}
```
