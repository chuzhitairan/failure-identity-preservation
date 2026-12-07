#!/usr/bin/env python3
"""Project-specific native probes for the independent reuse validation.

Run this file with either the Semantic Kernel or Agno frozen environment.  It
only invokes first-party mapper entry points; normalization is emitted as JSON
for the shared reuse driver.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def emit(payload: dict[str, Any], output: Path | None) -> None:
    rendered = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if output is None:
        print(rendered, end="")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    print(output)


def probe_semantic_kernel() -> dict[str, Any]:
    from mcp import types
    from semantic_kernel.connectors.mcp import _mcp_call_tool_result_to_kernel_contents

    cases = {
        "observed_failure": types.CallToolResult(
            content=[types.TextContent(type="text", text="permission denied")],
            isError=True,
        ),
        "empty_failure": types.CallToolResult(content=[], isError=True),
        "ordinary_success": types.CallToolResult(
            content=[types.TextContent(type="text", text="error budget healthy")],
            isError=False,
        ),
    }
    rows = []
    for name, source in cases.items():
        target = _mcp_call_tool_result_to_kernel_contents(source)
        rows.append(
            {
                "condition": name,
                "source_is_error": bool(source.isError),
                "target_types": [type(item).__name__ for item in target],
                "target_text": [getattr(item, "text", None) for item in target],
                "target_has_failure_channel": any(
                    hasattr(item, field)
                    for item in target
                    for field in ("is_error", "isError", "error", "status")
                ),
                "envelope_retained_as_inner_content": any(
                    getattr(item, "inner_content", None) is source for item in target
                ),
                "diagnostic_text_preserved": (
                    not source.content
                    or any(getattr(item, "text", None) == getattr(source.content[0], "text", None) for item in target)
                ),
            }
        )
    return {
        "case_id": "R1",
        "project": "Semantic Kernel",
        "native_entry": "_mcp_call_tool_result_to_kernel_contents",
        "rows": rows,
        "disposition": "INELIGIBLE",
        "stop_gate": "NO_MACHINE_READABLE_TARGET_FAILURE_CHANNEL",
        "external_api_calls": 0,
    }


@dataclass
class _AgnoSession:
    result: Any
    protocol_version: str = "2025-11-25"

    async def send_ping(self) -> None:
        return None

    async def call_tool(self, _tool_name: str, _kwargs: dict[str, Any]) -> Any:
        return self.result


async def probe_agno() -> dict[str, Any]:
    from mcp.types import CallToolResult, TextContent, Tool

    from agno.utils.mcp import get_entrypoint_for_tool

    cases = {
        "observed_failure": CallToolResult(
            content=[TextContent(type="text", text="permission denied")], isError=True
        ),
        "empty_failure": CallToolResult(content=[], isError=True),
        "ordinary_success": CallToolResult(
            content=[TextContent(type="text", text="error budget healthy")], isError=False
        ),
    }
    rows = []
    tool = Tool(name="frozen_probe", description="frozen probe", inputSchema={})
    for name, source in cases.items():
        entry = get_entrypoint_for_tool(tool, _AgnoSession(source))
        target = await entry()
        rows.append(
            {
                "condition": name,
                "source_is_error": bool(source.is_error),
                "target_type": type(target).__name__,
                "target_content": target.content,
                "target_has_failure_channel": any(
                    hasattr(target, field) for field in ("is_error", "isError", "error", "status", "success")
                ),
                "diagnostic_text_preserved": (
                    name == "empty_failure" or "permission denied" in target.content or "error budget healthy" in target.content
                ),
            }
        )
    return {
        "case_id": "R2",
        "project": "Agno",
        "native_entry": "get_entrypoint_for_tool(...)->call_tool",
        "rows": rows,
        "disposition": "LEGAL_TRANSFER",
        "responsibility_transfer": "first-party code and test define a failed MCP call as ordinary model-loop traffic",
        "external_api_calls": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project", choices=("semantic-kernel", "agno"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.project == "semantic-kernel":
        emit(probe_semantic_kernel(), args.output)
    else:
        emit(asyncio.run(probe_agno()), args.output)


if __name__ == "__main__":
    main()
