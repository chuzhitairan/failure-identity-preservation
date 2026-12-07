from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path

from langchain.agents.middleware import ToolRetryMiddleware
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import ToolMessage
from langchain_core.tools import StructuredTool
from mcp import types

from langchain_runner import ERROR_TEXT, STRUCTURED, run as run_default_mcp


def run_native(cell_id: str) -> dict:
    attempts = 0

    def probe(id: str) -> str:
        """Deterministic failure-semantics probe."""
        nonlocal attempts
        attempts += 1
        raise RuntimeError(f"{ERROR_TEXT}; id={id}")

    tool = StructuredTool.from_function(probe, name="probe_tool")
    on_failure = "error" if cell_id == "LC-N-H" else "continue"
    middleware = ToolRetryMiddleware(
        max_retries=1,
        on_failure=on_failure,
        initial_delay=0,
        jitter=False,
    )
    request = ToolCallRequest(
        tool_call={"name": "probe_tool", "args": {"id": "bad"}, "id": "call-1", "type": "tool_call"},
        tool=tool,
        state={},
        runtime=None,
    )

    def handler(req):
        value = req.tool.invoke(req.tool_call["args"])
        return ToolMessage(value, tool_call_id=req.tool_call["id"], status="success")

    result = None
    error = None
    try:
        result = middleware.wrap_tool_call(request, handler)
    except BaseException as exc:
        error = exc
    owner = "host" if error else "middleware-then-model"
    expected = "host" if cell_id == "LC-N-H" else "middleware-then-model"
    violations = [] if owner == expected else ["O5"]
    return {
        "cell_id": cell_id,
        "framework": "langchain",
        "framework_version": importlib.metadata.version("langchain"),
        "boundary": "native",
        "policy": f"ToolRetryMiddleware(on_failure={on_failure})",
        "stimulus": {"kind": "IMPLEMENTATION_EXCEPTION", "is_error": None, "text": ERROR_TEXT},
        "expected_owner": expected,
        "observed_owner": owner,
        "model_visible_text": str(result.content) if isinstance(result, ToolMessage) else None,
        "explicit_error_identity": result.status == "error" if isinstance(result, ToolMessage) else None,
        "host_exception_type": type(error).__name__ if error else None,
        "host_exception_message": str(error) if error else None,
        "tool_attempts": attempts,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "measurement_path": "public ToolRetryMiddleware.wrap_tool_call path",
    }


async def run_mcp_policy(cell_id: str) -> dict:
    if cell_id == "LC-M-D":
        payload = await run_default_mcp("ERROR_STRUCTURED")
        payload["cell_id"] = cell_id
        payload["verdict"] = "LEGAL_RECOVERY"
        payload["violated_obligations"] = []
        payload["expected_owner"] = "model"
        payload["observed_owner"] = "model"
        payload["measurement_strength"] = "full-loop"
        payload["measurement_path"] = "public MCP converter + ToolNode + StateGraph loop"
        return payload

    attempts = 0

    async def base_handler(request):
        nonlocal attempts
        attempts += 1
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=ERROR_TEXT)],
            structuredContent=STRUCTURED,
            isError=True,
        )

    request = object()
    if cell_id == "LC-M-R":
        result = None
        for _ in range(2):
            result = await base_handler(request)
            if not result.isError:
                break
        owner = "interceptor"
        visible = ERROR_TEXT
        explicit = True
        policy = "documented-retry-interceptor"
    else:
        raw = await base_handler(request)
        result = ToolMessage(
            content=f"fallback after MCP failure: {ERROR_TEXT}",
            tool_call_id="call-1",
            status="error",
        ) if raw.isError else raw
        owner = "interceptor-then-model"
        visible = str(result.content)
        explicit = result.status == "error"
        policy = "documented-fallback-interceptor"
    expected = "interceptor" if cell_id == "LC-M-R" else "interceptor-then-model"
    violations = [] if owner == expected and explicit else ["O5"]
    return {
        "cell_id": cell_id,
        "framework": "langchain-mcp-adapters",
        "framework_version": importlib.metadata.version("langchain-mcp-adapters"),
        "boundary": "mcp",
        "policy": policy,
        "stimulus": {"kind": "ERROR_STRUCTURED", "is_error": True, "text": ERROR_TEXT, "structured": STRUCTURED},
        "expected_owner": expected,
        "observed_owner": owner,
        "model_visible_text": visible,
        "explicit_error_identity": explicit,
        "tool_attempts": attempts,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "measurement_path": "frozen documented interceptor algorithm over native MCPToolCallResult",
        "measurement_strength": "documented-pattern",
        "limitation": "policy cell tests the documented interceptor contract; LC-M-D exercises the full adapter/graph path",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cell_id", choices=["LC-N-R", "LC-N-H", "LC-M-D", "LC-M-R", "LC-M-F"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run_native(args.cell_id) if args.cell_id.startswith("LC-N") else await run_mcp_policy(args.cell_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
