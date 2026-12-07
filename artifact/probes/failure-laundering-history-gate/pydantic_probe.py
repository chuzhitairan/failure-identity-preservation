"""Offline probe for PydanticAI failure-identity propagation.

Run this file inside a checked-out PydanticAI environment.  It exercises two
public integration boundaries without making provider or model requests:

1. AG-UI ``ToolMessage.error`` -> PydanticAI ``ToolReturnPart.outcome``.
2. PydanticAI failed ``ToolReturnPart`` -> Anthropic ``is_error``.
"""

from __future__ import annotations

import asyncio
import argparse
import json
from pathlib import Path

from ag_ui.core import AssistantMessage, FunctionCall, ToolCall, ToolMessage
from pydantic_ai.messages import ModelRequest, ToolReturnPart
from pydantic_ai.models import ModelRequestParameters
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.ui.ag_ui import AGUIAdapter


def ag_ui_outcome(error: str | None) -> str:
    messages = [
        AssistantMessage(
            id="assistant-1",
            toolCalls=[
                ToolCall(
                    id="call-1",
                    function=FunctionCall(name="publish", arguments="{}"),
                )
            ],
        ),
        ToolMessage(
            id="tool-1",
            toolCallId="call-1",
            content="insufficient_scope",
            error=error,
        ),
    ]
    loaded = AGUIAdapter.load_messages(messages)
    returns = [
        part
        for message in loaded
        if isinstance(message, ModelRequest)
        for part in message.parts
        if isinstance(part, ToolReturnPart)
    ]
    assert len(returns) == 1
    return returns[0].outcome


async def anthropic_is_error(outcome: str) -> bool:
    model = AnthropicModel(
        "claude-sonnet-4-0",
        provider=AnthropicProvider(api_key="offline-history-gate"),
    )
    message = ModelRequest(
        parts=[
            ToolReturnPart(
                tool_name="publish",
                tool_call_id="call-1",
                content="insufficient_scope",
                outcome=outcome,
            )
        ]
    )
    _, mapped = await model._map_message(
        [message],
        ModelRequestParameters(),
        {},
    )
    assert len(mapped) == 1
    content = mapped[0]["content"]
    assert isinstance(content, list) and len(content) == 1
    return bool(content[0]["is_error"])


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = {
        "path_id": "P4-09",
        "ag_ui_error_to_outcome": ag_ui_outcome("permission denied"),
        "ag_ui_success_to_outcome": ag_ui_outcome(None),
        "failed_outcome_to_anthropic_is_error": await anthropic_is_error("failed"),
        "success_outcome_to_anthropic_is_error": await anthropic_is_error("success"),
        "api_calls": 0,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, sort_keys=True))


if __name__ == "__main__":
    asyncio.run(main())
