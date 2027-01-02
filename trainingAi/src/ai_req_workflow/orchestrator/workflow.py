from langgraph.graph import END, START, StateGraph
import sqlite3
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from ai_req_workflow.agents.runtime import AgentRuntime
from ai_req_workflow.config import Settings
from ai_req_workflow.orchestrator.nodes import WorkflowNodes
from ai_req_workflow.orchestrator.state import WorkflowState


def build_graph(
    runtime: AgentRuntime,
    settings: Settings,
    checkpoint_path=None,
):
    graph = StateGraph(WorkflowState)
    nodes = WorkflowNodes(runtime, settings)

    graph.add_node("requirement_agent", nodes.requirement_agent)
    graph.add_node("codebase_agent", nodes.codebase_agent)
    graph.add_node("reconcile", nodes.reconcile)
    graph.add_node("requirement_review", nodes.requirement_review)
    graph.add_node("clarify", nodes.clarify)
    graph.add_node("architect", nodes.architect)
    graph.add_node("evaluate", nodes.evaluate)
    graph.add_node("proposal_review", nodes.proposal_review)
    graph.add_node("coder", nodes.coder)
    graph.add_node("reviewer", nodes.reviewer)
    graph.add_node("code_review", nodes.code_review)
    graph.add_node("write_output", nodes.write_output)
    graph.add_node("apply_output", nodes.apply_output)
    graph.add_node("complete", nodes.complete)

    graph.add_edge(START, "requirement_agent")
    graph.add_edge(START, "codebase_agent")
    graph.add_edge("requirement_agent", "reconcile")
    graph.add_edge("codebase_agent", "reconcile")
    graph.add_edge("reconcile", "requirement_review")
    graph.add_conditional_edges(
        "requirement_review",
        nodes.route_requirement_review,
        {"clarify": "clarify", "end": END},
    )
    graph.add_edge("clarify", "architect")
    graph.add_edge("architect", "evaluate")
    graph.add_edge("evaluate", "proposal_review")
    graph.add_conditional_edges(
        "proposal_review",
        nodes.route_proposal_review,
        {"coder": "coder", "end": END},
    )
    graph.add_edge("coder", "write_output")
    graph.add_edge("write_output", "reviewer")
    graph.add_edge("reviewer", "code_review")
    graph.add_conditional_edges(
        "code_review",
        nodes.route_code_review,
        {
            "apply": "apply_output",
            "coder": "coder",
            "end": END,
        },
    )
    graph.add_edge("apply_output", "complete")
    graph.add_edge("complete", END)
    if checkpoint_path is None:
        return graph.compile(checkpointer=MemorySaver())
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(
        str(checkpoint_path),
        check_same_thread=False,
    )
    saver = SqliteSaver(connection)
    return graph.compile(checkpointer=saver)


def run_graph(
    graph,
    initial: WorkflowState,
    thread_id: str,
    auto: bool = False,
    on_interrupt=None,
    on_answer=None,
) -> WorkflowState:
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke(initial, config)
    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        if on_interrupt:
            on_interrupt(payload, result)
        if auto:
            answer = (
                {"framework": "python", "test_command": "pytest"}
                if payload["kind"] == "clarification"
                else "approve"
            )
        else:
            if payload["kind"] == "clarification":
                print("Clarifying questions:")
                for question in payload["questions"]:
                    print(f"- {question}")
                answer = {"user_response": input("Answers: ").strip()}
            elif payload["kind"] == "requirement_review":
                print("Requirement and codebase analysis:")
                print(payload["requirement_analysis"])
                print(payload["codebase_analysis"])
                answer = input("Approve requirement context? [approve/reject]: ").strip().lower()
            elif payload["kind"] == "proposal_review":
                print("Proposal:")
                print(payload["proposal"])
                answer = input("Approve proposal? [approve/reject]: ").strip().lower()
            elif payload["kind"] == "code_review":
                print("Generated files:")
                print(payload["generated_files"])
                print("Verification:")
                print(payload["review"])
                answer = input(
                    "Approve apply / retry / reject? [approve/retry/reject]: "
                ).strip().lower()
            else:
                answer = input("Decision [approve/reject]: ").strip().lower()
        if on_answer:
            on_answer(payload, answer)
        result = graph.invoke(Command(resume=answer), config)
    return result


def invoke_graph(
    graph,
    initial: WorkflowState,
    thread_id: str,
) -> WorkflowState:
    config = {"configurable": {"thread_id": thread_id}}
    return graph.invoke(initial, config)


def get_graph_state(graph, thread_id: str) -> dict:
    config = {"configurable": {"thread_id": thread_id}}
    state = graph.get_state(config)
    return {
        "values": state.values,
        "next": list(state.next),
        "tasks": [
            {
                "name": task.name,
                "interrupts": [
                    interrupt.value for interrupt in task.interrupts
                ],
            }
            for task in state.tasks
        ],
    }


def resume_graph(
    graph,
    thread_id: str,
    answer,
) -> WorkflowState:
    config = {"configurable": {"thread_id": thread_id}}
    return graph.invoke(Command(resume=answer), config)
