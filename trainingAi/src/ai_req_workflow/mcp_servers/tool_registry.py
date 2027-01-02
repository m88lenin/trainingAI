from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MCPToolSpec:
    name: str
    server: str
    description: str
    input_schema: dict
    output_schema: dict
    permission: str


@dataclass(frozen=True)
class MCPServerSpec:
    name: str
    transport: str
    purpose: str
    tools: tuple[str, ...]


SERVER_SPECS = (
    MCPServerSpec(
        name="docs-rag-mcp",
        transport="in-process FastMCP Client",
        purpose="Read-only local knowledge retrieval",
        tools=("search_knowledge_base",),
    ),
    MCPServerSpec(
        name="filesystem-read-mcp",
        transport="in-process FastMCP Client",
        purpose="Read files inside configured roots",
        tools=("list_files", "read_text"),
    ),
    MCPServerSpec(
        name="filesystem-write-mcp",
        transport="in-process FastMCP Client",
        purpose="Write staging and apply approved target files",
        tools=("write_text", "apply_text"),
    ),
)

TOOL_SPECS = {
    "search_knowledge_base": MCPToolSpec(
        name="search_knowledge_base",
        server="docs-rag-mcp",
        description="Search local knowledge base and return cited hits.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "minLength": 1},
                "top_k": {"type": "integer", "minimum": 1, "maximum": 10},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        output_schema={
            "type": "array",
            "items": {
                "type": "object",
                "required": ["source", "text", "score"],
            },
        },
        permission="knowledge_read",
    ),
    "list_files": MCPToolSpec(
        name="list_files",
        server="filesystem-read-mcp",
        description="List files inside configured read roots.",
        input_schema={
            "type": "object",
            "properties": {
                "relative_dir": {"type": "string", "minLength": 1},
                "extensions": {
                    "type": ["array", "null"],
                    "items": {"type": "string"},
                },
            },
            "required": ["relative_dir"],
            "additionalProperties": False,
        },
        output_schema={"type": "array", "items": {"type": "string"}},
        permission="read_whitelist",
    ),
    "read_text": MCPToolSpec(
        name="read_text",
        server="filesystem-read-mcp",
        description="Read UTF-8 text inside configured read roots.",
        input_schema={
            "type": "object",
            "properties": {
                "relative_path": {"type": "string", "minLength": 1},
            },
            "required": ["relative_path"],
            "additionalProperties": False,
        },
        output_schema={
            "type": "object",
            "required": ["path", "text"],
        },
        permission="read_whitelist",
    ),
    "write_text": MCPToolSpec(
        name="write_text",
        server="filesystem-write-mcp",
        description="Write UTF-8 text inside the staging sandbox.",
        input_schema={
            "type": "object",
            "properties": {
                "relative_path": {"type": "string", "minLength": 1},
                "text": {"type": "string"},
                "approval_token": {"type": "string", "minLength": 1},
            },
            "required": ["relative_path", "text"],
            "additionalProperties": False,
        },
        output_schema={
            "type": "object",
            "required": ["path", "bytes"],
        },
        permission="staging_sandbox",
    ),
    "apply_text": MCPToolSpec(
        name="apply_text",
        server="filesystem-write-mcp",
        description="Apply approved UTF-8 text into the configured target root.",
        input_schema={
            "type": "object",
            "properties": {
                "relative_path": {"type": "string", "minLength": 1},
                "text": {"type": "string"},
                "approval_token": {"type": "string", "minLength": 1},
            },
            "required": ["relative_path", "text", "approval_token"],
            "additionalProperties": False,
        },
        output_schema={
            "type": "object",
            "required": ["path", "bytes"],
        },
        permission="approved_target_root",
    ),
}


def get_tool_spec(tool_name: str) -> MCPToolSpec:
    try:
        return TOOL_SPECS[tool_name]
    except KeyError as exc:
        raise ValueError(f"Unknown MCP tool: {tool_name}") from exc


def validate_tool_arguments(tool_name: str, arguments: dict) -> None:
    spec = get_tool_spec(tool_name)
    schema = spec.input_schema
    if not isinstance(arguments, dict):
        raise ValueError(f"{tool_name} arguments must be an object")

    required = schema.get("required", [])
    missing = [key for key in required if key not in arguments]
    if missing:
        raise ValueError(
            f"{tool_name} arguments missing required fields: "
            f"{', '.join(missing)}"
        )

    properties = schema.get("properties", {})
    unknown = set(arguments) - set(properties)
    if unknown and schema.get("additionalProperties") is False:
        raise ValueError(
            f"{tool_name} arguments contain unknown fields: "
            f"{', '.join(sorted(unknown))}"
        )

    for key, value in arguments.items():
        field_schema = properties[key]
        _validate_field(tool_name, key, value, field_schema)


def _validate_field(
    tool_name: str,
    key: str,
    value: Any,
    schema: dict,
) -> None:
    expected = schema["type"]
    expected_types = expected if isinstance(expected, list) else [expected]
    if not any(_matches_type(value, item) for item in expected_types):
        raise ValueError(
            f"{tool_name}.{key} must be one of: {', '.join(expected_types)}"
        )

    if isinstance(value, str) and len(value) < schema.get("minLength", 0):
        raise ValueError(
            f"{tool_name}.{key} must have at least "
            f"{schema['minLength']} characters"
        )
    if isinstance(value, int) and not isinstance(value, bool):
        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        if minimum is not None and value < minimum:
            raise ValueError(f"{tool_name}.{key} must be >= {minimum}")
        if maximum is not None and value > maximum:
            raise ValueError(f"{tool_name}.{key} must be <= {maximum}")
    if isinstance(value, list):
        item_schema = schema.get("items")
        if item_schema:
            for item in value:
                _validate_field(tool_name, key, item, item_schema)


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    return False


def architecture_manifest() -> dict:
    return {
        "schema_version": "1.0",
        "transport": "in-process FastMCP Client",
        "servers": [
            {
                "name": server.name,
                "transport": server.transport,
                "purpose": server.purpose,
                "tools": list(server.tools),
            }
            for server in SERVER_SPECS
        ],
        "tools": [
            {
                "name": spec.name,
                "server": spec.server,
                "description": spec.description,
                "input_schema": spec.input_schema,
                "output_schema": spec.output_schema,
                "permission": spec.permission,
            }
            for spec in TOOL_SPECS.values()
        ],
    }
