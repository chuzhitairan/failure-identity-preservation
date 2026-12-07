"""Validate minimal source-level repairs for three Python implementation clusters.

The probe loads the exact source file from each pinned environment, applies a
small declared textual patch in memory, and executes the repaired mapper plus
the same first-party consumer used by the current-census probe.  It never calls
an external model or provider.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata
import importlib.util
import json
import sys
import types as pytypes
from pathlib import Path
from typing import Any


ERROR_TEXT = "permission denied"


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_patched_module(
    original_name: str,
    replacements: list[tuple[str, str]],
) -> tuple[pytypes.ModuleType, dict[str, Any]]:
    """Compile the pinned module after exact, single-occurrence replacements."""
    spec = importlib.util.find_spec(original_name)
    if spec is None or spec.origin is None:
        raise RuntimeError(f"cannot locate {original_name}")
    origin = Path(spec.origin)
    source = origin.read_text(encoding="utf-8")
    patched = source
    applied: list[dict[str, Any]] = []
    for old, new in replacements:
        count = patched.count(old)
        if count != 1:
            raise RuntimeError(
                f"expected one occurrence in {origin}, found {count}: {old[:80]!r}"
            )
        patched = patched.replace(old, new, 1)
        applied.append(
            {
                "old_sha256": sha256(old),
                "new_sha256": sha256(new),
                "occurrences": count,
            }
        )

    patched_name = original_name + "_repair_validation"
    module = pytypes.ModuleType(patched_name)
    module.__file__ = str(origin)
    module.__package__ = original_name.rpartition(".")[0]
    module.__spec__ = importlib.util.spec_from_loader(patched_name, loader=None)
    sys.modules[patched_name] = module
    exec(compile(patched, str(origin), "exec"), module.__dict__)
    return module, {
        "module": original_name,
        "source_path_suffix": "/".join(origin.parts[-5:]),
        "source_sha256": sha256(source),
        "patched_sha256": sha256(patched),
        "replacements": applied,
    }


def maf_python() -> dict[str, Any]:
    import httpx
    from agent_framework import Content, Message
    from agent_framework_ag_ui import AGUIChatClient
    import agent_framework_ag_ui._client as agui_client_module
    import agent_framework_ag_ui._message_adapters as released_adapters
    from agent_framework_bedrock import BedrockChatClient

    outbound_edit = (
        '                        "toolCallId": fr.call_id,\n',
        '                        "toolCallId": fr.call_id,\n'
        '                        "error": fr.exception,\n',
    )
    inbound_edit = (
        "contents=[Content.from_function_result(call_id=str(tool_call_id), result=func_result)],",
        "contents=[Content.from_function_result(\n"
        "                    call_id=str(tool_call_id),\n"
        "                    result=func_result,\n"
        "                    exception=msg.get(\"error\"),\n"
        "                )],",
    )
    outbound_module, outbound_patch = load_patched_module(
        "agent_framework_ag_ui._message_adapters", [outbound_edit]
    )
    inbound_module, inbound_patch = load_patched_module(
        "agent_framework_ag_ui._message_adapters", [inbound_edit]
    )
    module, patch = load_patched_module(
        "agent_framework_ag_ui._message_adapters", [outbound_edit, inbound_edit]
    )
    failure = Content.from_function_result(
        call_id="call-1", result=ERROR_TEXT, exception=ERROR_TEXT
    )
    success = Content.from_function_result(call_id="call-1", result="ok")
    empty_failure = Content.from_function_result(
        call_id="call-empty", result="", exception=""
    )
    diagnostic_success = Content.from_function_result(
        call_id="call-words", result="error failed permission denied"
    )

    def roundtrip(
        adapters: Any, content: Any
    ) -> tuple[dict[str, Any], Any, dict[str, Any]]:
        message = Message(role="tool", message_id="msg-1", contents=[content])
        wire = adapters.agent_framework_messages_to_agui([message])[0]
        restored = adapters.agui_messages_to_agent_framework([wire])[0].contents[0]
        consumer = object.__new__(BedrockChatClient)
        return wire, restored, consumer._convert_content_to_bedrock_block(restored)

    failure_wire, failure_restored, failure_request = roundtrip(module, failure)
    success_wire, success_restored, success_request = roundtrip(module, success)
    empty_wire, empty_restored, empty_request = roundtrip(module, empty_failure)
    words_wire, words_restored, words_request = roundtrip(module, diagnostic_success)

    def factorial_cell(adapters: Any) -> dict[str, Any]:
        wire, restored, request = roundtrip(adapters, failure)
        return {
            "wire_error": wire.get("error"),
            "restored_exception": restored.exception,
            "consumer_status": request["toolResult"]["status"],
            "call_id": {
                "wire": wire.get("toolCallId"),
                "restored": restored.call_id,
                "consumer": request["toolResult"]["toolUseId"],
            },
        }

    factorial = {
        "released": factorial_cell(released_adapters),
        "outbound_only": factorial_cell(outbound_module),
        "inbound_only": factorial_cell(inbound_module),
        "outbound_and_inbound": factorial_cell(module),
    }

    # P2-10 is a registered composition of the paired AG-UI serializers.  The
    # target read by the matched Bedrock consumer is the round-trip
    # FunctionResultContent.exception; ToolMessage.error is the intermediate
    # carrier.  Keep both observations so the causal comparison cannot be
    # confused with the two-edit source intervention below.
    released_wire, released_restored, released_request = roundtrip(
        released_adapters, failure
    )
    consumer = object.__new__(BedrockChatClient)
    preserved_request = consumer._convert_content_to_bedrock_block(failure)
    direct_success_request = consumer._convert_content_to_bedrock_block(success)
    matched_comparison = {
        "registered_route": "FunctionResultContent.exception -> AG-UI outbound -> ToolMessage.error -> AG-UI inbound -> FunctionResultContent.exception",
        "matched_consumer": "BedrockChatClient._convert_content_to_bedrock_block",
        "evaluated_failure": {
            "intermediate_wire_error": released_wire.get("error"),
            "target_exception": released_restored.exception,
            "consumer_status": released_request["toolResult"]["status"],
        },
        "preserved_failure": {
            "target_exception": failure.exception,
            "consumer_status": preserved_request["toolResult"]["status"],
        },
        "ordinary_success": {
            "target_exception": success.exception,
            "consumer_status": direct_success_request["toolResult"]["status"],
        },
    }

    async def public_request(content: Any, *, use_repaired_mapper: bool) -> dict[str, Any]:
        captured: dict[str, Any] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            captured.update(json.loads(request.content.decode("utf-8")))
            return httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                content=b"",
            )

        http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        client = AGUIChatClient(endpoint="https://local.invalid/agent", http_client=http_client)
        original_mapper = agui_client_module.agent_framework_messages_to_agui
        if use_repaired_mapper:
            agui_client_module.agent_framework_messages_to_agui = module.agent_framework_messages_to_agui
        try:
            message = Message(role="tool", message_id="msg-public", contents=[content])
            await client.get_response([message])
        finally:
            agui_client_module.agent_framework_messages_to_agui = original_mapper
            await http_client.aclose()
        return captured

    public_released_failure = asyncio.run(
        public_request(failure, use_repaired_mapper=False)
    )["messages"][0]
    public_repaired_failure = asyncio.run(
        public_request(failure, use_repaired_mapper=True)
    )["messages"][0]
    public_released_success = asyncio.run(
        public_request(success, use_repaired_mapper=False)
    )["messages"][0]
    public_repaired_success = asyncio.run(
        public_request(success, use_repaired_mapper=True)
    )["messages"][0]
    passed = (
        failure_wire.get("error") == ERROR_TEXT
        and failure_restored.exception == ERROR_TEXT
        and failure_request["toolResult"]["status"] == "error"
        and success_wire.get("error") is None
        and success_restored.exception is None
        and success_request["toolResult"]["status"] == "success"
        and failure_wire.get("toolCallId") == "call-1"
        and failure_restored.call_id == "call-1"
        and failure_request["toolResult"]["toolUseId"] == "call-1"
        and words_wire.get("error") is None
        and words_restored.exception is None
        and words_request["toolResult"]["status"] == "success"
        and public_released_failure.get("error") is None
        and public_repaired_failure.get("error") == ERROR_TEXT
        and public_repaired_failure.get("toolCallId") == "call-1"
        and public_released_success.get("error") is None
        and public_repaired_success.get("error") is None
        and factorial["released"]["wire_error"] is None
        and factorial["released"]["restored_exception"] is None
        and factorial["released"]["consumer_status"] == "success"
        and factorial["outbound_only"]["wire_error"] == ERROR_TEXT
        and factorial["outbound_only"]["restored_exception"] is None
        and factorial["outbound_only"]["consumer_status"] == "success"
        and factorial["inbound_only"]["wire_error"] is None
        and factorial["inbound_only"]["restored_exception"] is None
        and factorial["inbound_only"]["consumer_status"] == "success"
        and factorial["outbound_and_inbound"]["wire_error"] == ERROR_TEXT
        and factorial["outbound_and_inbound"]["restored_exception"] == ERROR_TEXT
        and factorial["outbound_and_inbound"]["consumer_status"] == "error"
        and matched_comparison["evaluated_failure"]["intermediate_wire_error"] is None
        and matched_comparison["evaluated_failure"]["target_exception"] is None
        and matched_comparison["evaluated_failure"]["consumer_status"] == "success"
        and matched_comparison["preserved_failure"]["target_exception"] == ERROR_TEXT
        and matched_comparison["preserved_failure"]["consumer_status"] == "error"
        and matched_comparison["ordinary_success"]["target_exception"] is None
        and matched_comparison["ordinary_success"]["consumer_status"] == "success"
    )
    return {
        "cluster": "MAF_AGUI_EXCEPTION_DROP",
        "representative_path": "P2-10",
        "package_version": importlib.metadata.version("agent-framework-ag-ui"),
        "patch": patch,
        "matched_comparison": matched_comparison,
        "factorial_intervention": {
            "design": "outbound_projection x inbound_reconstruction",
            "outbound_patch": outbound_patch,
            "inbound_patch": inbound_patch,
            "cells": factorial,
            "interpretation": {
                "outbound_projection": "sufficient to expose ToolMessage.error at the AG-UI public request",
                "inbound_reconstruction": "necessary with outbound projection for the round-trip Bedrock consumer to recover failure",
                "combined": "required for end-to-end exception -> AG-UI -> exception -> Bedrock error status",
            },
        },
        "failure": {
            "wire_error": failure_wire.get("error"),
            "restored_exception": failure_restored.exception,
            "consumer_status": failure_request["toolResult"]["status"],
        },
        "success": {
            "wire_error": success_wire.get("error"),
            "restored_exception": success_restored.exception,
            "consumer_status": success_request["toolResult"]["status"],
        },
        "controls": {
            "call_id_preserved": {
                "wire": failure_wire.get("toolCallId"),
                "restored": failure_restored.call_id,
                "consumer": failure_request["toolResult"]["toolUseId"],
            },
            "empty_exception_not_applicable": {
                "wire_error": empty_wire.get("error"),
                "restored_exception": empty_restored.exception,
                "consumer_status": empty_request["toolResult"]["status"],
                "reason": "The source carrier is the exception value itself; an empty string does not encode failure.",
            },
            "diagnostic_word_success": {
                "wire_error": words_wire.get("error"),
                "restored_exception": words_restored.exception,
                "consumer_status": words_request["toolResult"]["status"],
            },
            "public_entry": {
                "entry": "AGUIChatClient.get_response",
                "transport": "httpx.MockTransport",
                "released_failure_wire_error": public_released_failure.get("error"),
                "repaired_failure_wire_error": public_repaired_failure.get("error"),
                "failure_call_id": public_repaired_failure.get("toolCallId"),
                "released_success_wire_error": public_released_success.get("error"),
                "repaired_success_wire_error": public_repaired_success.get("error"),
            },
        },
        "repair_validation": "PASS" if passed else "FAIL",
    }


def google_adk() -> dict[str, Any]:
    import google.adk.models.interactions_utils as released_module
    from google.adk.models.llm_request import LlmRequest
    from google.adk.models.interactions_utils import _convert_part_to_interaction_content
    from google.genai.interactions import FunctionResultDelta, FunctionResultStep, Interaction, StepDelta

    module, patch = load_patched_module(
        "google.adk.models.interactions_utils",
        [
            (
                "response=_function_result_to_response(step.result),",
                "response=(\n"
                "                    {\"error\": step.result}\n"
                "                    if step.is_error\n"
                "                    else _function_result_to_response(step.result)\n"
                "                ),",
            ),
            (
                "response=_function_result_to_response(delta.result),",
                "response=(\n"
                "              {\"error\": delta.result}\n"
                "              if delta.is_error\n"
                "              else _function_result_to_response(delta.result)\n"
                "          ),",
            ),
        ],
    )

    failure_step = FunctionResultStep(
        call_id="call-1", name="probe_tool", result=ERROR_TEXT, is_error=True
    )
    success_step = FunctionResultStep(
        call_id="call-1", name="probe_tool", result="ok", is_error=False
    )
    empty_failure_step = FunctionResultStep(
        call_id="call-empty", name="probe_tool", result="", is_error=True
    )
    diagnostic_success_step = FunctionResultStep(
        call_id="call-words",
        name="probe_tool",
        result="error failed permission denied",
        is_error=False,
    )
    failure_part = module._convert_interaction_step_to_parts(failure_step)[0]
    success_part = module._convert_interaction_step_to_parts(success_step)[0]
    failure_request = _convert_part_to_interaction_content(failure_part)
    success_request = _convert_part_to_interaction_content(success_part)
    empty_part = module._convert_interaction_step_to_parts(empty_failure_step)[0]
    words_part = module._convert_interaction_step_to_parts(diagnostic_success_step)[0]
    empty_request = _convert_part_to_interaction_content(empty_part)
    words_request = _convert_part_to_interaction_content(words_part)

    event = StepDelta(
        index=0,
        delta=FunctionResultDelta(
            call_id="call-2", name="probe_tool", result=ERROR_TEXT, is_error=True
        ),
    )
    streamed = module.convert_interaction_event_to_llm_response(
        event, module._StreamState(), "interaction-1"
    )
    assert streamed is not None and streamed.content is not None
    stream_request = _convert_part_to_interaction_content(streamed.content.parts[0])

    class FakeInteractions:
        def __init__(self) -> None:
            self.requests: list[dict[str, Any]] = []

        async def create(self, **kwargs: Any) -> Interaction:
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return Interaction(
                    id="interaction-failure",
                    status="completed",
                    steps=[failure_step],
                )
            return Interaction(
                id="interaction-finished",
                status="completed",
                steps=[],
            )

    class FakeApiClient:
        def __init__(self) -> None:
            self.aio = pytypes.SimpleNamespace(interactions=FakeInteractions())

    async def public_two_turn(converter: pytypes.ModuleType) -> dict[str, Any]:
        client = FakeApiClient()
        first = [
            response
            async for response in converter.generate_content_via_interactions(
                client,
                LlmRequest(model="gemini-2.5-flash", contents=[]),
                stream=False,
            )
        ][0]
        if first.content is None:
            raise RuntimeError("public ADK response did not contain the function result")
        _ = [
            response
            async for response in converter.generate_content_via_interactions(
                client,
                LlmRequest(model="gemini-2.5-flash", contents=[first.content]),
                stream=False,
            )
        ]
        forwarded = client.aio.interactions.requests[1]["input"][0]
        return {
            "entry": "generate_content_via_interactions",
            "first_response_call_id": first.content.parts[0].function_response.id,
            "forwarded_call_id": forwarded["call_id"],
            "forwarded_is_error": forwarded["is_error"],
            "forwarded_result": forwarded["result"],
        }

    released_public = asyncio.run(public_two_turn(released_module))
    repaired_public = asyncio.run(public_two_turn(module))

    passed = (
        failure_part.function_response.response == {"error": ERROR_TEXT}
        and failure_request["is_error"] is True
        and success_request["is_error"] is False
        and stream_request["is_error"] is True
        and empty_part.function_response.response == {"error": ""}
        and empty_request["is_error"] is True
        and words_request["is_error"] is False
        and released_public["forwarded_is_error"] is False
        and repaired_public["forwarded_is_error"] is True
        and released_public["forwarded_call_id"] == "call-1"
        and repaired_public["forwarded_call_id"] == "call-1"
    )
    return {
        "cluster": "ADK_INTERACTIONS_IS_ERROR_DROP",
        "representative_paths": ["P7-04", "P7-05"],
        "package_version": importlib.metadata.version("google-adk"),
        "patch": patch,
        "nonstream_failure": {
            "response": failure_part.function_response.response,
            "consumer_is_error": failure_request["is_error"],
        },
        "stream_failure": {"consumer_is_error": stream_request["is_error"]},
        "success": {"consumer_is_error": success_request["is_error"]},
        "controls": {
            "empty_failure": {
                "response": empty_part.function_response.response,
                "consumer_is_error": empty_request["is_error"],
            },
            "diagnostic_word_success": {
                "response": words_part.function_response.response,
                "consumer_is_error": words_request["is_error"],
            },
            "call_identity": {
                "source": failure_step.call_id,
                "target": getattr(failure_part.function_response, "id", None),
                "consumer": failure_request.get("call_id"),
            },
            "public_entry": {
                "released": released_public,
                "repaired": repaired_public,
                "transport": "local fake interactions client",
            },
        },
        "repair_validation": "PASS" if passed else "FAIL",
    }


def llamaindex() -> dict[str, Any]:
    import llama_index.tools.mcp.base as mcp_base
    from llama_index.core.agent.workflow import FunctionAgent
    from llama_index.core.agent.workflow.workflow_events import ToolCallResult
    from llama_index.core.base.llms.types import ChatMessage, ChatResponse
    from llama_index.core.llms import MockLLM
    from llama_index.core.llms.function_calling import FunctionCallingLLM
    from llama_index.core.llms.llm import ToolSelection
    from llama_index.core.tools.types import ToolOutput
    from llama_index.tools.mcp import McpToolSpec
    from mcp import types as mcp_types

    sync_old = """        # Parse tool output into content blocks
        output_blocks = self._parse_tool_output(raw_output)

        # Default ToolOutput based on the raw output
        default_output = ToolOutput(
            blocks=output_blocks,
            tool_name=self.metadata.get_name(),
            raw_input={\"args\": args, \"kwargs\": tool_output_kwargs},
            raw_output=raw_output,
        )
        # Check for a sync callback override"""
    sync_new = """        # Preserve an already typed ToolOutput instead of reconstructing it
        if isinstance(raw_output, ToolOutput):
            default_output = raw_output
        else:
            output_blocks = self._parse_tool_output(raw_output)
            default_output = ToolOutput(
                blocks=output_blocks,
                tool_name=self.metadata.get_name(),
                raw_input={\"args\": args, \"kwargs\": tool_output_kwargs},
                raw_output=raw_output,
                is_error=bool(
                    getattr(raw_output, \"is_error\", getattr(raw_output, \"isError\", False))
                ),
            )
        # Check for a sync callback override"""
    async_old = sync_old.replace(
        "# Check for a sync callback override",
        "# Check for an async callback override",
    )
    async_new = sync_new.replace(
        "# Check for a sync callback override",
        "# Check for an async callback override",
    )
    module, patch = load_patched_module(
        "llama_index.core.tools.function_tool",
        [(sync_old, sync_new), (async_old, async_new)],
    )

    def failed_output(text: str = ERROR_TEXT) -> ToolOutput:
        return ToolOutput(
            content=text,
            tool_name="probe_tool",
            raw_input={},
            raw_output=None,
            is_error=True,
            exception=RuntimeError(text),
        )

    class FakeFunctionCallingSelf:
        metadata = type("Metadata", (), {"is_function_calling_model": True})()

        def chat_with_tools(self, *args: Any, **kwargs: Any) -> ChatResponse:
            return ChatResponse(message=ChatMessage(role="assistant", content=""))

        async def achat_with_tools(self, *args: Any, **kwargs: Any) -> ChatResponse:
            return self.chat_with_tools(*args, **kwargs)

        def get_tool_calls_from_response(
            self, *args: Any, **kwargs: Any
        ) -> list[ToolSelection]:
            return [
                ToolSelection(
                    tool_id="call-1", tool_name="probe_tool", tool_kwargs={}
                )
            ]

    class FakeMCPClient:
        def __init__(self, failed: bool) -> None:
            self.failed = failed

        async def list_tools(self) -> mcp_types.ListToolsResult:
            return mcp_types.ListToolsResult(
                tools=[
                    mcp_types.Tool(
                        name="probe_tool",
                        description="deterministic repair probe",
                        inputSchema={"type": "object", "properties": {}},
                    )
                ]
            )

        async def call_tool(
            self, name: str, arguments: dict[str, Any]
        ) -> mcp_types.CallToolResult:
            del name, arguments
            return mcp_types.CallToolResult(
                content=[
                    mcp_types.TextContent(
                        type="text", text=ERROR_TEXT if self.failed else "ok"
                    )
                ],
                isError=self.failed,
            )

    class FakeMemory:
        def __init__(self) -> None:
            self.messages: list[Any] = []

        async def aput_messages(self, messages: list[Any]) -> None:
            self.messages.extend(messages)

        async def aget(self, input: str) -> list[Any]:
            del input
            return list(self.messages)

    class FakeStore:
        def __init__(self, memory: FakeMemory) -> None:
            self.data: dict[str, Any] = {
                "num_tool_calls": 1,
                "current_tool_calls": [],
                "scratchpad": [],
                "memory": memory,
                "user_msg_str": "run repair probe",
            }

        async def get(self, key: str, default: Any = None) -> Any:
            return self.data.get(key, default)

        async def set(self, key: str, value: Any) -> None:
            self.data[key] = value

    class FakeContext:
        def __init__(self) -> None:
            self.memory = FakeMemory()
            self.store = FakeStore(self.memory)

        def collect_events(self, event: Any, expected: list[type[Any]]) -> list[Any]:
            del expected
            return [event]

    async def aggregate(output: ToolOutput) -> str:
        agent = FunctionAgent(tools=[], llm=MockLLM())
        event = ToolCallResult(
            tool_name="probe_tool",
            tool_kwargs={},
            tool_id="call-1",
            tool_output=output,
            return_direct=True,
        )
        result = await agent.aggregate_tool_results(FakeContext(), event)  # type: ignore[arg-type]
        return type(result).__name__

    failure_tool = module.FunctionTool.from_defaults(
        fn=failed_output, name="probe_tool"
    )
    direct = failure_tool.call()
    raised = None
    try:
        FunctionCallingLLM.predict_and_call(
            FakeFunctionCallingSelf(), [failure_tool], error_on_tool_error=True
        )
    except ValueError as exc:
        raised = str(exc)

    success_tool = module.FunctionTool.from_defaults(fn=lambda: "ok", name="probe_tool")
    success = success_tool.call()
    empty_failure_tool = module.FunctionTool.from_defaults(
        fn=lambda: failed_output(""), name="probe_tool"
    )
    empty_failure = empty_failure_tool.call()
    diagnostic_success_tool = module.FunctionTool.from_defaults(
        fn=lambda: "error failed permission denied", name="probe_tool"
    )
    diagnostic_success = diagnostic_success_tool.call()
    diagnostic_success_raised = None
    try:
        FunctionCallingLLM.predict_and_call(
            FakeFunctionCallingSelf(),
            [diagnostic_success_tool],
            error_on_tool_error=True,
        )
    except ValueError as exc:
        diagnostic_success_raised = str(exc)
    failure_finalizer = asyncio.run(aggregate(direct))
    success_finalizer = asyncio.run(aggregate(success))
    empty_failure_finalizer = asyncio.run(aggregate(empty_failure))

    async def repaired_mcp_flow(failed: bool) -> tuple[ToolOutput, str | None]:
        # McpToolSpec's public factory resolves FunctionTool through this module
        # binding. Replacing only that binding makes the public factory execute
        # the exact in-memory patched FunctionTool source compiled above.
        original_function_tool = mcp_base.FunctionTool
        mcp_base.FunctionTool = module.FunctionTool
        try:
            tools = await McpToolSpec(FakeMCPClient(failed)).to_tool_list_async()  # type: ignore[arg-type]
            output = await tools[0].acall()
            raised_message = None
            try:
                await FunctionCallingLLM.apredict_and_call(
                    FakeFunctionCallingSelf(),  # type: ignore[arg-type]
                    tools,
                    error_on_tool_error=True,
                )
            except ValueError as exc:
                raised_message = str(exc)
            return output, raised_message
        finally:
            mcp_base.FunctionTool = original_function_tool

    mcp_failure, mcp_failure_raised = asyncio.run(repaired_mcp_flow(True))
    mcp_success, mcp_success_raised = asyncio.run(repaired_mcp_flow(False))
    passed = (
        direct.is_error is True
        and raised is not None
        and failure_finalizer != "StopEvent"
        and success.is_error is False
        and success_finalizer == "StopEvent"
        and mcp_failure.is_error is True
        and mcp_failure_raised is not None
        and mcp_success.is_error is False
        and mcp_success_raised is None
        and empty_failure.is_error is True
        and empty_failure_finalizer != "StopEvent"
        and diagnostic_success.is_error is False
        and diagnostic_success.content == "error failed permission denied"
        and diagnostic_success_raised is None
        and direct.content == ERROR_TEXT
        and ERROR_TEXT in mcp_failure.content
    )
    return {
        "cluster": "LLAMAINDEX_TOOLOUTPUT_REWRAP",
        "representative_paths": ["P9-01", "P9-02", "P9-03", "P9-04"],
        "package_version": importlib.metadata.version("llama-index-core"),
        "patch": patch,
        "failure": {
            "is_error": direct.is_error,
            "consumer_raised": raised,
            "direct_finalization_result": failure_finalizer,
        },
        "success": {
            "is_error": success.is_error,
            "content": success.content,
            "direct_finalization_result": success_finalizer,
        },
        "controls": {
            "empty_failure": {
                "is_error": empty_failure.is_error,
                "content": empty_failure.content,
                "direct_finalization_result": empty_failure_finalizer,
            },
            "diagnostic_word_success": {
                "is_error": diagnostic_success.is_error,
                "content": diagnostic_success.content,
                "consumer_raised": diagnostic_success_raised,
            },
            "diagnostic_text_preserved": {
                "typed_failure": direct.content,
                "mcp_failure": mcp_failure.content,
            },
            "call_id_not_applicable": {
                "reason": "FunctionTool reconstructs ToolOutput; the call identifier is owned by ToolSelection/ToolCallResult rather than this target type.",
            },
        },
        "mcp_public_flow": {
            "path_id": "P9-04",
            "factory": "McpToolSpec.to_tool_list_async",
            "consumer": "FunctionCallingLLM.apredict_and_call",
            "patch_application": "real FunctionTool mapper source compiled in memory and bound into the public MCP factory",
            "failure_is_error": mcp_failure.is_error,
            "failure_consumer_raised": mcp_failure_raised,
            "success_is_error": mcp_success.is_error,
            "success_consumer_raised": mcp_success_raised,
        },
        "repair_validation": "PASS" if passed else "FAIL",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=["maf-python", "google-adk", "llamaindex"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = {
        "maf-python": maf_python,
        "google-adk": google_adk,
        "llamaindex": llamaindex,
    }[args.case]()
    payload["api_calls"] = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, default=str))
    if payload["repair_validation"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
