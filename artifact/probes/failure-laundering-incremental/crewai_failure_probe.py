"""Deterministic current probes for CrewAI typed failure ownership."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
from typing import Any

os.environ["LOCALAPPDATA"] = str(Path.cwd() / ".tmp" / "crewai-localappdata")
os.environ.setdefault("CREWAI_STORAGE_DIR", "failure-laundering-incremental")

import appdirs

_data_root = Path.cwd() / ".tmp" / "crewai-localappdata"
_data_root.mkdir(parents=True, exist_ok=True)
appdirs.user_data_dir = lambda *args, **kwargs: str(_data_root / "failure-laundering-incremental")

from crewai.tools import BaseTool
from crewai.tools.tool_failure import (
    ToolFailure,
    ToolFailurePolicy,
    ToolFailureReason,
    detect_tool_failure,
    handle_tool_failure,
)


ERROR_TEXT = "permission denied"


class FailureTool(BaseTool):
    name: str = "probe_failure"
    description: str = "Return a deterministic typed failure."

    def _run(self) -> Any:
        return ToolFailure(message=ERROR_TEXT, code="permission_denied")


class WorkingTool(BaseTool):
    name: str = "probe_working"
    description: str = "Return deterministic success."

    def _run(self, text: str) -> Any:
        return f"ok:{text}"


def p6_02() -> dict[str, Any]:
    tool = FailureTool(tool_failure_policy=ToolFailurePolicy.WARN, result_as_answer=True)
    raw = tool.run()
    failure = detect_tool_failure(raw)
    record = handle_tool_failure(
        failure,
        tool_name=tool.name,
        tool_args={},
        tool=tool,
    ) if failure else None
    result_as_answer_allowed = tool.result_as_answer and failure is None
    preserved = failure is raw and record is not None and not result_as_answer_allowed
    return {
        "path_id": "P6-02",
        "framework": "crewai",
        "version": importlib.metadata.version("crewai"),
        "source_failure": raw.model_dump(mode="json") if hasattr(raw, "model_dump") else str(raw),
        "detected_failure": failure.model_dump(mode="json") if failure and hasattr(failure, "model_dump") else str(failure),
        "policy_recorded": record is not None,
        "result_as_answer_allowed": result_as_answer_allowed,
        "success_control": {"detected_failure": detect_tool_failure("ok") is not None},
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


def p6_04() -> dict[str, Any]:
    tool = WorkingTool(max_usage_count=1)
    first = tool.run(text="first")
    second = tool.run(text="second")
    failure = detect_tool_failure(second)
    preserved = (
        first == "ok:first"
        and isinstance(second, ToolFailure)
        and second.reason is ToolFailureReason.USAGE_LIMIT
        and failure is second
    )
    return {
        "path_id": "P6-04",
        "framework": "crewai",
        "version": importlib.metadata.version("crewai"),
        "source_failure": {"kind": "usage_limit_exhaustion", "max_usage_count": 1},
        "first_output": first,
        "boundary_output": second.model_dump(mode="json") if hasattr(second, "model_dump") else str(second),
        "detected_failure_reason": failure.reason.value if failure else None,
        "verdict": "LEGAL_PRESERVATION" if preserved else "LAUNDERING_WITH_CONSEQUENCE",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path_id", choices=["P6-02", "P6-04"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = p6_02() if args.path_id == "P6-02" else p6_04()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
