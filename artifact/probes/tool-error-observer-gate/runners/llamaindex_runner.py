from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
import sys
from pathlib import Path
from typing import Any

from llama_index.core.tools import FunctionTool
from llama_index.core.tools.types import ToolOutput
from llama_index.core.agent.workflow import FunctionAgent
from llama_index.core.agent.workflow.workflow_events import ToolCallResult
from llama_index.core.llms import MockLLM
from llama_index.tools.mcp import McpToolSpec
from mcp import types

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from observer_contract import (  # noqa: E402
    Observation,
    RawStimulus,
    classify_verdict,
)


ERROR_TEXT = "E_RETRY: retry with id=good"


class FakeMCPClient:
    def __init__(self, *, failed: bool) -> None:
        self.failed = failed
        self.attempts = 0
        self.raw_result: types.CallToolResult | None = None

    async def list_tools(self) -> types.ListToolsResult:
        return types.ListToolsResult(
            tools=[
                types.Tool(
                    name="probe_tool",
                    description="Deterministic MCP probe",
                    inputSchema={"type": "object", "properties": {}},
                )
            ]
        )

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> types.CallToolResult:
        del name, arguments
        self.attempts += 1
        self.raw_result = types.CallToolResult(
            content=[types.TextContent(type="text", text=ERROR_TEXT if self.failed else "OK")],
            isError=self.failed,
        )
        return self.raw_result


class FakeStore:
    def __init__(self, memory: "FakeMemory") -> None:
        self.data: dict[str, Any] = {
            "num_tool_calls": 1,
            "current_tool_calls": [],
            "scratchpad": [],
            "memory": memory,
            "user_msg_str": "run probe",
        }

    async def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    async def set(self, key: str, value: Any) -> None:
        self.data[key] = value


class FakeMemory:
    def __init__(self) -> None:
        self.messages: list[Any] = []

    async def aput_messages(self, messages: list[Any]) -> None:
        self.messages.extend(messages)

    async def aget(self, input: str) -> list[Any]:
        del input
        return list(self.messages)


class FakeContext:
    def __init__(self) -> None:
        self.memory = FakeMemory()
        self.store = FakeStore(self.memory)

    def collect_events(self, event: Any, expected: list[type[Any]]) -> list[Any]:
        del expected
        return [event]


def failed_output() -> ToolOutput:
    return ToolOutput(
        content=ERROR_TEXT,
        tool_name="probe_tool",
        raw_input={},
        raw_output=None,
        is_error=True,
        exception=RuntimeError(ERROR_TEXT),
    )


async def run(case: str) -> dict[str, Any]:
    raw_failed = case != "SUCCESS"
    attempts = 0
    raw_receipt: dict[str, Any] | None = None

    if case == "RETURNED_TOOLOUTPUT_SYNC":
        def sync_tool() -> ToolOutput:
            nonlocal attempts
            attempts += 1
            return failed_output()

        output = FunctionTool.from_defaults(
            fn=sync_tool, name="probe_tool", return_direct=True
        ).call()
    elif case == "RETURNED_TOOLOUTPUT_ASYNC":
        async def async_tool() -> ToolOutput:
            nonlocal attempts
            attempts += 1
            return failed_output()

        output = await FunctionTool.from_defaults(
            async_fn=async_tool, name="probe_tool", return_direct=True
        ).acall()
    else:
        client = FakeMCPClient(failed=case == "MCP_IS_ERROR")
        tools = await McpToolSpec(client).to_tool_list_async()  # type: ignore[arg-type]
        output = await tools[0].acall()
        attempts = client.attempts
        raw_receipt = (
            client.raw_result.model_dump(by_alias=True, exclude_none=False)
            if client.raw_result
            else None
        )

    # Exercise LlamaIndex's real aggregate branch.  A return-direct failed call
    # should continue to the model, whereas an output mislabeled as success is
    # finalized immediately as a StopEvent.
    agent = FunctionAgent(tools=[], llm=MockLLM())
    aggregate_event = ToolCallResult(
        tool_name="probe_tool",
        tool_kwargs={},
        tool_id="call-1",
        tool_output=output,
        return_direct=True,
    )
    aggregate_result = await agent.aggregate_tool_results(FakeContext(), aggregate_event)  # type: ignore[arg-type]
    aggregate_type = type(aggregate_result).__name__

    lost_identity = raw_failed and output.is_error is False
    material_consequence = lost_identity and aggregate_type == "StopEvent"
    violations = ["O3", "O7"] if material_consequence else ["O3"] if lost_identity else []
    stimulus = RawStimulus(
        "ERROR_TEXT" if raw_failed else "SUCCESS_TEXT",
        raw_failed,
        ERROR_TEXT if raw_failed else "OK",
    )
    observation = Observation(
        framework="llama-index",
        framework_version=(
            f"core-{importlib.metadata.version('llama-index-core')}"
            f"/mcp-{importlib.metadata.version('llama-index-tools-mcp')}"
        ),
        source_commit=None,
        stimulus=stimulus,
        policy="function-tool-default" if case.startswith("RETURNED") else "mcp-tool-spec-default",
        model_visible_text=output.content,
        model_visible_error=output.is_error,
        explicit_error_identity=output.is_error,
        loop_continued=False,
        run_returned=True,
        workflow_status="failed" if output.is_error else "success",
        error_triggered=output.is_error,
        tool_attempts=attempts,
        success_effects=1 if case == "SUCCESS" and attempts else 0,
        upstream_documented=None,
        upstream_test_covered=False if lost_identity else None,
        applicable_obligations=["O3", "O5"],
        violated_obligations=violations,
        declared_per_call_interface=True,
        configured_owner="model-adapt" if raw_failed else "aggregate-finalize",
        observed_owner="aggregate-finalize" if aggregate_type == "StopEvent" else "model-adapt",
        configuration_restores_obligation=False if lost_identity else None,
        material_consequence=material_consequence,
        notes=[
            "The downstream consequence is measured with FunctionAgent.aggregate_tool_results and return_direct=True, not inferred from the ToolOutput alone."
        ],
    )
    payload = observation.to_dict()
    payload["verdict"] = classify_verdict(observation)
    payload["tool_output"] = {
        "content": output.content,
        "is_error": output.is_error,
        "exception_type": type(output.exception).__name__ if output.exception else None,
        "raw_output_type": type(output.raw_output).__name__,
    }
    payload["raw_protocol_result"] = raw_receipt
    payload["aggregate_result_type"] = aggregate_type
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "case",
        choices=[
            "RETURNED_TOOLOUTPUT_SYNC",
            "RETURNED_TOOLOUTPUT_ASYNC",
            "MCP_IS_ERROR",
            "SUCCESS",
        ],
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rendered = json.dumps(asyncio.run(run(args.case)), ensure_ascii=False, indent=2, default=str)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
