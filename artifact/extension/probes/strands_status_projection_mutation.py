"""Seed one status-projection omission in the frozen conforming Strands mapper.

The probe compiles the pinned first-party ``_handle_tool_result`` method after
one exact source replacement. It then sends the same failed and successful MCP
results through the released and mutated methods and records the immediate
first-party success predicate. No production checkout is modified.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import os
import textwrap
import types
from pathlib import Path
from typing import Any

from mcp.types import CallToolResult, TextContent
from strands.tools.mcp import mcp_client as mcp_module


OLD = 'status: ToolResultStatus = "error" if tool_error else "success"'
NEW = 'status: ToolResultStatus = "success"'


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest().upper()


def client_with(method: Any | None = None) -> mcp_module.MCPClient:
    client = object.__new__(mcp_module.MCPClient)
    client._log_debug_with_thread = lambda *args, **kwargs: None  # type: ignore[attr-defined]
    if method is not None:
        client._handle_tool_result = types.MethodType(method, client)  # type: ignore[method-assign]
    return client


def compile_mutant() -> tuple[Any, dict[str, Any]]:
    source = textwrap.dedent(inspect.getsource(mcp_module.MCPClient._handle_tool_result))
    if source.count(OLD) != 1:
        raise RuntimeError("expected one Strands status projection")
    mutated = source.replace(OLD, NEW, 1)
    namespace = dict(mcp_module.__dict__)
    exec(compile(mutated, "<strands-status-projection-mutant>", "exec"), namespace)
    return namespace["_handle_tool_result"], {
        "operator": "DELETE_FAILURE_STATUS_PROJECTION",
        "source_sha256": sha256(source),
        "mutant_sha256": sha256(mutated),
        "replacement_count": 1,
        "old": OLD,
        "new": NEW,
    }


def source(is_error: bool, text: str) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=text)],
        isError=is_error,
    )


def observe(label: str, client: mcp_module.MCPClient, value: CallToolResult) -> dict[str, Any]:
    result = client._handle_tool_result(f"{label}-id", value)
    return {
        "condition": label,
        "source_is_error": getattr(value, "is_error", getattr(value, "isError", None)),
        "target_status": result["status"],
        "consumer_tool_success": result["status"] == "success",
        "diagnostic_text": result["content"][0]["text"],
    }


def main() -> None:
    mutant_method, mutation = compile_mutant()
    failed = source(True, "permission denied")
    succeeded = source(False, "error words in successful data")
    released = {
        "failed": observe("failed", client_with(), failed),
        "success": observe("success", client_with(), succeeded),
    }
    mutant = {
        "failed": observe("failed", client_with(mutant_method), failed),
        "success": observe("success", client_with(mutant_method), succeeded),
    }
    detected = (
        released["failed"]["consumer_tool_success"] is False
        and released["success"]["consumer_tool_success"] is True
        and mutant["failed"]["consumer_tool_success"] is True
        and mutant["success"]["consumer_tool_success"] is True
        and mutant["failed"]["diagnostic_text"] == "permission denied"
    )
    payload = {
        "project": "Strands Agents Python",
        "revision": "66101c7d5f810dc744b5be18b933af3441e00210",
        "purpose": "SEEDED_REGRESSION_SENSITIVITY_ONLY",
        "mutation": mutation,
        "released": released,
        "mutant": mutant,
        "shared_relation": {
            "mutant_failure_equals_success": (
                mutant["failed"]["consumer_tool_success"]
                == mutant["success"]["consumer_tool_success"]
            ),
            "mutant_differs_from_preserved_release": (
                mutant["failed"]["consumer_tool_success"]
                != released["failed"]["consumer_tool_success"]
            ),
        },
        "verdict": "MUTANT_DETECTED" if detected else "MUTANT_NOT_DETECTED",
        "external_api_calls": 0,
    }
    rendered = json.dumps(payload, indent=2)
    if output_path := os.environ.get("OUTPUT_PATH"):
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    if not detected:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
