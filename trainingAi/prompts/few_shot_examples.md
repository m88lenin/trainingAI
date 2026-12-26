# Few-shot Examples

## Example 1 - valid request

Input:
```text
The API must return 200 for valid requests.
```

Output:
```json
{"acceptance_criteria":[{"id":"AC-001","criterion":"The API returns HTTP 200 for valid requests.","testable":true,"source":"The API must return 200 for valid requests."}]}
```

## Example 2 - invalid request

Input:
```text
Invalid JSON must return HTTP 400.
```

Output:
```json
{"acceptance_criteria":[{"id":"AC-001","criterion":"Invalid JSON returns HTTP 400.","testable":true,"source":"Invalid JSON must return HTTP 400."}]}
```

## Example 3 - ambiguous request

Input:
```text
Make the endpoint fast.
```

Output:
```json
{"acceptance_criteria":[{"id":"AC-001","criterion":"The endpoint response-time target is not specified.","testable":false,"source":"Make the endpoint fast."}]}
```
