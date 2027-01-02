import pytest
from ai_req_workflow.mcp_servers.tool_registry import (
    get_tool_spec,
    validate_tool_arguments,
)


def test_mcp_tool_schema_catalog_has_required_tools():
    expected = {
        "search_knowledge_base",
        "list_files",
        "read_text",
        "write_text",
        "apply_text",
    }
    assert set(get_tool_spec(name).name for name in expected) == expected


@pytest.mark.parametrize(
    ("tool_name", "arguments"),
    [
        ("search_knowledge_base", {"query": "password rules", "top_k": 3}),
        ("list_files", {"relative_dir": "workspace", "extensions": [".py"]}),
        ("read_text", {"relative_path": "requirements/sample_req.md"}),
        ("write_text", {"relative_path": "solution.py", "text": "print('ok')"}),
        (
            "apply_text",
            {
                "relative_path": "solution.py",
                "text": "print('ok')",
                "approval_token": "test-token",
            },
        ),
    ],
)
def test_mcp_tool_arguments_match_schema(tool_name: str, arguments: dict):
    validate_tool_arguments(tool_name, arguments)


@pytest.mark.parametrize(
    ("tool_name", "arguments", "error"),
    [
        (
            "search_knowledge_base",
            {"query": "", "top_k": 3},
            "at least",
        ),
        (
            "search_knowledge_base",
            {"query": "rules", "top_k": 11},
            "must be <= 10",
        ),
        (
            "read_text",
            {"relative_path": "requirements/sample_req.md", "extra": True},
            "unknown",
        ),
        (
            "write_text",
            {"relative_path": "solution.py", "text": 123},
            "string",
        ),
    ],
)
def test_mcp_tool_argument_validation_rejects_bad_input(
    tool_name: str,
    arguments: dict,
    error: str,
):
    with pytest.raises(ValueError, match=error):
        validate_tool_arguments(tool_name, arguments)


def test_mcp_tool_schema_declares_permission_boundary():
    assert get_tool_spec("search_knowledge_base").permission == "knowledge_read"
    assert get_tool_spec("read_text").permission == "read_whitelist"
    assert get_tool_spec("write_text").permission == "staging_sandbox"
    assert get_tool_spec("apply_text").permission == "approved_target_root"
