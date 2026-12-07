from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
import os
from pathlib import Path
from types import SimpleNamespace

# CrewAI creates its application-data directory at import time.  Keep the
# development census self-contained in the writable workspace.
os.environ["LOCALAPPDATA"] = str(Path.cwd() / ".tmp" / "crewai-localappdata")
os.environ.setdefault("CREWAI_STORAGE_DIR", "tool-error-census")
import appdirs

_crew_data_root = Path.cwd() / ".tmp" / "crewai-localappdata"
_crew_data_root.mkdir(parents=True, exist_ok=True)
appdirs.user_data_dir = lambda *args, **kwargs: str(_crew_data_root / "tool-error-census")

from crewai.tools.mcp_native_tool import MCPNativeTool
from crewai.tools.tool_failure import (
    ToolExecutionFailedError,
    ToolFailure,
    ToolFailurePolicy,
    ToolFailureReason,
    detect_tool_failure,
    failure_from_exception,
    handle_tool_failure,
)


ERROR_TEXT = "E_RETRY: retry with id=good"


class NativeProbe:
    name = "probe_tool"

    def __init__(self, policy: str) -> None:
        self.tool_failure_policy = ToolFailurePolicy(policy)


class FakeMCPClient:
    def __init__(self) -> None:
        self.attempts = 0

    async def connect(self):
        return None

    async def disconnect(self):
        return None

    async def call_tool_result(self, name, args):
        del name, args
        self.attempts += 1
        return SimpleNamespace(content=ERROR_TEXT, is_error=True)


async def run(cell_id: str) -> dict:
    native = cell_id.startswith("CREW-N")
    policy = "raise" if cell_id.endswith("-H") else "warn"
    client = None
    if native:
        tool = NativeProbe(policy)
        attempts = 1
        try:
            raise RuntimeError(ERROR_TEXT)
        except RuntimeError as exc:
            raw = failure_from_exception(exc)
    else:
        client = FakeMCPClient()
        tool = MCPNativeTool(
            client_factory=lambda: client,
            tool_name="probe_tool",
            tool_schema={"description": "probe"},
            server_name="scripted",
        )
        tool.tool_failure_policy = ToolFailurePolicy(policy)
        raw = await tool._run_async(id="bad")
        attempts = client.attempts

    detected = detect_tool_failure(raw)
    record = None
    error = None
    try:
        if detected is not None:
            record = handle_tool_failure(
                detected,
                tool_name=tool.name,
                tool_args={"id": "bad"},
                tool=tool,
            )
    except BaseException as exc:
        error = exc
    owner = "host" if isinstance(error, ToolExecutionFailedError) else "agent-loop"
    expected = "host" if policy == "raise" else "agent-loop"
    violations = [] if owner == expected else ["O5"]
    return {
        "cell_id": cell_id,
        "framework": "crewai",
        "framework_version": importlib.metadata.version("crewai"),
        "boundary": "native" if native else "mcp",
        "policy": f"tool_failure_policy={policy}",
        "stimulus": {"kind": "IMPLEMENTATION_EXCEPTION" if native else "ERROR_TEXT", "is_error": None if native else True, "text": ERROR_TEXT},
        "expected_owner": expected,
        "observed_owner": owner,
        "model_visible_text": detected.as_agent_message() if detected and policy == "warn" else None,
        "explicit_error_identity": detected is not None,
        "failure_reason": detected.reason.value if detected else None,
        "failure_recorded": record is not None or isinstance(error, ToolExecutionFailedError),
        "host_exception_type": type(error).__name__ if error else None,
        "host_exception_message": str(error) if error else None,
        "tool_attempts": attempts,
        "violated_obligations": violations,
        "verdict": "OBLIGATION_VIOLATION" if violations else "LEGAL_RECOVERY",
        "material_consequence": bool(violations),
        "measurement_path": "public ToolFailure detection/policy path; MCP cell also executes MCPNativeTool",
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cell_id", choices=["CREW-N-W", "CREW-N-H", "CREW-M-W", "CREW-M-H"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = await run(args.cell_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(main())
