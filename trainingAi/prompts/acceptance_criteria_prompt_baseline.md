# Baseline Acceptance Criteria Prompt

## System

Extract acceptance criteria from the requirement.
Return a useful response.

## Few-shot

Input:
```text
The API must return 200 for valid requests.
```

Output:
```json
{
  "acceptance_criteria": [
    {
      "id": "AC-001",
      "criterion": "The API returns HTTP 200 for valid requests.",
      "testable": true,
      "source": "The API must return 200 for valid requests."
    }
  ]
}
```

## User DATA

```text
{requirement_text}
```

## Output schema

```json
{
  "acceptance_criteria": "list"
}
```
