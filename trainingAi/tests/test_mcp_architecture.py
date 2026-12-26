from ai_req_workflow.mcp_servers.gateway import MCPGateway


def test_mcp_architecture_manifest_routes_each_tool():
    manifest = MCPGateway.architecture()
    assert manifest["schema_version"] == "1.0"
    assert manifest["transport"] == "in-process FastMCP Client"

    servers = {item["name"]: item for item in manifest["servers"]}
    assert servers["docs-rag-mcp"]["tools"] == ["search_knowledge_base"]
    assert servers["filesystem-read-mcp"]["tools"] == [
        "list_files",
        "read_text",
    ]
    assert servers["filesystem-write-mcp"]["tools"] == [
        "write_text",
        "apply_text",
    ]

    tools = {item["name"]: item for item in manifest["tools"]}
    assert tools["search_knowledge_base"]["server"] == "docs-rag-mcp"
    assert tools["read_text"]["server"] == "filesystem-read-mcp"
    assert tools["apply_text"]["server"] == "filesystem-write-mcp"
