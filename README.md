# AI Requirement-to-Code Local Mock Project

Project mẫu end-to-end để học và demo AI Agent Engineering bằng Python,
LangGraph, MCP, RAG và Agent Skill.

Project minh họa:

- Prompt engineering và schema validation.
- Agent Skill anatomy, trigger, permission và lifecycle.
- MCP tools cho RAG, đọc project và ghi file.
- BA, Coder và Tester Agent.
- Human-in-the-loop review gates.
- Code generation, compile và pytest verification.
- Apply code vào backend project chỉ sau khi người dùng approve cuối cùng.

---

## 1. Yêu cầu

- Windows 10/11 hoặc môi trường Python tương tự.
- Python 3.10 trở lên.
- PowerShell.
- Git nếu muốn clone project.

Nếu dùng Gemini, cần Gemini API key.

Nếu dùng Ollama, cần cài Ollama và tải model.

Nếu chỉ muốn demo offline, không cần API key hoặc Ollama.

---

## 2. Cài đặt

Mở PowerShell tại thư mục project:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

Kiểm tra:

```powershell
python -m pytest
```

Nếu PowerShell chặn activate script:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

---

## 3. Chạy nhanh bằng Mock Provider

Mock Provider là deterministic và offline:

```powershell
python main.py --req sample_req.md --provider demo --auto
```

Lệnh này:

1. Đọc `requirements/sample_req.md`.
2. Chạy BA, Codebase Explorer, Architect, Coder và Tester.
3. Tạo code trong staging.
4. Chạy compile và pytest.
5. Apply code vào `workspace/` sau final approval.
6. Ghi trace vào `logs/trace_<run_id>.json`.

Không cần API key.

---

## 4. Chạy Web UI

Khởi động API:

```powershell
uvicorn ai_req_workflow.api.app:app --reload
```

Mở:

```text
http://127.0.0.1:8000/ui/
```

Trong UI:

1. Upload requirement document `.md` hoặc `.txt`.
2. Nhập Backend project source link.
3. Chọn LLM provider:
   - `Mock / Demo (offline)`
   - `Ollama local`
   - `Gemini AI Studio`
4. Nếu chọn Gemini, nhập API key vào ô password.
5. Start workflow.
6. Review từng interrupt và approve/reject.
7. Final approval mới apply code vào backend project.

### Backend project source link

Có thể nhập:

```text
C:\Users\<user>\Desktop\backendProjectMock
```

Hoặc:

```text
file:///C:/Users/<user>/Desktop/backendProjectMock
```

Folder này là `target_root`.

- Codebase Explorer đọc context từ folder.
- Coder tạo code theo requirement và context.
- Final approval mới apply file vào folder.

Nếu không nhập source link, API dùng `workspace/` trong project.

---

## 5. Chọn LLM Provider

### Mock / Demo

Không gọi API ngoài:

```powershell
python main.py --req sample_req.md --provider demo --auto
```

Phù hợp để:

- Test workflow.
- Demo offline.
- Chạy test repeatable.
- Không dùng API key.

### Ollama local

Khởi động Ollama trước, sau đó:

```powershell
python main.py --req sample_req.md --provider ollama --auto
```

Model mặc định:

```text
qwen2.5-coder:7b
```

Có thể đổi trong `src/ai_req_workflow/config.py`.

### Gemini AI Studio

Trong UI:

1. Chọn `Gemini AI Studio`.
2. Nhập API key.
3. Start workflow.

API key:

- Chỉ gửi cùng request workflow hiện tại.
- Không được lưu vào project.
- Không được ghi vào trace.
- Được clear khỏi UI sau submit.

Không nên commit API key vào Git.

CLI cũng hỗ trợ environment variable:

```powershell
$env:GEMINI_API_KEY = "your-api-key"
$env:GEMINI_MODEL = "gemini-helium"
python main.py --req sample_req.md --provider gemini --auto
```

`GEMINI_MODEL` là optional. Project mặc định dùng `gemini-helium`.

API endpoint mặc định:

```text
https://generativelanguage.googleapis.com/v1beta/openai/chat/completions
```

Có thể override bằng `GEMINI_API_URL`.

---

## 6. Chạy API bằng curl

Tạo workflow:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/workflows" `
  -F "requirement=@requirements/sample_req.md" `
  -F "source_link=C:\Users\<user>\Desktop\backendProjectMock" `
  -F "provider_name=demo"
```

Response trả:

```json
{
  "run_id": "...",
  "status": "waiting_for_user",
  "target_root": "...",
  "interrupt": {}
}
```

Resume interrupt:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/workflows/<run_id>/resume" `
  -H "Content-Type: application/json" `
  -d "{\"decision\":\"approve\"}"
```

Clarification:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/workflows/<run_id>/resume" `
  -H "Content-Type: application/json" `
  -d "{\"answers\":{\"framework\":\"python\",\"test_command\":\"pytest\"}}"
```

Nếu dùng Gemini qua API request:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/workflows" `
  -F "requirement=@requirements/sample_req.md" `
  -F "source_link=C:\Users\<user>\Desktop\backendProjectMock" `
  -F "provider_name=gemini" `
  -F "gemini_api_key=<your-api-key>"
```

Không nên đưa API key thật vào shell history hoặc commit.

---

## 7. Luồng workflow

```text
Upload requirement
  -> Requirement Analyst sanitize + RAG
  -> Codebase Explorer đọc backend project
  -> Reconciliation
  -> Requirement review
  -> Clarification Skill
  -> Human clarification answers
  -> Solution Architect tạo proposal
  -> Proposal evaluation
  -> Proposal approval
  -> Coder tạo code/tests
  -> Write vào staging
  -> Reviewer compile + pytest
  -> Code review
  -> Final approval
  -> Apply vào target_root
```

Các review gate:

1. `requirement_review`
2. `clarification`
3. `proposal_review`
4. `code_review`

Chỉ final `code_review` approval mới apply code vào backend project.

---

## 8. Cấu trúc project

```text
trainingAi/
├── main.py
├── README.md
├── MODULE1_SUBMISSION.md
├── ARCHITECTURE.md
├── requirements/
├── knowledge_base/
├── prompts/
├── evals/
├── skills/
├── evidence/
├── logs/
├── tests/
├── workspace/
├── output_code/
└── src/ai_req_workflow/
    ├── agents/
    ├── api/
    ├── guardrails/
    ├── mcp_servers/
    ├── observability/
    ├── orchestrator/
    ├── prompts/
    ├── providers/
    ├── skills/
    └── ui/
```

---

## 9. Agent và Skill

### BA / Requirement Analyst

- Đọc requirement.
- Sanitize prompt injection.
- Tìm RAG evidence.
- Trích functional/non-functional requirements.
- Tạo ambiguity và clarifying questions.
- Trích acceptance criteria.

Skill:

```text
skills/business-analyst/SKILL.md
```

### Coder

- Tạo code/tests theo proposal đã approve.
- Ghi staging qua MCP write.
- Chỉ apply sau final approval.

Skill:

```text
skills/coder/SKILL.md
```

### Tester / Reviewer

- Review requirement coverage.
- Chạy `compileall`.
- Chạy `pytest`.
- Tạo evidence và suggested fixes.

Skill:

```text
skills/tester/SKILL.md
```

---

## 10. MCP và permission

Project có MCP gateway cho:

- `docs-rag-mcp`
- `filesystem-read-mcp`
- `filesystem-write-mcp`

### T01 — Tool schemas

`mcp_servers/tool_registry.py` định nghĩa schema cho từng tool:

- `search_knowledge_base`
- `list_files`
- `read_text`
- `write_text`
- `apply_text`

Gateway validate arguments trước khi gọi FastMCP. Input sai hoặc field
không được khai báo bị reject bằng `ValueError`.

### T02 — MCP architecture

`MCPGateway` route tool tới đúng FastMCP server:

```text
Agent
  -> MCPGateway
  -> FastMCP Client
  -> docs-rag-mcp / filesystem-read-mcp / filesystem-write-mcp
```

`MCPGateway.architecture()` trả architecture manifest để audit server,
transport, tool mapping và permission boundary.

### T03 — MCP permissions

- RAG chỉ đọc knowledge directory.
- Read MCP chỉ truy cập requirement và backend target roots.
- Write MCP chỉ ghi staging sandbox.
- Apply MCP chỉ ghi approved backend target root.
- Traversal và symlink escape bị reject bằng `PermissionError`.

Permission mặc định:

| Role | Allowed tools |
|---|---|
| BA | `read`, `rag`, `state`, `interrupt` |
| Coder | `read`, `write`, `state` |
| Tester | `read`, `execute`, `state` |

Tool ngoài whitelist bị reject bằng `PermissionError`.

---

## 11. Skill security

Runtime scan `SKILL.md` trước khi load.

Security scanner phát hiện:

- Encoded PowerShell / Invoke-Expression.
- Remote download-and-execute.
- Credential, `.env`, SSH, clipboard, screenshot.
- Persistence.
- Prompt injection.
- Suspicious network/shell indicators.

`HIGH_RISK` hoặc `SUSPICIOUS` được reject theo fail-closed.

Scanner là static-only:

- Không chạy script.
- Không kết nối network.
- Không thực thi Skill.

---

## 12. Test

Chạy toàn bộ:

```powershell
python -m pytest
```

Chạy test theo nhóm:

```powershell
python -m pytest tests/test_prompt_eval.py tests/test_prompt_roles.py -q
python -m pytest tests/test_skill_security.py tests/test_skill_permissions.py -q
python -m pytest tests/test_api.py tests/test_ui.py -q
python -m pytest tests/test_workflow.py -q
```

---

## 13. Trace và evidence

Mỗi run tạo:

```text
logs/trace_<run_id>.json
```

Trace gồm:

- `run_started`
- `guardrail`
- `tool_call`
- `llm_call`
- `skill_trigger`
- `skill_workflow`
- `review`
- `run_finished`

Module 1 evidence được tổng hợp trong:

```text
MODULE1_SUBMISSION.md
```

Kiến trúc đầy đủ trong:

```text
ARCHITECTURE.md
```

---

## 14. Lưu ý bảo mật

- Không commit API key.
- Không đưa API key thật vào README hoặc test.
- UI gửi key theo request; không lưu key vào project.
- Chỉ dùng `source_link` với folder bạn tin tưởng.
- Final approval mới apply file vào backend target.
- API local chưa mặc định bật HTTPS; chỉ dùng trên máy/local network tin cậy.

---

## 15. Troubleshooting

### `GEMINI_API_KEY is not set`

Nếu dùng Gemini:

- Nhập key trong UI, hoặc
- Set environment variable trước khi chạy CLI/API.

### `Backend target root does not exist`

Kiểm tra:

- Folder source link tồn tại.
- Đường dẫn Windows được nhập đúng.
- Nếu dùng `file:///`, đường dẫn phải đúng format.

### Ollama connection failed

Kiểm tra Ollama đã chạy và model đã tải:

```powershell
ollama pull qwen2.5-coder:7b
```

### UI không kết nối API

Kiểm tra:

```text
http://127.0.0.1:8000/health
```

Sau đó khởi động lại:

```powershell
uvicorn ai_req_workflow.api.app:app --reload
```
