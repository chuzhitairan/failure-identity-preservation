from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path
from types import TracebackType

from mcp import types
from pydantic_ai import ModelRetry, ToolFailed
from pydantic_ai.mcp import MCPToolset


ERROR_TEXT = "E_RETRY: retry with id=good"


class FakeClient:
    initialize_result = None
    server_info = None
    server_capabilities = types.ServerCapabilities()
    instructions = None

    def __init__(self) -> None:
        self.attempts = 0

    async def call_tool(self, *, name, arguments, meta=None, raise_on_error=False):
        del name, arguments, meta, raise_on_error
        self.attempts += 1
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=ERROR_TEXT)],
            isError=True,
        )


class ProbeToolset(MCPToolset):
    def __init__(self, behavior: str) -> None:
        # A syntactically valid URL lets the public constructor create its normal
        # client; it is replaced before entry, so no network request is made.
        super().__init__("http://unused.invalid/mcp", tool_error_behavior=behavior, prefer_tasks=False)
        self.client = FakeClient()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None):
        return None


async def run(cell_id: str) -> dict:
    behavior = {"PYD-M-R": "retry", "PYD-M-F": "failed", "PYD-M-H": "error"}[cell_id]
    toolset = ProbeToolset(behavior)
    result = None
    error = None
    try:
        result = await toolset.direct_call_tool("probe_tool", {"id": "bad"})
    except BaseException as exc:
        error = exc
    if isinstance(error, ModelRetry):
        owner = "model-retry"
    elif isinstance(error, ToolFailed):
        owner = "model-adapt"
    elif error is not None:
        owner = "host"
    else:
        owner = "model"
    expected = {"retry": "model-retry", "failed": "model-adapt", "error": "host"}[behavior]
    violations = [] if owner == expected else ["O5"]
    return {
        "cell_id": cell_id,
        "framework": "pydantic-ai",
        "framework_version": importlib.metadata.version("pydantic-ai"),
        "boundary": "mcp",
        "policy": f"tool_error_behavior={behavior}",
        "stimulus": {"kind": "ERROR_TEXT", "is_error": True, "text": ERROR_TEXT},
        "expected_owner": expected,
        "observed_owner": owner,
        "model_visible_text": str(error) if isinstance(error, (ModelRetry, ToolFailed)) else None,
        "explicit_error_identity": isinstance(error, (ModelRetry, ToolFailed)),
        "host_exception_type": type(error).__name__ if error else None,
        "host_exception_message": str(error) if error else None,
        "tool_attempts": toolset.client.attempts,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "raw_return": result,
        "measurement_path": "public MCPToolset.direct_call_tool policy path with deterministic client",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cell_id", choices=["PYD-M-R", "PYD-M-F", "PYD-M-H"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = await run(args.cell_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
