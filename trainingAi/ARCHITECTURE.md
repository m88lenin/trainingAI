# Architecture & Roadmap Mapping

## Runtime flow

```text
CLI / Harness
  -> LangGraph Orchestrator
     -> Phase 1: Requirement Analyst + Codebase Explorer (parallel, isolated)
     -> Reconciliation
     -> Phase 2: Clarify skill + human interrupt
     -> Phase 3: Architect skill -> Evaluator -> approval interrupt
     -> Phase 4: Coder -> Reviewer -> retry loop -> sandbox write
  -> JSON trace
```

## LangGraph module design

LangGraph is implemented in `orchestrator/workflow.py`. Its responsibility is
only to connect nodes and route state. Node behavior is in
`orchestrator/nodes.py`, while the shared state contract is in
`orchestrator/state.py`.

| Node | System responsibility | LLM capability | State in -> out | MCP / Skill / Guardrail |
|---|---|---|---|---|
| Requirement Analyst | Sanitize and analyze requirement | Structured JSON extraction | `requirement_path` -> `requirement_analysis` | Guardrail + `docs-rag-mcp` |
| Codebase Explorer | Scan workspace conventions | Structured codebase analysis | none -> `codebase_analysis` | `filesystem-read-mcp` |
| Reconcile | Compare requirement and codebase | Deterministic aggregation | 2 analyses -> `reconciled` | None |
| Clarify | Ask missing questions | Human-in-the-loop | `reconciled` -> `clarification_answers` | `clarify-requirement` Skill |
| Solution Architect | Create proposal | Structured design generation | reconciled + answers -> `proposal` | `tech-proposal` Skill |
| Evaluator | Check requirement coverage | Structured evaluation | proposal + requirement -> `evaluation` | None |
| Approval | Request user decision | Human-in-the-loop | proposal + evaluation -> `approval` | None |
| Coder | Generate code/tests | Code generation | proposal -> `generated_files` | `filesystem-write-mcp` |
| Reviewer | Review code against requirement | Structured evaluation | files + requirement -> `review` | None |
| Write Output | Persist approved files | No LLM | generated files -> written files/status | `filesystem-write-mcp` |

## Backend API execution

`api/app.py` exposes `POST /api/workflows` and `GET /health`.

- The endpoint accepts a UTF-8 requirement document as multipart upload.
- `target_root` selects the real backend codebase to read and write.
- `target_root` is configured as both the Codebase Explorer context root and
  the filesystem-write MCP sandbox.
- The API creates a run-specific requirement file, invokes the LangGraph graph,
  and returns trace, evaluation, written files, and verification evidence.

The API is intentionally interrupt-driven:

1. `requirement_review` pauses after requirement/codebase reconciliation.
2. `clarification` pauses for user answers.
3. `proposal_review` pauses before coding.
4. `code_review` pauses after staging and real verification.
5. `decision=approve` at code review invokes `apply_output`.

The Coder writes generated files to `.staging/<run_id>` through
`filesystem-write-mcp`. The Reviewer runs compile/pytest in that staging root.
The apply tool is a separate MCP operation that writes only after the final
approval and only inside `target_root`.

## Evidence-first review

Every Agent interrupt carries an `evidence` array. Each evidence item has:

- `source`: requirement, RAG, codebase, generated code, or verification source.
- `line_start` / `line_end`: exact source range when available.
- `claim`: why this evidence supports the Agent output.
- `excerpt`: short source excerpt for fast validation.
- `kind`: requirement, rag, codebase, proposal_basis, generated_code,
  review_target, or verification.

The UI renders evidence as expandable cards before approval. Requirement
review shows BRD/RAG evidence, proposal review shows requirement/codebase
basis and impact analysis, and code review shows generated file lines plus
compile/pytest evidence.

The Codebase Explorer no longer stops at 20 files. It lists all supported
files in `target_root` and reads each file into the Agent context.

The Reviewer now runs actual checks in the selected output root:

- `python -m compileall -q .`
- `python -m pytest -q`

A failed compile/test check makes `review.passed` false and routes back to
Coder until `max_retries` or the other guardrails are reached.

The Agent modules are separated under `agents/`:

- `requirement_analyst.py`
- `codebase_explorer.py`
- `solution_architect.py`
- `evaluator.py`
- `coder.py`
- `reviewer.py`

Each module declares its own system prompt and input/output contract. Shared
provider, gateway, and trace dependencies are injected through `AgentContext`.

## Roadmap mapping

| Roadmap | Applied feature | MCP / Agent / file | Evidence |
|---|---|---|---|
| G1 Prompting P01-P03 | Acceptance prompt loading, global + Agent-specific system roles, few-shot, user DATA separation, injection sanitization | `prompts/templates.py`, `agents/base.py`, `agents/*`, `guardrails/input_sanitizer.py` | `tests/test_prompt_eval.py`; `tests/test_prompt_roles.py`; `tests/test_sanitizer.py` |
| G1 Role-specific Prompting | BA/Coder/Tester role contracts, role few-shot, nested DATA sanitization | `skills/business-analyst/SKILL.md`, `skills/coder/SKILL.md`, `skills/tester/SKILL.md`, `agents/base.py` | `tests/test_prompt_roles.py`; `tests/test_agent_role_skills.py` |
| LLM Provider | Demo, Ollama, or Gemini AI Studio provider selection | `providers/gemini.py`, `providers/factory.py`, `harness/main.py` | `tests/test_gemini_provider.py` |
| G2 Skills S01-S07 | Two versioned skill lifecycles | `skills/clarify-requirement/SKILL.md`, `skills/tech-proposal/SKILL.md` | `tests/test_skills.py`; `skill_trigger` trace events |
| G2 Role Skills S01-S07 | Versioned BA/Coder/Tester role skills with trigger, tools, workflow and lifecycle metadata | `skills/business-analyst/SKILL.md`, `skills/coder/SKILL.md`, `skills/tester/SKILL.md`, `skills/manifest.json` | `tests/test_agent_role_skills.py`; `tests/test_skill_lifecycle.py` |
| Skill Security | Static fail-closed scan, source metadata, allowed-tools | `skills/security.py`, `skills/runtime.py` | `tests/test_skill_security.py` |
| G3 Tool & MCP T01-T03 | Explicit tool schemas, three-server architecture registry, strict read/write/target permissions | `mcp_servers/tool_registry.py`; `mcp_servers/*_server.py`; `mcp_servers/gateway.py` | `tests/test_mcp_schemas.py`; `tests/test_mcp_architecture.py`; `tests/test_mcp_permissions.py`; trace `tool_call` events |
| G4 Agent A01-A08 | Bounded loop, state, guardrails, observability, real compile/pytest verification | `agents/*`, `orchestrator/workflow.py`, `observability/trace_logger.py` | `trace_<run>.json`, verification checks |
| G6 Orchestrator O01-O03 | Review gates, interrupt/resume, staged apply after approval | `api/app.py`, `orchestrator/workflow.py`, `orchestrator/nodes.py` | API interrupt payloads + trace |
| G5 Multi-agent M01-M03 | Parallel requirement/codebase branches, reconciliation | `orchestrator/workflow.py` START branches + `reconcile` node | Trace `agent_step` and `result_reconciliation` |
| G6 Orchestrator O01-O03 | Central 4-phase flow, budgets, evaluator, aggregation | `orchestrator/workflow.py` | Trace budget/evaluation events |
| G7/G8 Workflow/Harness W01-W03,H01-H02 | CLI entrypoint and graceful error handling | `main.py`, `harness/main.py` | Run `python main.py --req sample_req.md --auto` |
| G9 RAG R01-R02 | Retrieve, cite source, abstain | `rag/local_rag.py`, `mcp_servers/docs_rag_server.py` | `tests/test_rag.py`; `rag_hits` in analysis |

## MCP permissions

- `docs-rag-mcp`: read-only knowledge directory, `search_knowledge_base`.
- `filesystem-read-mcp`: read-only whitelist for `requirements/` and the
  selected backend target root.
- `filesystem-write-mcp`: `write_text` only under staging/output sandbox;
  `apply_text` only under the selected backend target root.
- Traversal and resolved symlink escape are rejected.

`tool_registry.py` is the explicit T01 schema catalog and T02 architecture
manifest. `MCPGateway` validates arguments and routes every tool to the
expected server before invoking FastMCP. `gateway.permissions()` exposes the
configured read roots, staging sandbox and approved target root for audit.

## Prompt role separation

`AgentContext.generate()` combines the global safety system prompt with the
Agent-specific system prompt and sends it through the provider's `system`
channel. The `few_shot` channel contains examples, while `user` contains only
the current `DATA` payload.

Each Agent module owns its role prompt:

- Requirement Analyst
- Codebase Explorer
- Solution Architect
- Evaluator
- Coder
- Reviewer

The Agent role prompt is never concatenated into the user DATA string.
`tests/test_prompt_roles.py` verifies that role instructions are present in
the system channel and absent from the user channel.

## Skill security boundary

`load_skill()` scans the complete `SKILL.md` text before returning a Skill.
HIGH_RISK and SUSPICIOUS findings reject the skill. The scan is read-only and
does not execute scripts or connect to the network.

Project skills declare:

- `source: local-project`
- `allowed-tools: read,state,interrupt`

The report in the user's security notice was not treated as proof of malware.
The local scan uses behavior-based static indicators and records evidence.

## Agent responsibilities

- Requirement & RAG Analyst: sanitize requirement, retrieve local evidence, extract requirements.
- Codebase Explorer: list/read workspace files in a separate graph branch.
- Solution Architect: combine reconciled facts and clarification answers.
- Evaluator: verify proposal coverage.
- Coder: generate files and write only through the sandbox MCP.
- Reviewer: verify generated files and trigger bounded retry.

## State, budgets and failures

LangGraph stores workflow state per thread. The orchestrator tracks `step_count`, `token_count`, `retry_count`, and `started_at`. `max_steps`, `max_retries`, and `timeout_seconds` are in `Settings`. Errors are recorded in JSON trace and returned by the CLI without a success-shaped fallback.

