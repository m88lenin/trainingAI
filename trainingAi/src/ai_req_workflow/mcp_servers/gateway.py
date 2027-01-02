from pathlib import Path
import asyncio
import json
from fastmcp import Client
from fastmcp.exceptions import ToolError
from ai_req_workflow.mcp_servers import docs_rag_server, filesystem_read_server, filesystem_write_server
from ai_req_workflow.mcp_servers.tool_registry import (
    architecture_manifest,
    get_tool_spec,
    validate_tool_arguments,
)


class MCPGateway:
    """FastMCP client gateway for the three local servers."""

    def __init__(
        self,
        root: Path,
        target_root: Path | None = None,
        output_root: Path | None = None,
    ):
        self.root = root.resolve()
        target_root = (target_root or root / "workspace").resolve()
        output_root = (output_root or root / "output_code").resolve()
        docs_rag_server.configure(root / "knowledge_base", root / ".chroma")
        filesystem_read_server.configure(
            (root / "requirements", target_root),
            root=root,
        )
        filesystem_write_server.configure(
            output_root,
            root=root,
            target_root=target_root,
        )
        self.target_root = target_root
        self.output_root = output_root
        self.read_roots = (root / "requirements", target_root)

    @staticmethod
    def architecture() -> dict:
        return architecture_manifest()

    def permissions(self) -> dict:
        return {
            "read_roots": [str(path) for path in self.read_roots],
            "staging_sandbox": str(self.output_root),
            "approved_target_root": str(self.target_root),
        }

    @staticmethod
    def _call(server, tool_name: str, arguments: dict):
        spec = get_tool_spec(tool_name)
        if server.name != spec.server:
            raise ValueError(
                f"MCP tool {tool_name} belongs to {spec.server}, "
                f"not {server.name}"
            )
        validate_tool_arguments(tool_name, arguments)
        async def invoke():
            async with Client(server) as client:
                result = await client.call_tool(tool_name, arguments)
                if result.data is not None:
                    return result.data
                if result.structured_content is not None:
                    structured = result.structured_content
                    return structured.get("result", structured)
                if result.content:
                    return json.loads(result.content[0].text)
                raise RuntimeError(f"MCP tool returned no data: {tool_name}")

        try:
            return asyncio.run(invoke())
        except ToolError as exc:
            message = str(exc)
            if "outside" in message.lower() or "permission" in message.lower():
                raise PermissionError(message) from exc
            raise

    def search_knowledge_base(self, query: str, top_k: int = 3) -> list[dict]:
        return self._call(
            docs_rag_server.mcp,
            "search_knowledge_base",
            {"query": query, "top_k": top_k},
        )

    def read_text(self, relative_path: str) -> dict:
        return self._call(
            filesystem_read_server.mcp,
            "read_text",
            {"relative_path": relative_path},
        )

    def list_files(self, relative_dir: str, extensions: list[str] | None = None) -> list[str]:
        return self._call(
            filesystem_read_server.mcp,
            "list_files",
            {"relative_dir": relative_dir, "extensions": extensions},
        )

    def write_text(self, relative_path: str, text: str) -> dict:
        return self._call(
            filesystem_write_server.mcp,
            "write_text",
            {"relative_path": relative_path, "text": text},
        )

    def apply_text(
        self,
        relative_path: str,
        text: str,
        approval_token: str | None = None,
    ) -> dict:
        if approval_token is None:
            raise PermissionError("Apply requires approval capability")
        return self._call(
            filesystem_write_server.mcp,
            "apply_text",
            {
                "relative_path": relative_path,
                "text": text,
                "approval_token": approval_token,
            },
        )
