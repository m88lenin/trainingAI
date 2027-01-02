from ai_req_workflow.agents.subagent_executor import (
    SubagentExecutor,
    SubagentRequest,
)


class Trace:
    def __init__(self):
        self.events = []

    def record(self, event: str, **details) -> None:
        self.events.append((event, details))


def test_subagent_executor_completes_with_contract():
    trace = Trace()
    executor = SubagentExecutor(trace)
    result = executor.delegate(
        SubagentRequest(
            name="reviewer",
            input_data={
                "files": {"solution.py": "print('ok')"},
                "requirement": {"functional_requirements": ["Print ok"]},
            },
        ),
        lambda: (
            {
                "passed": True,
                "issues": [],
                "evidence": [],
            },
            10,
        ),
    )
    assert result.status == "completed"
    assert result.tokens == 10
    assert any(event == "subagent_started" for event, _ in trace.events)
    assert any(event == "subagent_completed" for event, _ in trace.events)


def test_subagent_executor_returns_explicit_fallback_on_failure():
    trace = Trace()
    executor = SubagentExecutor(trace)
    result = executor.delegate(
        SubagentRequest(
            name="coder",
            input_data={
                "proposal": {},
                "feedback": {},
                "requirement": {},
            },
        ),
        lambda: (_ for _ in ()).throw(RuntimeError("forced failure")),
    )
    assert result.status == "fallback"
    assert result.output_data["subagent_status"] == "fallback"
    assert result.error == "forced failure"
    assert any(event == "subagent_failed" for event, _ in trace.events)
