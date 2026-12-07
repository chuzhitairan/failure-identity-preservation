from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
from pathlib import Path
from typing import Any


ERROR_TEXT = "permission denied"


async def p2_02() -> dict[str, Any]:
    from agent_framework._mcp import MCPTool
    from agent_framework.exceptions import ToolExecutionException
    from mcp import types

    class FallbackProbe(MCPTool):
        async def _call_tool_as_task_create(self, tool_name, arguments, meta):
            del tool_name, arguments, meta
            return None, types.CallToolResult(
                content=[types.TextContent(type="text", text=ERROR_TEXT)],
                isError=True,
            )

    probe = FallbackProbe("probe", load_tools=True)
    probe._tool_param_names_by_name["probe_tool"] = set()
    error = None
    try:
        await probe.call_tool_as_task("probe_tool")
    except ToolExecutionException as exc:
        error = exc
    preserved = error is not None and ERROR_TEXT in str(error)
    return {
        "path_id": "P2-02",
        "framework": "agent-framework-core",
        "version": importlib.metadata.version("agent-framework-core"),
        "source_failure": {"CallToolResult.isError": True, "text": ERROR_TEXT},
        "boundary_exception": type(error).__name__ if error else None,
        "boundary_exception_text": str(error) if error else None,
        "downstream_owner": "host/tool-failure pipeline" if error else "normal-result pipeline",
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


def p2_10() -> dict[str, Any]:
    from agent_framework import Content, Message
    from agent_framework_ag_ui._message_adapters import (
        agent_framework_messages_to_agui,
        agui_messages_to_agent_framework,
    )

    def roundtrip(exception: str | None) -> tuple[dict[str, Any], Any]:
        message = Message(
            role="tool",
            message_id="msg-1",
            contents=[
                Content.from_function_result(
                    call_id="call-1",
                    result=ERROR_TEXT if exception else "ok",
                    exception=exception,
                )
            ],
        )
        wire = agent_framework_messages_to_agui([message])[0]
        restored = agui_messages_to_agent_framework([wire])[0].contents[0]
        return wire, restored

    failed_wire, failed_restored = roundtrip(ERROR_TEXT)
    success_wire, success_restored = roundtrip(None)
    source_failed = True
    wire_has_failure = bool(failed_wire.get("error") or failed_wire.get("isError") or failed_wire.get("is_error"))
    restored_failed = getattr(failed_restored, "exception", None) is not None
    control_success = not bool(
        success_wire.get("error") or success_wire.get("isError") or success_wire.get("is_error")
    ) and getattr(success_restored, "exception", None) is None
    violation = source_failed and not wire_has_failure and not restored_failed and control_success
    return {
        "path_id": "P2-10",
        "framework": "agent-framework-ag-ui",
        "version": importlib.metadata.version("agent-framework-ag-ui"),
        "source_failure": {"exception": ERROR_TEXT},
        "boundary_output": failed_wire,
        "restored_failure": {"exception": getattr(failed_restored, "exception", None)},
        "success_control": {
            "boundary_output": success_wire,
            "restored_exception": getattr(success_restored, "exception", None),
            "passed": control_success,
        },
        "verdict": "LAUNDERING_WITH_CONSEQUENCE" if violation else "LEGAL_PRESERVATION",
        "consequence": "AG-UI history round-trip restores a failed FunctionResultContent as a non-failed result"
        if violation
        else None,
    }


def p5_03() -> dict[str, Any]:
    from unittest.mock import Mock

    from langchain_core.messages import AIMessage, ToolMessage
    from langchain_core.tools import tool
    from langgraph.prebuilt import ToolNode

    @tool
    def probe_tool() -> str:
        """Raise a deterministic tool failure."""
        raise RuntimeError(ERROR_TEXT)

    node = ToolNode([probe_tool], handle_tool_errors=True)
    runtime = Mock()
    runtime.store = None
    runtime.context = None
    runtime.stream_writer = lambda *args, **kwargs: None
    outcome = node.invoke(
        {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[{"name": "probe_tool", "args": {}, "id": "call-1", "type": "tool_call"}],
                )
            ]
        },
        config={"configurable": {"__pregel_runtime": runtime}},
    )
    message = outcome["messages"][0]
    preserved = isinstance(message, ToolMessage) and message.status == "error"
    return {
        "path_id": "P5-03",
        "framework": "langgraph",
        "version": importlib.metadata.version("langgraph"),
        "source_failure": {"exception_type": "RuntimeError", "message": ERROR_TEXT},
        "boundary_output": message.model_dump(mode="json"),
        "downstream_routing_predicate": message.status == "error",
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


def p5_04() -> dict[str, Any]:
    from langchain.agents.middleware import ToolErrorMiddleware
    from langchain.agents.middleware.types import ToolCallRequest
    from langchain_core.messages import ToolMessage
    from langchain_core.tools import StructuredTool

    def function() -> str:
        """Raise a deterministic tool failure."""
        raise RuntimeError(ERROR_TEXT)

    tool = StructuredTool.from_function(function, name="probe_tool")
    request = ToolCallRequest(
        tool_call={"name": "probe_tool", "args": {}, "id": "call-1", "type": "tool_call"},
        tool=tool,
        state={},
        runtime=None,
    )
    middleware = ToolErrorMiddleware(on_error=lambda exc, req: str(exc))

    def handler(_: ToolCallRequest) -> ToolMessage:
        raise RuntimeError(ERROR_TEXT)

    message = middleware.wrap_tool_call(request, handler)
    preserved = isinstance(message, ToolMessage) and message.status == "error"
    return {
        "path_id": "P5-04",
        "framework": "langchain",
        "version": importlib.metadata.version("langchain"),
        "source_failure": {"exception_type": "RuntimeError", "message": ERROR_TEXT},
        "boundary_output": message.model_dump(mode="json"),
        "downstream_owner": "agent-loop" if preserved else "normal-success",
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


def p5_02() -> dict[str, Any]:
    from langchain_core.messages import ToolMessage
    from langchain_core.tools import StructuredTool, ToolException

    def function() -> str:
        """Raise a deterministic typed tool failure."""
        raise ToolException(ERROR_TEXT)

    tool = StructuredTool.from_function(
        function,
        name="probe_tool",
        description="deterministic typed failure",
        handle_tool_error=True,
    )
    message = tool.invoke(
        {"name": "probe_tool", "args": {}, "id": "call-1", "type": "tool_call"}
    )
    preserved = isinstance(message, ToolMessage) and message.status == "error"
    return {
        "path_id": "P5-02",
        "framework": "langchain-core",
        "version": importlib.metadata.version("langchain-core"),
        "source_failure": {"exception_type": "ToolException", "message": ERROR_TEXT},
        "boundary_output": message.model_dump(mode="json") if hasattr(message, "model_dump") else str(message),
        "downstream_status": getattr(message, "status", None),
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


def p5_07() -> dict[str, Any]:
    from langchain_core.messages import AIMessage
    from langchain_core.messages.block_translators.anthropic import _convert_to_v1_from_anthropic

    def convert(is_error: bool) -> dict[str, Any]:
        message = AIMessage(
            content=[
                {
                    "type": "mcp_tool_result",
                    "tool_use_id": "call-1",
                    "content": ERROR_TEXT if is_error else "ok",
                    "is_error": is_error,
                }
            ]
        )
        blocks = _convert_to_v1_from_anthropic(message)
        assert len(blocks) == 1
        return blocks[0]

    failed = convert(True)
    success = convert(False)
    preserved = failed.get("type") == "server_tool_result" and failed.get("status") == "error"
    control = success.get("type") == "server_tool_result" and success.get("status") == "success"
    return {
        "path_id": "P5-07",
        "framework": "langchain-core",
        "version": importlib.metadata.version("langchain-core"),
        "source_failure": {"mcp_tool_result.is_error": True, "content": ERROR_TEXT},
        "boundary_output": failed,
        "success_control": {"boundary_output": success, "passed": control},
        "verdict": "LEGAL_PRESERVATION" if preserved and control else "LAUNDERING_WITH_CONSEQUENCE",
    }


async def p8_02() -> dict[str, Any]:
    from autogen_core.tools import FunctionTool, StaticStreamWorkbench, ToolResult

    async def function() -> str:
        raise RuntimeError(ERROR_TEXT)

    workbench = StaticStreamWorkbench(
        tools=[FunctionTool(function, description="deterministic failure", name="probe_tool")]
    )
    outputs = [item async for item in workbench.call_tool_stream("probe_tool", {}, call_id="call-1")]
    terminal = outputs[-1]
    preserved = isinstance(terminal, ToolResult) and terminal.is_error
    return {
        "path_id": "P8-02",
        "framework": "autogen-core",
        "version": importlib.metadata.version("autogen-core"),
        "source_failure": {"exception_type": "RuntimeError", "message": ERROR_TEXT},
        "stream_items": [item.model_dump(mode="json") if hasattr(item, "model_dump") else str(item) for item in outputs],
        "terminal_is_error": getattr(terminal, "is_error", None),
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


async def p8_04() -> dict[str, Any]:
    from autogen_core import AgentId, FunctionCall, SingleThreadedAgentRuntime
    from autogen_core.models import CreateResult, ModelFamily, RequestUsage
    from autogen_core.tool_agent import ToolAgent, tool_agent_caller_loop
    from autogen_core.tools import FunctionTool
    from autogen_ext.models.replay import ReplayChatCompletionClient

    async def function() -> str:
        raise RuntimeError(ERROR_TEXT)

    first = CreateResult(
        content=[FunctionCall(id="call-1", name="probe_tool", arguments="{}")],
        finish_reason="function_calls",
        usage=RequestUsage(prompt_tokens=1, completion_tokens=1),
        cached=False,
    )
    second = CreateResult(
        content="done",
        finish_reason="stop",
        usage=RequestUsage(prompt_tokens=1, completion_tokens=1),
        cached=False,
    )
    client = ReplayChatCompletionClient(
        [first, second],
        model_info={
            "function_calling": True,
            "vision": False,
            "json_output": False,
            "family": ModelFamily.UNKNOWN,
            "structured_output": False,
        },
    )
    runtime = SingleThreadedAgentRuntime()
    await ToolAgent.register(
        runtime,
        "tool_agent",
        lambda: ToolAgent(
            description="deterministic probe",
            tools=[FunctionTool(function, name="probe_tool", description="deterministic failure")],
        ),
    )
    runtime.start()
    try:
        messages = await tool_agent_caller_loop(
            runtime,
            AgentId("tool_agent", "default"),
            client,
            [],
            tool_schema=[FunctionTool(function, name="probe_tool", description="deterministic failure")],
        )
    finally:
        await runtime.stop()
        await client.close()
    result_message = messages[1]
    typed_result = result_message.content[0]
    preserved = typed_result.is_error is True
    return {
        "path_id": "P8-04",
        "framework": "autogen-core",
        "version": importlib.metadata.version("autogen-core"),
        "source_failure": {"ToolExecutionException": ERROR_TEXT},
        "boundary_output": result_message.model_dump(mode="json"),
        "downstream_model_request_is_error": typed_result.is_error,
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


def p7_04() -> dict[str, Any]:
    from google.genai.interactions import FunctionResultStep

    from google.adk.models.interactions_utils import _convert_interaction_step_to_parts
    from google.adk.models.interactions_utils import _convert_part_to_interaction_content

    def roundtrip(is_error: bool) -> tuple[Any, Any]:
        step = FunctionResultStep(
            call_id="call-1",
            name="probe_tool",
            result=ERROR_TEXT if is_error else "ok",
            is_error=is_error,
        )
        parts = _convert_interaction_step_to_parts(step)
        assert len(parts) == 1 and parts[0].function_response is not None
        return parts[0].function_response, _convert_part_to_interaction_content(parts[0])

    failed_response, failed_outbound = roundtrip(True)
    success_response, success_outbound = roundtrip(False)
    failed_flag = failed_outbound.get("is_error")
    success_flag = success_outbound.get("is_error")
    violation = "error" not in failed_response.response and failed_flag is False and success_flag is False
    return {
        "path_id": "P7-04",
        "framework": "google-adk",
        "version": importlib.metadata.version("google-adk"),
        "source_failure": {"FunctionResultStep.is_error": True, "result": ERROR_TEXT},
        "boundary_output": failed_response.model_dump(mode="json"),
        "roundtrip_output": failed_outbound,
        "success_control": {
            "boundary_output": success_response.model_dump(mode="json"),
            "roundtrip_output": success_outbound,
            "passed": success_flag is False,
        },
        "verdict": "LAUNDERING_WITH_CONSEQUENCE" if violation else "LEGAL_PRESERVATION",
        "consequence": (
            "A non-streamed failed function result is persisted as a normal FunctionResponse and "
            "re-exported to the Interactions API with is_error=false"
            if violation
            else None
        ),
    }


def p7_05() -> dict[str, Any]:
    from google.genai.interactions import FunctionResultDelta, StepDelta

    from google.adk.models.interactions_utils import _StreamState
    from google.adk.models.interactions_utils import _convert_part_to_interaction_content
    from google.adk.models.interactions_utils import convert_interaction_event_to_llm_response

    def roundtrip(is_error: bool) -> tuple[Any, Any]:
        event = StepDelta(
            index=0,
            delta=FunctionResultDelta(
                call_id="call-1",
                name="probe_tool",
                result=ERROR_TEXT if is_error else "ok",
                is_error=is_error,
            ),
        )
        response = convert_interaction_event_to_llm_response(event, _StreamState(), "interaction-1")
        assert response is not None and response.content is not None
        part = response.content.parts[0]
        outbound = _convert_part_to_interaction_content(part)
        return part.function_response, outbound

    failed_response, failed_outbound = roundtrip(True)
    success_response, success_outbound = roundtrip(False)
    def field(value: Any, name: str) -> Any:
        if isinstance(value, dict):
            return value.get(name)
        return getattr(value, name, None)

    def dump(value: Any) -> Any:
        if hasattr(value, "model_dump"):
            return value.model_dump(mode="json")
        return value

    failed_outbound_flag = field(failed_outbound, "is_error")
    success_outbound_flag = field(success_outbound, "is_error")
    violation = (
        failed_response is not None
        and "error" not in failed_response.response
        and failed_outbound_flag is False
        and success_outbound_flag is False
    )
    return {
        "path_id": "P7-05",
        "framework": "google-adk",
        "version": importlib.metadata.version("google-adk"),
        "source_failure": {"FunctionResultDelta.is_error": True, "result": ERROR_TEXT},
        "boundary_output": failed_response.model_dump(mode="json") if failed_response else None,
        "roundtrip_output": dump(failed_outbound),
        "success_control": {
            "boundary_output": success_response.model_dump(mode="json") if success_response else None,
            "roundtrip_output": dump(success_outbound),
            "passed": success_outbound_flag is False,
        },
        "verdict": "LAUNDERING_WITH_CONSEQUENCE" if violation else "LEGAL_PRESERVATION",
        "consequence": (
            "A streamed failed function result is persisted as a normal FunctionResponse and "
            "re-exported to the Interactions API with is_error=false"
            if violation
            else None
        ),
    }


async def p8_06() -> dict[str, Any]:
    from autogen_agentchat.agents import AssistantAgent
    from autogen_core import FunctionCall
    from autogen_core.models import CreateResult, ModelFamily, RequestUsage
    from autogen_core.tools import FunctionTool
    from autogen_ext.models.replay import ReplayChatCompletionClient

    async def function() -> str:
        raise RuntimeError(ERROR_TEXT)

    first = CreateResult(
        content=[FunctionCall(id="call-1", name="probe_tool", arguments="{}")],
        finish_reason="function_calls",
        usage=RequestUsage(prompt_tokens=1, completion_tokens=1),
        cached=False,
    )
    client = ReplayChatCompletionClient(
        [first],
        model_info={
            "function_calling": True,
            "vision": False,
            "json_output": False,
            "family": ModelFamily.UNKNOWN,
            "structured_output": False,
        },
    )
    agent = AssistantAgent(
        "probe",
        model_client=client,
        tools=[FunctionTool(function, description="deterministic failure", name="probe_tool")],
        reflect_on_tool_use=False,
        tool_call_summary_format="{result}|is_error={is_error}",
    )
    result = await agent.run(task="run probe")
    await agent.close()
    summary = result.messages[-1]
    typed_results = getattr(summary, "results", [])
    preserved = bool(typed_results and typed_results[0].is_error)
    return {
        "path_id": "P8-06",
        "framework": "autogen-agentchat",
        "version": importlib.metadata.version("autogen-agentchat"),
        "source_failure": {"exception_type": "RuntimeError", "message": ERROR_TEXT},
        "terminal_summary": summary.model_dump(mode="json"),
        "typed_result_is_error": typed_results[0].is_error if typed_results else None,
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


async def run(path_id: str) -> dict[str, Any]:
    if path_id == "P2-02":
        return await p2_02()
    if path_id == "P2-10":
        return p2_10()
    if path_id == "P5-03":
        return p5_03()
    if path_id == "P5-04":
        return p5_04()
    if path_id == "P5-02":
        return p5_02()
    if path_id == "P5-07":
        return p5_07()
    if path_id == "P7-04":
        return p7_04()
    if path_id == "P7-05":
        return p7_05()
    if path_id == "P8-02":
        return await p8_02()
    if path_id == "P8-04":
        return await p8_04()
    if path_id == "P8-06":
        return await p8_06()
    raise ValueError(path_id)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "path_id",
        choices=[
            "P2-02",
            "P2-10",
            "P5-03",
            "P5-04",
            "P5-02",
            "P5-07",
            "P7-04",
            "P7-05",
            "P8-02",
            "P8-04",
            "P8-06",
        ],
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = await run(args.path_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
