"""Matched-consumer recheck for the REVISE ONCE decision.

This script does not call a model or provider.  It executes first-party
boundary and provider-wire mappers with three matched inputs:

1. the currently laundered failure path;
2. the same failure with its canonical target carrier preserved;
3. an ordinary success control.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
from typing import Any


ERROR_TEXT = "permission denied"


def _field(value: Any, name: str) -> Any:
    if isinstance(value, dict):
        return value.get(name)
    return getattr(value, name, None)


def maf_python_agui_to_bedrock() -> dict[str, Any]:
    """Continue the MAF AG-UI round-trip into the official Bedrock mapper."""
    from agent_framework import Content, Message
    from agent_framework_ag_ui._message_adapters import (
        agent_framework_messages_to_agui,
        agui_messages_to_agent_framework,
    )
    from agent_framework_bedrock import BedrockChatClient

    failed_content = Content.from_function_result(
        call_id="call-1", result=ERROR_TEXT, exception=ERROR_TEXT
    )
    failed_message = Message(
        role="tool", message_id="msg-1", contents=[failed_content]
    )
    agui_wire = agent_framework_messages_to_agui([failed_message])[0]
    restored = agui_messages_to_agent_framework([agui_wire])[0].contents[0]

    # Matched counterfactual: the boundary preserves the source failure carrier.
    preserved = Content.from_function_result(
        call_id="call-1", result=ERROR_TEXT, exception=ERROR_TEXT
    )
    success = Content.from_function_result(
        call_id="call-1", result="ok", exception=None
    )

    consumer = object.__new__(BedrockChatClient)
    laundered_wire = consumer._convert_content_to_bedrock_block(restored)
    preserved_wire = consumer._convert_content_to_bedrock_block(preserved)
    success_wire = consumer._convert_content_to_bedrock_block(success)

    laundered_status = laundered_wire["toolResult"]["status"]
    preserved_status = preserved_wire["toolResult"]["status"]
    success_status = success_wire["toolResult"]["status"]
    strict = (
        restored.exception is None
        and laundered_status == "success"
        and preserved_status == "error"
        and success_status == "success"
    )
    return {
        "case_id": "P2-10-CONSUMER",
        "path_id": "P2-10",
        "framework": "Microsoft Agent Framework Python",
        "versions": {
            "agent-framework-core": importlib.metadata.version("agent-framework-core"),
            "agent-framework-ag-ui": importlib.metadata.version("agent-framework-ag-ui"),
            "agent-framework-bedrock": importlib.metadata.version("agent-framework-bedrock"),
        },
        "source_failure": {"exception": ERROR_TEXT},
        "boundary_output": agui_wire,
        "restored_carrier": {"exception": restored.exception},
        "matched_consumer": "BedrockChatClient._convert_content_to_bedrock_block",
        "laundered_consumer_state": laundered_wire,
        "preserved_failure_consumer_state": preserved_wire,
        "success_consumer_state": success_wire,
        "transition": {
            "laundered": laundered_status,
            "preserved_failure": preserved_status,
            "ordinary_success": success_status,
        },
        "result_level": "STRICT_LAUNDERING" if strict else "CARRIER_LOSS",
        "consumer_transition_class": "provider_wire_failure_status" if strict else None,
        "api_calls": 0,
    }


def _adk_nonstream_part() -> Any:
    from google.genai.interactions import FunctionResultStep
    from google.adk.models.interactions_utils import _convert_interaction_step_to_parts

    step = FunctionResultStep(
        call_id="call-1",
        name="probe_tool",
        result=ERROR_TEXT,
        is_error=True,
    )
    return _convert_interaction_step_to_parts(step)[0]


def _adk_stream_part() -> Any:
    from google.genai.interactions import FunctionResultDelta, StepDelta
    from google.adk.models.interactions_utils import _StreamState
    from google.adk.models.interactions_utils import convert_interaction_event_to_llm_response

    event = StepDelta(
        index=0,
        delta=FunctionResultDelta(
            call_id="call-1",
            name="probe_tool",
            result=ERROR_TEXT,
            is_error=True,
        ),
    )
    response = convert_interaction_event_to_llm_response(
        event, _StreamState(), "interaction-1"
    )
    assert response is not None and response.content is not None
    return response.content.parts[0]


def google_adk_interactions(mode: str) -> dict[str, Any]:
    """Continue ADK inbound mapping into its official provider request mapper."""
    from google.genai import types
    from google.adk.models.interactions_utils import _convert_part_to_interaction_content

    laundered_part = _adk_nonstream_part() if mode == "nonstream" else _adk_stream_part()
    preserved_part = types.Part(
        function_response=types.FunctionResponse(
            id="call-1",
            name="probe_tool",
            response={"error": ERROR_TEXT},
        )
    )
    success_part = types.Part(
        function_response=types.FunctionResponse(
            id="call-1", name="probe_tool", response={"result": "ok"}
        )
    )

    laundered_wire = _convert_part_to_interaction_content(laundered_part)
    preserved_wire = _convert_part_to_interaction_content(preserved_part)
    success_wire = _convert_part_to_interaction_content(success_part)
    laundered_status = _field(laundered_wire, "is_error")
    preserved_status = _field(preserved_wire, "is_error")
    success_status = _field(success_wire, "is_error")
    strict = (
        laundered_part.function_response is not None
        and "error" not in laundered_part.function_response.response
        and laundered_status is False
        and preserved_status is True
        and success_status is False
    )
    path_id = "P7-04" if mode == "nonstream" else "P7-05"
    return {
        "case_id": f"{path_id}-CONSUMER",
        "path_id": path_id,
        "framework": "Google ADK Interactions",
        "version": importlib.metadata.version("google-adk"),
        "source_failure": {"is_error": True, "result": ERROR_TEXT},
        "boundary_output": laundered_part.function_response.model_dump(mode="json"),
        "matched_consumer": "interactions_utils._convert_part_to_interaction_content",
        "laundered_consumer_state": dict(laundered_wire),
        "preserved_failure_consumer_state": dict(preserved_wire),
        "success_consumer_state": dict(success_wire),
        "transition": {
            "laundered": laundered_status,
            "preserved_failure": preserved_status,
            "ordinary_success": success_status,
        },
        "result_level": "STRICT_LAUNDERING" if strict else "CARRIER_LOSS",
        "consumer_transition_class": "provider_wire_failure_status" if strict else None,
        "api_calls": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "case", choices=["maf-python-agui", "adk-nonstream", "adk-stream"]
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if args.case == "maf-python-agui":
        payload = maf_python_agui_to_bedrock()
    elif args.case == "adk-nonstream":
        payload = google_adk_interactions("nonstream")
    else:
        payload = google_adk_interactions("stream")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
