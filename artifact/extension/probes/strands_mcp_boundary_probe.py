"""Deterministic probe for the frozen Strands MCP result boundary.

Run from the paper-stage root with the frozen Strands environment:
  .tmp/extension-strands/strands-py/.venv/Scripts/python.exe \
    artifact/extension/probes/strands_mcp_boundary_probe.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from mcp.types import CallToolResult, TextContent
from strands.tools.mcp.mcp_client import MCPClient


def make_client() -> MCPClient:
    client = object.__new__(MCPClient)
    client._log_debug_with_thread = lambda *args, **kwargs: None  # type: ignore[attr-defined]
    return client


def outcome(label: str, is_error: bool | None, text: str | None = None) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "content": [TextContent(type="text", text=f"{label}-payload" if text is None else text)],
    }
    if is_error is not None:
        kwargs["isError"] = is_error
    source = CallToolResult(**kwargs)
    mapped = make_client()._handle_tool_result(f"{label}-id", source)
    return {
        "condition": label,
        "source_is_error": getattr(source, "is_error", getattr(source, "isError", None)),
        "target_status": mapped.get("status"),
        "target_is_error": mapped.get("isError"),
        "consumer_tool_success": mapped.get("status") == "success",
        "content": mapped.get("content"),
        "diagnostic_text_preserved": any(
            item.get("text") == (f"{label}-payload" if text is None else text)
            for item in mapped.get("content", [])
        ),
    }


def main() -> None:
    rows = [
        outcome("failed", True),
        outcome("successful-explicit", False),
        outcome("successful-default", None),
        outcome("failed-empty", True, ""),
        outcome("success-error-words", False, "error failed permission denied"),
    ]
    assert rows[0]["target_status"] == "error"
    assert rows[0]["consumer_tool_success"] is False
    assert rows[1]["target_status"] == "success"
    assert rows[2]["target_status"] == "success"
    assert rows[3]["target_status"] == "error"
    assert rows[4]["target_status"] == "success"
    assert all(row["diagnostic_text_preserved"] for row in rows)
    payload = {"project": "Strands Agents Python", "verdict": "LEGAL", "rows": rows}
    rendered = json.dumps(payload, indent=2)
    if output_path := os.environ.get("OUTPUT_PATH"):
        Path(output_path).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
