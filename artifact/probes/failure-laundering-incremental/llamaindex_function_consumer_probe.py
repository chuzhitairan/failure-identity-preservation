"""Execute LlamaIndex's error_on_tool_error consumer on two failure boundaries."""

from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from llama_index.core.base.llms.types import ChatMessage, ChatResponse
from llama_index.core.llms.function_calling import FunctionCallingLLM
from llama_index.core.llms.llm import ToolSelection
from llama_index.core.tools import FunctionTool
from llama_index.core.tools.types import ToolOutput
from llama_index.tools.mcp import McpToolSpec
from mcp import types


ERROR_TEXT = "permission denied"


def failed_output() -> ToolOutput:
    return ToolOutput(
        content=ERROR_TEXT,
        tool_name="probe_tool",
        raw_input={},
        raw_output=None,
        is_error=True,
        exception=RuntimeError(ERROR_TEXT),
    )


class FakeFunctionCallingSelf:
    metadata = SimpleNamespace(is_function_calling_model=True)

    def chat_with_tools(self, *args: Any, **kwargs: Any) -> ChatResponse:
        return ChatResponse(message=ChatMessage(role="assistant", content=""))

    async def achat_with_tools(self, *args: Any, **kwargs: Any) -> ChatResponse:
        return self.chat_with_tools(*args, **kwargs)

    def get_tool_calls_from_response(self, *args: Any, **kwargs: Any) -> list[ToolSelection]:
        return [ToolSelection(tool_id="call-1", tool_name="probe_tool", tool_kwargs={})]


class FakeMCPClient:
    async def list_tools(self) -> types.ListToolsResult:
        return types.ListToolsResult(
            tools=[
                types.Tool(
                    name="probe_tool",
                    description="deterministic failure",
                    inputSchema={"type": "object", "properties": {}},
                )
            ]
        )

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> types.CallToolResult:
        del name, arguments
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=ERROR_TEXT)],
            isError=True,
        )


def p9_02() -> dict[str, Any]:
    def function() -> ToolOutput:
        return failed_output()

    tool = FunctionTool.from_defaults(fn=function, name="probe_tool")
    direct_output = tool.call()
    raised = None
    response = None
    try:
        response = FunctionCallingLLM.predict_and_call(
            FakeFunctionCallingSelf(),  # type: ignore[arg-type]
            [tool],
            error_on_tool_error=True,
        )
    except ValueError as exc:
        raised = str(exc)
    violation = direct_output.is_error is False and raised is None
    return {
        "path_id": "P9-02",
        "framework": "llama-index-core",
        "version": importlib.metadata.version("llama-index-core"),
        "source_failure": {"ToolOutput.is_error": True, "content": ERROR_TEXT},
        "boundary_output": {"is_error": direct_output.is_error, "content": direct_output.content},
        "consumer_configuration": {"error_on_tool_error": True},
        "consumer_raised": raised,
        "consumer_response": getattr(response, "response", None),
        "verdict": "LAUNDERING_WITH_CONSEQUENCE" if violation else "LEGAL_PRESERVATION",
        "consequence": "error_on_tool_error=True did not raise because FunctionTool rewrapped the typed failure as success"
        if violation
        else None,
    }


async def p9_04() -> dict[str, Any]:
    tools = await McpToolSpec(FakeMCPClient()).to_tool_list_async()  # type: ignore[arg-type]
    direct_output = await tools[0].acall()
    raised = None
    response = None
    try:
        response = await FunctionCallingLLM.apredict_and_call(
            FakeFunctionCallingSelf(),  # type: ignore[arg-type]
            tools,
            error_on_tool_error=True,
        )
    except ValueError as exc:
        raised = str(exc)
    violation = direct_output.is_error is False and raised is None
    return {
        "path_id": "P9-04",
        "framework": "llama-index-core/llama-index-tools-mcp",
        "version": {
            "core": importlib.metadata.version("llama-index-core"),
            "mcp": importlib.metadata.version("llama-index-tools-mcp"),
        },
        "source_failure": {"CallToolResult.isError": True, "content": ERROR_TEXT},
        "boundary_output": {"is_error": direct_output.is_error, "content": direct_output.content},
        "consumer_configuration": {"error_on_tool_error": True},
        "consumer_raised": raised,
        "consumer_response": getattr(response, "response", None),
        "verdict": "LAUNDERING_WITH_CONSEQUENCE" if violation else "LEGAL_PRESERVATION",
        "consequence": "error_on_tool_error=True did not raise because MCP failure reached FunctionCallingLLM as success"
        if violation
        else None,
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path_id", choices=["P9-02", "P9-04"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = p9_02() if args.path_id == "P9-02" else await p9_04()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
