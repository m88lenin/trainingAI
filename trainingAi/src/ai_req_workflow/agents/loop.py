from dataclasses import dataclass
from typing import Callable, TypeVar


T = TypeVar("T")


@dataclass(frozen=True)
class AgentLoopResult:
    value: T
    attempts: int


def run_bounded_agent_loop(
    step: Callable[[], T],
    *,
    max_attempts: int,
    stop: Callable[[T], bool] | None = None,
) -> AgentLoopResult:
    """Run a bounded Agent step loop with explicit stop and failure behavior."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            value = step()
        except Exception as exc:
            last_error = exc
            continue
        if stop is None or stop(value):
            return AgentLoopResult(value=value, attempts=attempt)
    if last_error is not None:
        raise RuntimeError(
            f"Agent loop failed after {max_attempts} attempts"
        ) from last_error
    raise RuntimeError(
        f"Agent loop did not reach stop condition after {max_attempts} attempts"
    )
