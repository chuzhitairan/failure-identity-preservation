from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path
from types import SimpleNamespace

from google.adk.plugins import ReflectAndRetryToolPlugin
from google.adk.tools import FunctionTool
from google.adk.tools.mcp_tool.mcp_tool import McpTool
from mcp import types


ERROR_TEXT = "E_RETRY: retry with id=good"


class FakeSession:
    def __init__(self) -> None:
        self.attempts = 0

    async def call_tool(self, name, arguments, progress_callback=None, meta=None):
        del name, arguments, progress_callback, meta
        self.attempts += 1
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=ERROR_TEXT)],
            isError=True,
        )


class FakeManager:
    def __init__(self) -> None:
        self.session = FakeSession()

    async def create_session(self, *, headers=None):
        del headers
        return self.session

    def _begin_session_use(self, headers):
        del headers

    def _end_session_use(self, headers):
        del headers

    def _get_session_context(self, *, headers=None):
        del headers
        return None


async def run(cell_id: str) -> dict:
    context = SimpleNamespace(invocation_id="invocation-1", function_call_id="call-1")
    error = None
    result = None
    attempts = 0
    retry_triggered = False

    if cell_id == "GADK-N-D":
        def probe_tool(id: str):
            """Return a declarative error response."""
            return {"error": f"{ERROR_TEXT}; id={id}"}

        tool = FunctionTool(probe_tool)
        result = await tool.run_async(args={"id": "bad"}, tool_context=context)
        attempts = 1
        owner = "agent-loop"
        explicit = tool._detect_error_in_response(result) == "TOOL_ERROR"
    elif cell_id == "GADK-N-R":
        def probe_tool(id: str):
            """Raise a deterministic failure."""
            raise RuntimeError(f"{ERROR_TEXT}; id={id}")

        tool = FunctionTool(probe_tool)
        plugin = ReflectAndRetryToolPlugin(max_retries=1)
        try:
            attempts += 1
            await tool.run_async(args={"id": "bad"}, tool_context=context)
        except Exception as exc:
            result = await plugin.on_tool_error_callback(
                tool=tool, tool_args={"id": "bad"}, tool_context=context, error=exc
            )
            retry_triggered = isinstance(result, dict) and result.get("response_type") is not None
        owner = "plugin-then-model" if retry_triggered else "host"
        explicit = retry_triggered
    else:
        manager = FakeManager()
        mcp_tool = McpTool(
            mcp_tool=types.Tool(
                name="probe_tool",
                description="probe",
                inputSchema={"type": "object", "properties": {"id": {"type": "string"}}},
            ),
            mcp_session_manager=manager,
        )
        try:
            result = await mcp_tool.run_async(args={"id": "bad"}, tool_context=context)
        except BaseException as exc:
            error = exc
        attempts = manager.session.attempts
        explicit = isinstance(result, dict) and bool(result.get("isError") or result.get("is_error"))
        owner = "agent-loop" if result is not None else "host"

    expected = "plugin-then-model" if cell_id == "GADK-N-R" else "agent-loop"
    violations = [] if owner == expected and explicit else ["O3" if not explicit else "O5"]
    return {
        "cell_id": cell_id,
        "framework": "google-adk",
        "framework_version": importlib.metadata.version("google-adk"),
        "boundary": "mcp" if cell_id == "GADK-M-D" else "native",
        "policy": "ReflectAndRetryToolPlugin" if cell_id == "GADK-N-R" else "default-runner-path",
        "stimulus": {"kind": "ERROR_TEXT", "is_error": True, "text": ERROR_TEXT},
        "expected_owner": expected,
        "observed_owner": owner,
        "model_visible_text": json.dumps(result, ensure_ascii=False, default=str) if result is not None else None,
        "explicit_error_identity": explicit,
        "retry_triggered": retry_triggered,
        "host_exception_type": type(error).__name__ if error else None,
        "host_exception_message": str(error) if error else None,
        "tool_attempts": attempts,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "measurement_path": "public FunctionTool/plugin or McpTool.run_async path with deterministic context",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cell_id", choices=["GADK-N-D", "GADK-N-R", "GADK-M-D"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = await run(args.cell_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
