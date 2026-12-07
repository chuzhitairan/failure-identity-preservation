"""FC1: execute the registered serializer output in the actual request mapper."""
import argparse
import asyncio
from dataclasses import replace
import importlib.metadata
import json
from pathlib import Path
import platform

from ag_ui.core import AssistantMessage, FunctionCall, ToolCall, ToolMessage
from pydantic_ai.messages import ModelRequest, ToolReturnPart
from pydantic_ai.models import ModelRequestParameters
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.ui.ag_ui import AGUIAdapter


async def run():
    model = AnthropicModel("claude-sonnet-4-0", provider=AnthropicProvider(api_key="offline-no-request"))
    rows = []
    for condition, error, erase in [("failed", "permission denied", False),
                                     ("success", None, False),
                                     ("status_erased", "permission denied", True)]:
        loaded = AGUIAdapter.load_messages([
            AssistantMessage(id="assistant-1", toolCalls=[ToolCall(id="call-1", function=FunctionCall(name="publish", arguments="{}"))]),
            ToolMessage(id="tool-1", toolCallId="call-1", content="permission denied", error=error),
        ])
        request = next(m for m in loaded if isinstance(m, ModelRequest) and any(isinstance(p, ToolReturnPart) for p in m.parts))
        original = next(p for p in request.parts if isinstance(p, ToolReturnPart))
        assert original.outcome == ("failed" if error else "success")
        if erase:
            request = replace(request, parts=[replace(p, outcome="success") if p is original else p for p in request.parts])
        current = next(p for p in request.parts if isinstance(p, ToolReturnPart))
        assert current.content == original.content == "permission denied"
        assert current.tool_call_id == original.tool_call_id == "call-1"
        _, mapped = await model._map_message([request], ModelRequestParameters(), {})
        blocks = [b for m in mapped for b in m["content"] if isinstance(b, dict) and b.get("type") == "tool_result"]
        assert len(blocks) == 1
        block = blocks[0]
        expected = condition == "failed"
        assert block["is_error"] is expected
        assert block["tool_use_id"] == "call-1"
        assert "permission denied" in str(block["content"])
        rows.append({"condition": condition, "source_error": error,
                     "loaded_outcome": original.outcome, "consumer_input_outcome": current.outcome,
                     "actual_mapper_output_used": not erase, "intervention": "erase outcome" if erase else None,
                     "request_block": block})
    return {"case_id": "FC1", "status": "PASS", "python": platform.python_version(),
            "versions": {p: importlib.metadata.version(p) for p in ("pydantic-ai", "ag-ui-protocol", "anthropic")},
            "rows": rows, "model_or_provider_requests": 0,
            "scope": "Connected request-serialization consumer; no model behavior or general conformance claim"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = asyncio.run(run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
