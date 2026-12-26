import json
from .base import LLMResult


class DemoProvider:
    """Deterministic offline provider for repeatable demo and tests."""

    def generate(self, system: str, few_shot: str, user: str) -> LLMResult:
        if "Extract acceptance criteria from the requirement." in system:
            payload = {"status": "ok", "message": "Baseline response"}
        elif "You are a requirement analysis assistant." in system:
            requirement = user.strip()
            if not requirement:
                criteria = []
            else:
                ambiguous = "fast" in requirement.lower() or "quick" in requirement.lower()
                criteria = [
                    {
                        "id": "AC-001",
                        "criterion": (
                            "The requirement is not specific enough to test."
                            if ambiguous
                            else requirement.rstrip(".")
                        ),
                        "testable": not ambiguous,
                        "source": requirement,
                    }
                ]
            payload = {"acceptance_criteria": criteria}
        elif "You are the Requirement & RAG Analyst" in system:
            payload = {
                "functional_requirements": [
                    "Read a requirement document",
                    "Generate code and tests in the output sandbox",
                ],
                "non_functional_requirements": ["Run locally", "Keep secrets out of logs"],
                "ambiguities": ["Confirm exact target framework and test command"],
                "missing_edge_cases": ["Invalid input", "Permission-denied writes"],
                "clarifying_questions": [
                    "Which target framework should the generated code use?",
                    "Which test command is expected?",
                ],
                "cited_sources": [],
            }
        elif "You are the Codebase Explorer" in system:
            payload = {
                "framework": "Python / FastAPI",
                "conventions": ["Use type hints", "Add pytest tests"],
                "relevant_files": ["app.py", "tests/test_app.py"],
                "dependencies": ["fastapi", "pytest"],
                "affected_modules": ["app.py"],
                "flow": "HTTP request -> FastAPI handler -> response",
                "risks": [],
            }
        elif "You are the Solution Architect" in system:
            payload = {
                "overview": "Implement the approved requirement in a small local module.",
                "architecture": "CLI -> orchestrator -> agents -> sandboxed MCP write",
                "files_to_create": ["output_code/solution.py", "output_code/test_solution.py"],
                "files_to_modify": [],
                "test_plan": ["Run unit tests", "Verify invalid input handling"],
                "requirement_coverage": ["Requirement captured in proposal"],
                "risks": ["Generated code may need framework-specific adjustment"],
                "impact_analysis": [
                    {
                        "module": "app.py",
                        "dependency": "fastapi",
                        "affected_flow": "HTTP endpoint handling",
                        "evidence": "Existing FastAPI app and health endpoint",
                    }
                ],
            }
        elif "You are the Proposal Evaluator" in system:
            payload = {
                "passed": True,
                "coverage": ["Functional requirements covered"],
                "missing_items": [],
                "score": 1.0,
            }
        elif "You are the Coder" in system:
            payload = {
                "files": {
                    "solution.py": (
                        "def normalize_requirement(text: str) -> str:\n"
                        "    \"\"\"Return a normalized local requirement string.\"\"\"\n"
                        "    if not isinstance(text, str):\n"
                        "        raise TypeError('text must be a string')\n"
                        "    return text.strip()\n"
                    ),
                    "test_solution.py": (
                        "from solution import normalize_requirement\n\n"
                        "def test_normalize_requirement():\n"
                        "    assert normalize_requirement('  hello  ') == 'hello'\n"
                        "    assert normalize_requirement('') == ''\n"
                    ),
                },
                "change_rationale": {},
            }
        elif "You are the Reviewer" in system:
            payload = {
                "passed": True,
                "issues": [],
                "suggested_fixes": [],
                "evidence": [],
            }
        else:
            payload = {"status": "ok", "message": "Demo provider response"}
        text = json.dumps(payload, ensure_ascii=False)
        return LLMResult(text=text, input_tokens=len(user.split()), output_tokens=len(text.split()))

