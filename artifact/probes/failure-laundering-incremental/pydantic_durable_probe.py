"""Deterministic P4-10 probe for durable tool-result exception reconstruction."""

from __future__ import annotations

import asyncio
import argparse
import json
from pathlib import Path

import pydantic_ai
from pydantic_ai.durable_exec._toolset import unwrap_recorded_tool_call_result, wrap_tool_call_result
from pydantic_ai.exceptions import ToolFailed


ERROR_TEXT = "permission denied"


async def fail() -> str:
    raise ToolFailed(ERROR_TEXT)


async def succeed() -> str:
    return "ok"


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    failed_wrapped = await wrap_tool_call_result(fail())
    success_wrapped = await wrap_tool_call_result(succeed())
    failed_error = None
    try:
        unwrap_recorded_tool_call_result(failed_wrapped)
    except ToolFailed as exc:
        failed_error = str(exc)
    success_value = unwrap_recorded_tool_call_result(success_wrapped)
    preserved = failed_error == ERROR_TEXT and success_value == "ok"
    receipt = {
        "path_id": "P4-10",
        "framework": "pydantic-ai",
        "version": getattr(pydantic_ai, "__version__", "source-checkout"),
        "source_failure": {"exception_type": "ToolFailed", "message": ERROR_TEXT},
        "durable_variant": type(failed_wrapped).__name__,
        "reconstructed_exception": failed_error,
        "success_control": {"durable_variant": type(success_wrapped).__name__, "value": success_value},
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }
    assert preserved
    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
