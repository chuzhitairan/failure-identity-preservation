from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
import sys
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_mcp_adapters.tools import convert_mcp_tool_to_langchain_tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from mcp import Tool as MCPTool
from mcp import types
from mcp.shared.exceptions import McpError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from observer_contract import Observation, RawStimulus, classify_fate  # noqa: E402


ERROR_TEXT = "E_RETRY: retry with id=good"
STRUCTURED = {"code": "E_RETRY", "retryable": True, "suggested_id": "good"}


class ScriptedSession:
    def __init__(self, outcome: str) -> None:
        self.outcome = outcome
        self.attempts = 0
        self.raw_result: types.CallToolResult | None = None

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        progress_callback=None,
    ) -> types.CallToolResult:
        del name, arguments, progress_callback
        self.attempts += 1
        if self.outcome == "IMPLEMENTATION_EXCEPTION":
            raise RuntimeError("implementation exploded")
        if self.outcome == "PROTOCOL_ERROR":
            raise McpError(types.ErrorData(code=-32602, message="invalid protocol params"))
        if self.outcome == "TIMEOUT_CANCEL":
            raise TimeoutError("scripted timeout")
        if self.outcome == "SUCCESS_TEXT":
            result = types.CallToolResult(
                content=[types.TextContent(type="text", text="OK:good")], isError=False
            )
        elif self.outcome == "ERROR_TEXT":
            result = types.CallToolResult(
                content=[types.TextContent(type="text", text=ERROR_TEXT)], isError=True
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


async def run(outcome: str) -> dict[str, Any]:
    session = ScriptedSession(outcome)
    mcp_tool = MCPTool(
        name="probe_tool",
        description="Deterministic error-channel probe",
        inputSchema={
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    )
    tool = convert_mcp_tool_to_langchain_tool(
        session,  # type: ignore[arg-type]
        mcp_tool,
        server_name="scripted",
        handle_tool_errors=True,
    )

    model_inputs: list[list[Any]] = []

    async def scripted_model(state: MessagesState) -> dict[str, list[AIMessage]]:
        messages = list(state["messages"])
        model_inputs.append(messages)
        if not any(isinstance(message, ToolMessage) for message in messages):
            return {
                "messages": [
                    AIMessage(
                        content="",
                        tool_calls=[
                            {
                                "name": "probe_tool",
                                "args": {"id": "bad"},
                                "id": "call-1",
                                "type": "tool_call",
                            }
                        ],
                    )
                ]
            }
        return {"messages": [AIMessage(content="scripted-final")]}

    graph_builder = StateGraph(MessagesState)
    graph_builder.add_node("model", scripted_model)
    graph_builder.add_node("tools", ToolNode([tool]))
    graph_builder.add_edge(START, "model")
    graph_builder.add_conditional_edges("model", tools_condition, {"tools": "tools", "__end__": END})
    graph_builder.add_edge("tools", "model")
    graph = graph_builder.compile()

    result: dict[str, Any] | None = None
    host_exception: BaseException | None = None
    try:
        result = await graph.ainvoke({"messages": [HumanMessage(content="run probe")]})
    except BaseException as exc:
        host_exception = exc

    tool_message: ToolMessage | None = None
    if result is not None:
        tool_message = next(
            (message for message in result["messages"] if isinstance(message, ToolMessage)),
            None,
        )
    visible_text = str(tool_message.content) if tool_message else None
    explicit_error = (tool_message.status == "error") if tool_message else None
    semantic_error = (
        bool(explicit_error)
        or ERROR_TEXT in (visible_text or "")
        or "error" in (visible_text or "").lower()
    ) if tool_message else None
    artifact = tool_message.artifact if tool_message else None
    structured_preserved = bool(
        artifact is not None and getattr(artifact, "structured_content", None) == STRUCTURED
    )
    run_returned = result is not None and host_exception is None

    obs = Observation(
        framework="langchain-mcp-adapters+langgraph",
        framework_version=(
            f"adapters-{importlib.metadata.version('langchain-mcp-adapters')}"
            f"/langgraph-{importlib.metadata.version('langgraph')}"
        ),
        source_commit=None,
        stimulus=stimulus_for(outcome),
        policy=(
            "explicit-abort"
            if outcome in {"IMPLEMENTATION_EXCEPTION", "PROTOCOL_ERROR", "TIMEOUT_CANCEL"}
            else "handle_tool_errors=True+ToolNode-default"
        ),
        model_visible_text=visible_text,
        model_visible_error=semantic_error,
        explicit_error_identity=explicit_error,
        structured_preserved=structured_preserved,
        loop_continued=len(model_inputs) > 1,
        run_returned=run_returned,
        host_exception_type=type(host_exception).__name__ if host_exception else None,
        workflow_status=(
            "recoverable_error"
            if explicit_error
            else "success"
            if run_returned
            else "failed"
        ),
        retry_triggered=False,
        error_triggered=bool(explicit_error),
        tool_attempts=session.attempts,
        success_effects=1 if outcome == "SUCCESS_TEXT" and session.attempts else 0,
        upstream_documented=True,
        upstream_test_covered=True if outcome in {"ERROR_TEXT", "ERROR_STRUCTURED"} else None,
        notes=[
            "Public converter + ToolNode + StateGraph loop",
            "Default adapter policy explicitly documents status=error for isError=true",
        ],
    )
    payload = obs.to_dict()
    payload["fate"] = classify_fate(obs)
    payload["raw_protocol_result"] = (
        session.raw_result.model_dump(by_alias=True, exclude_none=False)
        if session.raw_result
        else None
    )
    payload["tool_message"] = tool_message.model_dump() if tool_message else None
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
    args = parser.parse_args()
    rendered = json.dumps(await run(args.outcome), ensure_ascii=False, indent=2, default=str)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    asyncio.run(main())
