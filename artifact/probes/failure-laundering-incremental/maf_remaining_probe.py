"""Deterministic probes for the final Microsoft Agent Framework denominator paths."""

from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any


ERROR_TEXT = "permission denied"


async def p2_03() -> dict[str, Any]:
    from agent_framework._mcp import MCPTool
    from agent_framework.exceptions import ToolExecutionException
    from mcp import types

    class Probe(MCPTool):
        def __init__(self, failed: bool) -> None:
            super().__init__("probe", load_tools=True)
            self.failed = failed

        async def _fetch_task_result(self, task_id: str) -> types.CallToolResult:
            del task_id
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=ERROR_TEXT if self.failed else "ok")],
                isError=self.failed,
            )

    async def execute(failed: bool) -> tuple[str | None, Any]:
        error = None
        value = None
        try:
            value = await Probe(failed)._handle_terminal_task(
                "probe_tool",
                "task-1",
                SimpleNamespace(status="completed", statusMessage=None),
                lambda payload: payload.content[0].text,
            )
        except ToolExecutionException as exc:
            error = str(exc)
        return error, value

    failed_error, failed_value = await execute(True)
    control_error, control_value = await execute(False)
    preserved = failed_error == ERROR_TEXT and failed_value is None
    control = control_error is None and control_value == "ok"
    return {
        "path_id": "P2-03",
        "framework": "agent-framework-core",
        "version": importlib.metadata.version("agent-framework-core"),
        "source_failure": {"task_result.isError": True, "content": ERROR_TEXT},
        "boundary_exception": failed_error,
        "success_control": {"exception": control_error, "value": control_value, "passed": control},
        "verdict": "LEGAL_PRESERVATION" if preserved and control else "LAUNDERING_WITH_CONSEQUENCE",
    }


def p2_07() -> dict[str, Any]:
    from agent_framework_bedrock import BedrockChatClient

    parser = object.__new__(BedrockChatClient)

    def convert(status: str, text: str) -> Any:
        contents = BedrockChatClient._parse_message_contents(
            parser,
            [{"toolResult": {"toolUseId": "call-1", "status": status, "content": [{"text": text}]}}],
        )
        assert len(contents) == 1
        return contents[0]

    failed = convert("error", ERROR_TEXT)
    success = convert("success", "ok")
    preserved = bool(getattr(failed, "exception", None))
    control = getattr(success, "exception", None) is None
    return {
        "path_id": "P2-07",
        "framework": "agent-framework-bedrock",
        "version": importlib.metadata.version("agent-framework-bedrock"),
        "source_failure": {"toolResult.status": "error", "content": ERROR_TEXT},
        "boundary_output": {
            "result": getattr(failed, "result", None),
            "exception": getattr(failed, "exception", None),
        },
        "success_control": {
            "result": getattr(success, "result", None),
            "exception": getattr(success, "exception", None),
            "passed": control,
        },
        "verdict": "LEGAL_PRESERVATION" if preserved and control else "LAUNDERING_WITH_CONSEQUENCE",
    }


async def p2_09() -> dict[str, Any]:
    from agent_framework.exceptions import AgentException
    from agent_framework_claude._agent import RawClaudeAgent
    from claude_agent_sdk import ResultMessage

    class FakeSelf:
        def _format_prompt(self, messages: Any) -> str:
            del messages
            return "probe"

        async def _apply_runtime_options(self, client: Any, options: Any) -> None:
            del client, options

    class FakeClient:
        def __init__(self, failed: bool) -> None:
            self.failed = failed

        async def query(self, prompt: str) -> None:
            assert prompt == "probe"

        async def receive_response(self):
            yield ResultMessage(
                subtype="success",
                duration_ms=1,
                duration_api_ms=1,
                is_error=self.failed,
                num_turns=1,
                session_id="session-1",
                total_cost_usd=0.0,
                usage={},
                result=ERROR_TEXT if self.failed else "ok",
                structured_output=None,
            )

    async def execute(failed: bool) -> tuple[str | None, list[Any]]:
        error = None
        updates: list[Any] = []
        try:
            stream = RawClaudeAgent._stream_run(
                FakeSelf(),  # type: ignore[arg-type]
                FakeClient(failed),  # type: ignore[arg-type]
                SimpleNamespace(service_session_id=None),
                "probe",
                None,
                {"structured_output": None},
            )
            updates = [item async for item in stream]
        except AgentException as exc:
            error = str(exc)
        return error, updates

    failed_error, _ = await execute(True)
    control_error, control_updates = await execute(False)
    preserved = failed_error == f"Claude API error: {ERROR_TEXT}"
    control = control_error is None
    return {
        "path_id": "P2-09",
        "framework": "agent-framework-claude",
        "version": importlib.metadata.version("agent-framework-claude"),
        "source_failure": {"ResultMessage.is_error": True, "result": ERROR_TEXT},
        "boundary_exception": failed_error,
        "success_control": {"exception": control_error, "update_count": len(control_updates), "passed": control},
        "verdict": "LEGAL_PRESERVATION" if preserved and control else "LAUNDERING_WITH_CONSEQUENCE",
    }


async def p2_11() -> dict[str, Any]:
    from agent_framework import Content
    from agent_framework_declarative._workflows._executors_mcp import InvokeMcpToolActionExecutor
    from agent_framework_declarative._workflows._mcp_handler import MCPToolResult

    class State:
        def __init__(self) -> None:
            self.values: dict[str, Any] = {}

        def set(self, path: str, value: Any) -> None:
            self.values[path] = value

        def append(self, path: str, value: Any) -> None:
            self.values.setdefault(path, []).append(value)

    class Context:
        def __init__(self) -> None:
            self.outputs: list[Any] = []

        async def yield_output(self, value: Any) -> None:
            self.outputs.append(value)

    async def execute(failed: bool) -> tuple[State, Context]:
        state, ctx = State(), Context()
        result = MCPToolResult(
            outputs=[Content.from_text(ERROR_TEXT if failed else "ok")],
            is_error=failed,
            error_message=ERROR_TEXT if failed else None,
        )
        await InvokeMcpToolActionExecutor._process_result(
            object.__new__(InvokeMcpToolActionExecutor),
            ctx=ctx,  # type: ignore[arg-type]
            state=state,  # type: ignore[arg-type]
            result=result,
            auto_send=False,
            conversation_id=None,
            output_messages_path=None,
            output_result_path="Local.Result",
        )
        return state, ctx

    failed_state, failed_ctx = await execute(True)
    success_state, success_ctx = await execute(False)
    failed_value = failed_state.values.get("Local.Result")
    success_value = success_state.values.get("Local.Result")
    preserved = failed_value == f"Error: {ERROR_TEXT}" and not failed_ctx.outputs
    control = success_value == ["ok"] and not success_ctx.outputs
    return {
        "path_id": "P2-11",
        "framework": "agent-framework-declarative",
        "version": importlib.metadata.version("agent-framework-declarative"),
        "source_failure": {"MCPToolResult.is_error": True, "error_message": ERROR_TEXT},
        "boundary_output_state": failed_value,
        "success_control": {"output_state": success_value, "passed": control},
        "verdict": "LEGAL_PRESERVATION" if preserved and control else "LAUNDERING_WITH_CONSEQUENCE",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path_id", choices=["P2-03", "P2-07", "P2-09", "P2-11"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    functions = {"P2-03": p2_03, "P2-07": p2_07, "P2-09": p2_09, "P2-11": p2_11}
    candidate = functions[args.path_id]()
    payload = await candidate if asyncio.iscoroutine(candidate) else candidate
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
