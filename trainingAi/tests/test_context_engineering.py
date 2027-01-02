from ai_req_workflow.agents.context_engineering import (
    prune_codebase_context,
    prune_context,
    scoped_context,
)
from ai_req_workflow.agents.base import AgentContext
from ai_req_workflow.providers.base import LLMResult
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RecordingProvider:
    def __init__(self):
        self.user = ""

    def generate(self, system: str, few_shot: str, user: str) -> LLMResult:
        self.user = user
        return LLMResult(
            text='{"files": {}, "change_rationale": {}}',
            input_tokens=1,
            output_tokens=1,
        )


class RecordingTrace:
    def record(self, event: str, **details) -> None:
        pass


def test_prune_context_keeps_latest_tool_result_and_removes_old():
    result = prune_context(
        {
            "tool_results": [
                {"result": "old"},
                {"result": "latest"},
            ],
            "old_rag_hits": [{"text": "old"}],
            "old_review_feedback": {"issues": ["old"]},
        }
    )
    assert result.data["tool_results"] == [{"result": "latest"}]
    assert "old_rag_hits" not in result.data
    assert "old_review_feedback" not in result.data
    assert "old_tool_results" in result.removed_items


def test_scoped_context_only_keeps_required_fields():
    result = scoped_context(
        {
            "proposal": {"overview": "proposal"},
            "review_feedback": {"issues": ["missing test"]},
            "old_chat_history": ["do not include"],
        },
        required_fields=("proposal", "review_feedback"),
    )
    assert set(result.data) == {"proposal", "review_feedback"}
    assert result.after_tokens < result.before_tokens


def test_codebase_context_is_capped():
    contents = [
        {"path": f"file-{index}.py", "text": "x" * 5000}
        for index in range(10)
    ]
    result = prune_codebase_context(
        contents,
        max_files=3,
        max_chars_per_file=100,
    )
    assert len(result.data["contents"]) == 3
    assert all(len(item["text"]) <= 100 + len("...[TRUNCATED]") for item in result.data["contents"])
    assert result.after_tokens < result.before_tokens


def test_context_budget_truncates_nested_large_values():
    result = prune_context(
        {
            "proposal": {
                "overview": "x" * 5000,
                "impact": [{"evidence": "y" * 5000}],
            }
        },
        max_context_tokens=80,
    )
    assert result.after_tokens <= 80
    assert "context_budget_applied" in result.removed_items


def test_coder_scoped_context_contains_requirement(tmp_path: Path):
    provider = RecordingProvider()
    context = AgentContext(
        root=ROOT,
        target_root=tmp_path,
        output_root=tmp_path,
        provider=provider,
        gateway=None,
        trace=RecordingTrace(),
    )
    context.generate_scoped(
        {
            "proposal": {"overview": "proposal"},
            "review_feedback": {"issues": []},
            "requirement": {"functional_requirements": ["Build API"]},
        },
        agent="coder",
        agent_system_prompt="You are the Coder.",
        required_fields=("proposal", "review_feedback", "requirement"),
    )
    assert "Build API" in provider.user
