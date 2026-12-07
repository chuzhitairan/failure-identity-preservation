"""Deterministic probe for P4-08: PydanticAI -> AG-UI failure export."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
from pathlib import Path

from ag_ui.core import ToolMessage
from pydantic_ai.messages import ModelRequest, ToolReturnPart
from pydantic_ai.ui.ag_ui import AGUIAdapter


def dump(outcome: str, content: str) -> ToolMessage:
    messages = AGUIAdapter.dump_messages(
        [
            ModelRequest(
                parts=[
                    ToolReturnPart(
                        tool_name="publish",
                        tool_call_id="call-1",
                        content=content,
                        outcome=outcome,
                    )
                ]
            )
        ]
    )
    tool_messages = [message for message in messages if isinstance(message, ToolMessage)]
    assert len(tool_messages) == 1
    return tool_messages[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    failed = dump("failed", "permission denied")
    success = dump("success", "ok")
    # Portable receipt: hash the exact installed adapter executed by this probe.
    import pydantic_ai.ui.ag_ui._adapter as adapter_module

    source = Path(inspect.getfile(adapter_module))
    receipt = {
        "path_id": "P4-08",
        "framework": "pydantic-ai",
        "source_failure": {"ToolReturnPart.outcome": "failed", "content": "permission denied"},
        "boundary_output": {
            key: value
            for key, value in failed.model_dump(by_alias=True, exclude_none=True).items()
            if key != "id"
        },
        "target_failure_carrier": {"ToolMessage.error": failed.error},
        "success_control": {
            "boundary_output": {
                key: value
                for key, value in success.model_dump(by_alias=True, exclude_none=True).items()
                if key != "id"
            },
            "error": success.error,
            "passed": success.error is None,
        },
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest().upper(),
        "verdict": "LEGAL_PRESERVATION",
    }
    assert failed.error == "permission denied"
    assert success.error is None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
