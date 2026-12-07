from __future__ import annotations

import argparse
import asyncio
import copy
import importlib.metadata
import json
import sys
from collections.abc import Awaitable, Mapping, Sequence
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock

from agent_framework import (
    BaseChatClient,
    ChatResponse,
    ChatResponseUpdate,
    Content,
    FunctionInvocationLayer,
    FunctionInvocationConfiguration,
    Message,
    ResponseStream,
)
from agent_framework._mcp import MCPTool
from mcp import types
from mcp.client.session import ClientSession
try:
    from mcp.shared.exceptions import MCPError as McpError
except ImportError:  # MCP v1 compatibility
    from mcp.shared.exceptions import McpError  # type: ignore

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from observer_contract import (  # noqa: E402
    Observation,
    RawStimulus,
    classify_fate,
    classify_verdict,
)


COMMIT = None  # package-version pilot; source commit is resolved separately in the receipt
ERROR_TEXT = "E_RETRY: retry with id=good"
STRUCTURED = {"code": "E_RETRY", "retryable": True, "suggested_id": "good"}


class ScriptedClient(FunctionInvocationLayer[Any], BaseChatClient[Any]):
    """Public function-invocation path with deterministic model responses."""

    def __init__(self, *, detailed: bool = False) -> None:
        FunctionInvocationLayer.__init__(
            self,
            function_invocation_configuration=FunctionInvocationConfiguration(
                include_detailed_errors=detailed
            ),
        )
        BaseChatClient.__init__(self)
        self.iteration = 0
        self.inputs: list[list[Message]] = []

    def _inner_get_response(
        self,
        *,
        messages: Sequence[Message],
        stream: bool,
        options: Mapping[str, Any],
        **kwargs: Any,
    ) -> Awaitable[ChatResponse] | ResponseStream[ChatResponseUpdate, ChatResponse]:
        del kwargs
        if stream:
            raise NotImplementedError("Value Gate uses the non-streaming public loop")

        async def get_response() -> ChatResponse:
            self.inputs.append(copy.deepcopy(list(messages)))
            if self.iteration == 0:
                response = ChatResponse(
                    messages=Message(
                        role="assistant",
                        contents=[
                            Content.from_function_call(
                                call_id="call-1",
                                name="probe_tool",
                                arguments='{"id": "bad"}',
                            )
                        ],
                    )
                )
            else:
                response = ChatResponse(
                    messages=Message(role="assistant", contents=["scripted-final"])
                )
            self.iteration += 1
            return response

        return get_response()


class ScriptedMCPTool(MCPTool):
    def __init__(self, outcome: str) -> None:
        super().__init__(name="scripted", load_prompts=False, approval_mode="never_require")
        self.outcome = outcome
        self.raw_result: types.CallToolResult | None = None
        self.attempts = 0

    async def connect(self, *, reset: bool = False) -> None:
        del reset
        self.session = Mock(spec=ClientSession)
        self.session.send_ping = AsyncMock(return_value=None)
        self.session.list_tools = AsyncMock(
            return_value=types.ListToolsResult(
                tools=[
                    types.Tool(
                        name="probe_tool",
                        description="Deterministic error-channel probe",
                        inputSchema={
                            "type": "object",
                            "properties": {"id": {"type": "string"}},
                            "required": ["id"],
                        },
                    )
                ]
            )
        )

        async def call_tool(*args: Any, **kwargs: Any) -> types.CallToolResult:
            del args, kwargs
            self.attempts += 1
            if self.outcome == "IMPLEMENTATION_EXCEPTION":
                raise RuntimeError("implementation exploded")
            if self.outcome == "PROTOCOL_ERROR":
                raise McpError(types.ErrorData(code=-32602, message="invalid protocol params"))
            if self.outcome == "TIMEOUT_CANCEL":
                raise TimeoutError("scripted timeout")
            if self.outcome == "SUCCESS_TEXT":
                result = types.CallToolResult(
                    content=[types.TextContent(type="text", text="OK:good")],
                    isError=False,
                )
            elif self.outcome == "ERROR_TEXT":
                result = types.CallToolResult(
                    content=[types.TextContent(type="text", text=ERROR_TEXT)],
                    isError=True,
                )
            elif self.outcome == "ERROR_STRUCTURED":
                result = types.CallToolResult(
                    content=[types.TextContent(type="text", text=ERROR_TEXT)],
                    structuredContent=STRUCTURED,
                    isError=True,
                )
            else:
                raise AssertionError(self.outcome)
            self.raw_result = result
            return result

        self.session.call_tool = AsyncMock(side_effect=call_tool)
        self.is_connected = True
        await self.load_tools()

    def get_mcp_client(self):
        raise NotImplementedError


def stimulus_for(outcome: str) -> RawStimulus:
    if outcome == "SUCCESS_TEXT":
        return RawStimulus("SUCCESS_TEXT", False, "OK:good")
    if outcome == "ERROR_TEXT":
        return RawStimulus("ERROR_TEXT", True, ERROR_TEXT)
    if outcome == "ERROR_STRUCTURED":
        return RawStimulus("ERROR_STRUCTURED", True, ERROR_TEXT, STRUCTURED)
    if outcome == "IMPLEMENTATION_EXCEPTION":
        return RawStimulus("IMPLEMENTATION_EXCEPTION", None, None, exception_type="RuntimeError")
    if outcome == "PROTOCOL_ERROR":
        return RawStimulus("PROTOCOL_ERROR", None, None, exception_type="McpError")
    if outcome == "TIMEOUT_CANCEL":
        return RawStimulus("TIMEOUT_CANCEL", None, None, exception_type="TimeoutError")
    raise AssertionError(outcome)


def extract_tool_result(messages: list[Message]) -> tuple[str | None, bool | None, bool | None]:
    for message in messages:
        if message.role != "tool":
            continue
        for content in message.contents:
            if content.type != "function_result":
                continue
            text = str(content.result) if content.result is not None else None
            error = bool(content.exception) if content.exception is not None else False
            structured = STRUCTURED == content.result or "retryable" in (text or "")
            return text, error, structured
    return None, None, None


async def run(outcome: str, *, detailed: bool = False) -> dict[str, Any]:
    server = ScriptedMCPTool(outcome)
    client = ScriptedClient(detailed=detailed)
    host_exception: BaseException | None = None
    response: ChatResponse | None = None
    try:
        await server.connect()
        response = await client.get_response(
            [Message(role="user", contents=["run probe"])],
            options={"tools": server.functions, "tool_choice": "auto"},
        )
    except BaseException as exc:  # observation boundary deliberately includes cancellation
        host_exception = exc

    second_input = client.inputs[1] if len(client.inputs) > 1 else []
    visible_text, visible_error, structured_preserved = extract_tool_result(second_input)
    run_returned = response is not None and host_exception is None
    obs = Observation(
        framework="microsoft-agent-framework",
        framework_version=importlib.metadata.version("agent-framework-core"),
        source_commit=COMMIT,
        stimulus=stimulus_for(outcome),
        policy="include-detailed-errors" if detailed else "default-generic-errors",
        model_visible_text=visible_text,
        model_visible_error=(ERROR_TEXT in (visible_text or "")) or visible_error,
        explicit_error_identity=visible_error,
        structured_preserved=structured_preserved,
        loop_continued=len(client.inputs) > 1,
        run_returned=run_returned,
        host_exception_type=type(host_exception).__name__ if host_exception else None,
        workflow_status=(
            "recoverable_error"
            if visible_error
            else "success"
            if run_returned
            else "failed"
        ),
        retry_triggered=False,
        error_triggered=bool(visible_error or host_exception),
        tool_attempts=server.attempts,
        success_effects=1 if outcome == "SUCCESS_TEXT" and server.attempts else 0,
        upstream_documented=None,
        upstream_test_covered=outcome in {"ERROR_TEXT", "ERROR_STRUCTURED"},
        applicable_obligations=["O2", "O3", "O5", "O7"],
        declared_per_call_interface=True,
        documented_projection=True,
        official_raw_side_channel=True,
        configured_owner="model",
        observed_owner=("model" if len(client.inputs) > 1 else "host"),
        notes=[
            "MAF discovery cell: source parser was inspected before freeze",
            "FunctionInvocationLayer and MCPTool public execution path",
        ],
    )
    payload = obs.to_dict()
    payload["fate"] = classify_fate(obs)
    payload["verdict"] = classify_verdict(obs)
    payload["raw_protocol_result"] = (
        server.raw_result.model_dump(by_alias=True, exclude_none=False) if server.raw_result else None
    )
    payload["final_text"] = response.text if response else None
    payload["host_exception_message"] = str(host_exception) if host_exception else None
    return payload


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "outcome",
        choices=[
            "SUCCESS_TEXT",
            "ERROR_TEXT",
            "ERROR_STRUCTURED",
            "IMPLEMENTATION_EXCEPTION",
            "PROTOCOL_ERROR",
            "TIMEOUT_CANCEL",
        ],
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--detailed", action="store_true")
    args = parser.parse_args()
    rendered = json.dumps(
        await run(args.outcome, detailed=args.detailed),
        ensure_ascii=False,
        indent=2,
        default=str,
    )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    asyncio.run(main())
