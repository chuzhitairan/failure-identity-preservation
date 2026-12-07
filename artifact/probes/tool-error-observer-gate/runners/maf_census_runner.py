from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path

from agent_framework import Message, tool

from maf_runner import ERROR_TEXT, ScriptedClient, ScriptedMCPTool, extract_tool_result


async def run(cell_id: str) -> dict:
    native = cell_id.startswith("MAF-N")
    detailed = cell_id.endswith("-D")
    attempts = 0

    @tool(name="probe_tool", description="Deterministic failure-semantics probe")
    async def native_tool(id: str) -> str:
        nonlocal attempts
        attempts += 1
        raise RuntimeError(f"{ERROR_TEXT}; id={id}")

    server = None
    tools = [native_tool]
    if not native:
        server = ScriptedMCPTool("ERROR_TEXT")
        await server.connect()
        tools = server.functions

    client = ScriptedClient(detailed=detailed)
    response = None
    error = None
    try:
        response = await client.get_response(
            [Message(role="user", contents=["run probe"])],
            options={"tools": tools, "tool_choice": "auto"},
        )
    except BaseException as exc:
        error = exc
    second = client.inputs[1] if len(client.inputs) > 1 else []
    visible, explicit, structured = extract_tool_result(second)
    observed_owner = "model" if len(client.inputs) > 1 else "host"
    violations = [] if observed_owner == "model" else ["O5"]
    return {
        "cell_id": cell_id,
        "framework": "microsoft-agent-framework",
        "framework_version": importlib.metadata.version("agent-framework-core"),
        "boundary": "native" if native else "mcp",
        "policy": "include_detailed_errors=True" if detailed else "include_detailed_errors=False",
        "stimulus": {"kind": "IMPLEMENTATION_EXCEPTION" if native else "ERROR_TEXT", "is_error": None if native else True, "text": ERROR_TEXT},
        "expected_owner": "model",
        "observed_owner": observed_owner,
        "model_visible_text": visible,
        "explicit_error_identity": explicit,
        "structured_preserved": structured,
        "loop_continued": len(client.inputs) > 1,
        "host_exception_type": type(error).__name__ if error else None,
        "host_exception_message": str(error) if error else None,
        "tool_attempts": attempts if native else server.attempts,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "final_text": response.text if response else None,
        "measurement_path": "public FunctionInvocationLayer loop",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cell_id", choices=["MAF-N-G", "MAF-N-D", "MAF-M-G", "MAF-M-D"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = await run(args.cell_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
