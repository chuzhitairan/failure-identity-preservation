from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path

from autogen_agentchat.agents import AssistantAgent
from autogen_core import FunctionCall
from autogen_core.models import CreateResult, ModelFamily, RequestUsage
from autogen_core.tools import FunctionTool
from autogen_ext.models.replay import ReplayChatCompletionClient


ERROR_TEXT = "E_RETRY: retry with id=good"


async def run_native() -> dict:
    attempts = 0

    async def probe_tool() -> str:
        nonlocal attempts
        attempts += 1
        raise RuntimeError(ERROR_TEXT)

    first = CreateResult(
        content=[FunctionCall(id="call-1", name="probe_tool", arguments="{}")],
        finish_reason="function_calls",
        usage=RequestUsage(prompt_tokens=1, completion_tokens=1),
        cached=False,
    )
    client = ReplayChatCompletionClient(
        [first, "scripted-final"],
        model_info={"function_calling": True, "vision": False, "json_output": False, "family": ModelFamily.UNKNOWN, "structured_output": False},
    )
    agent = AssistantAgent(
        "probe",
        model_client=client,
        tools=[FunctionTool(probe_tool, description="probe", name="probe_tool")],
        reflect_on_tool_use=True,
        max_tool_iterations=2,
    )
    result = await agent.run(task="run probe")
    states = await agent.save_state()
    await agent.close()
    messages = states.get("llm_context", {}).get("messages", [])
    dumped = [m.model_dump(mode="json") if hasattr(m, "model_dump") else m for m in messages]
    executions = [x for m in dumped if m.get("type") == "FunctionExecutionResultMessage" for x in m.get("content", [])]
    explicit = any((x.model_dump() if hasattr(x, "model_dump") else x).get("is_error") for x in executions)
    violations = [] if explicit else ["O3"]
    return {
        "cell_id": "AG-N-D",
        "framework": "autogen-agentchat",
        "framework_version": importlib.metadata.version("autogen-agentchat"),
        "boundary": "native",
        "policy": "default-AssistantAgent",
        "stimulus": {"kind": "IMPLEMENTATION_EXCEPTION", "is_error": None, "text": ERROR_TEXT},
        "expected_owner": "agent-loop",
        "observed_owner": "agent-loop",
        "model_visible_text": json.dumps(dumped, ensure_ascii=False, default=str),
        "explicit_error_identity": explicit,
        "tool_attempts": attempts,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "final_text": getattr(result.messages[-1], "content", None),
        "measurement_path": "public AssistantAgent + FunctionTool + ReplayChatCompletionClient",
    }


async def run_mcp() -> dict:
    from autogen_ext.tools.mcp import McpWorkbench, StdioServerParams
    from mcp.types import CallToolResult, TextContent

    class FakeActor:
        initialize_result = None

        async def call(self, method, args):
            del method, args
            loop = asyncio.get_running_loop()
            future = loop.create_future()
            future.set_result(CallToolResult(content=[TextContent(type="text", text=ERROR_TEXT)], isError=True))
            return future

    wb = McpWorkbench(StdioServerParams(command="unused", args=[]))
    wb._actor = FakeActor()
    result = await wb.call_tool("probe_tool", {"id": "bad"}, call_id="call-1")
    explicit = bool(result.is_error)
    violations = [] if explicit else ["O3"]
    return {
        "cell_id": "AG-M-D",
        "framework": "autogen-ext",
        "framework_version": importlib.metadata.version("autogen-ext"),
        "boundary": "mcp",
        "policy": "default-McpWorkbench",
        "stimulus": {"kind": "ERROR_TEXT", "is_error": True, "text": ERROR_TEXT},
        "expected_owner": "agent-loop",
        "observed_owner": "agent-loop",
        "model_visible_text": json.dumps(result.model_dump(mode="json"), ensure_ascii=False, default=str),
        "explicit_error_identity": explicit,
        "tool_attempts": 1,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "measurement_path": "public McpWorkbench.call_tool conversion with deterministic actor",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cell_id", choices=["AG-N-D", "AG-M-D"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = await run_native() if args.cell_id == "AG-N-D" else await run_mcp()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
