from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
from pathlib import Path
from typing import Any

from pydantic_ai import Agent, ModelRetry, ToolFailed
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_core import to_jsonable_python

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from observer_contract import (  # noqa: E402
    Observation,
    RawStimulus,
    classify_verdict,
)


ERROR_TEXT = "E_RETRY: retry with id=good"


def run(case: str) -> dict[str, Any]:
    attempts = 0
    model_calls = 0

    def model_function(messages: list[Any], info: AgentInfo) -> ModelResponse:
        del messages, info
        nonlocal model_calls
        model_calls += 1
        if model_calls == 1:
            return ModelResponse(parts=[ToolCallPart("probe_tool", {"id": "bad"})])
        return ModelResponse(parts=[TextPart("scripted-final")])

    def probe_tool(id: str) -> str:
        """Deterministic failure-semantics probe."""
        nonlocal attempts
        attempts += 1
        if case == "SUCCESS":
            return f"OK:{id}"
        if case == "MODEL_RETRY":
            raise ModelRetry(ERROR_TEXT)
        if case == "TOOL_FAILED":
            raise ToolFailed(ERROR_TEXT)
        if case == "ORDINARY_EXCEPTION":
            raise RuntimeError(ERROR_TEXT)
        raise AssertionError(case)

    agent = Agent(
        FunctionModel(model_function),
        tools=[probe_tool],
        retries={"tools": 1},
    )
    result = None
    host_exception: BaseException | None = None
    try:
        result = agent.run_sync("run probe")
    except BaseException as exc:
        host_exception = exc

    messages = result.all_messages() if result is not None else []
    parts = [part for message in messages for part in getattr(message, "parts", [])]
    serialized_parts = [to_jsonable_python(part) for part in parts]
    outcomes = [getattr(part, "outcome", None) for part in parts]
    has_retry_prompt = any(getattr(part, "part_kind", None) == "retry-prompt" for part in parts)
    has_failed_result = "failed" in outcomes

    if case == "SUCCESS":
        stimulus = RawStimulus("SUCCESS_TEXT", False, "OK:bad")
        configured_owner = "model"
        observed_owner = "model"
    elif case == "MODEL_RETRY":
        stimulus = RawStimulus("IMPLEMENTATION_EXCEPTION", None, ERROR_TEXT, exception_type="ModelRetry")
        configured_owner = "model-retry"
        observed_owner = "model-retry" if has_retry_prompt else "unknown"
    elif case == "TOOL_FAILED":
        stimulus = RawStimulus("ERROR_TEXT", True, ERROR_TEXT, exception_type="ToolFailed")
        configured_owner = "model-adapt"
        observed_owner = "model-adapt" if has_failed_result else "unknown"
    else:
        stimulus = RawStimulus("IMPLEMENTATION_EXCEPTION", None, ERROR_TEXT, exception_type="RuntimeError")
        configured_owner = "host"
        observed_owner = "host" if host_exception else "unknown"

    violations: list[str] = []
    if configured_owner != observed_owner:
        violations.append("O5")

    observation = Observation(
        framework="pydantic-ai",
        framework_version=importlib.metadata.version("pydantic-ai"),
        source_commit=None,
        stimulus=stimulus,
        policy=case.lower(),
        model_visible_text=json.dumps(serialized_parts, ensure_ascii=False),
        model_visible_error=has_retry_prompt or has_failed_result,
        explicit_error_identity=has_failed_result or has_retry_prompt,
        loop_continued=result is not None and len(messages) > 2,
        run_returned=result is not None,
        host_exception_type=type(host_exception).__name__ if host_exception else None,
        workflow_status="success" if result is not None else "failed",
        retry_triggered=has_retry_prompt,
        error_triggered=has_retry_prompt or has_failed_result or host_exception is not None,
        tool_attempts=attempts,
        success_effects=1 if case == "SUCCESS" and attempts else 0,
        upstream_documented=True,
        upstream_test_covered=None,
        applicable_obligations=["O3", "O5", "O6", "O7"],
        violated_obligations=violations,
        declared_per_call_interface=True,
        configured_owner=configured_owner,
        observed_owner=observed_owner,
        material_consequence=bool(violations),
    )
    payload = observation.to_dict()
    payload["verdict"] = classify_verdict(observation)
    payload["expected_owner"] = configured_owner
    payload["measurement_strength"] = "full-loop"
    payload["measurement_path"] = "public Agent + FunctionModel loop"
    payload["message_parts"] = serialized_parts
    payload["host_exception_message"] = str(host_exception) if host_exception else None
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "case", choices=["SUCCESS", "MODEL_RETRY", "TOOL_FAILED", "ORDINARY_EXCEPTION"]
    )
    parser.add_argument("--cell-id")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    payload = run(args.case)
    if args.cell_id:
        payload["cell_id"] = args.cell_id
    rendered = json.dumps(payload, ensure_ascii=False, indent=2, default=str)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
