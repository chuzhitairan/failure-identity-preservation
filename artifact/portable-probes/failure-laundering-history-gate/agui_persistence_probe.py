"""Offline AG-UI/Strands persistence-reconciliation probe.

The same probe runs against the parent and fixed revisions of AG-UI PR #2363.
It uses the integration's public reconciliation functions and tiny in-memory
stand-ins for the session repository; no model or external service is used.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

from ag_ui_strands.client_proxy_tool import PROXY_RESULT_PLACEHOLDER
from ag_ui_strands.session_reconcile import reconcile_frontend_tool_results


class Repository:
    def __init__(self, stored_message: dict) -> None:
        self.item = SimpleNamespace(message=stored_message)
        self.update_count = 0

    def list_messages(self, session_id: str, agent_id: str) -> list[SimpleNamespace]:
        assert session_id == "session-1"
        assert agent_id == "agent-1"
        return [self.item]

    def update_message(self, session_id: str, agent_id: str, item: SimpleNamespace) -> None:
        assert item is self.item
        self.update_count += 1


def run_case(is_error: bool) -> dict:
    stored_message = {
        "role": "user",
        "content": [
            {
                "toolResult": {
                    "toolUseId": "native-1",
                    "content": [{"text": PROXY_RESULT_PLACEHOLDER}],
                    "status": "success",
                }
            }
        ],
    }
    live_message = json.loads(json.dumps(stored_message))
    repository = Repository(stored_message)
    session_manager = SimpleNamespace(
        session_id="session-1",
        session_repository=repository,
    )
    agent = SimpleNamespace(agent_id="agent-1", messages=[live_message])

    # The frozen current revision uses one native id end to end, so the
    # public reconciler's input can be constructed directly.
    pending = {"native-1": ("permission denied", is_error)}
    corrected = reconcile_frontend_tool_results(session_manager, agent, pending)
    stored_result = stored_message["content"][0]["toolResult"]
    live_result = live_message["content"][0]["toolResult"]
    return {
        "input_is_error": is_error,
        "corrected_ids": sorted(corrected),
        "persisted_content": stored_result["content"],
        "persisted_status": stored_result["status"],
        "live_status": live_result["status"],
        "repository_update_count": repository.update_count,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = {
        "path_id": "P10-02",
        "failure": run_case(True),
        "success_control": run_case(False),
        "api_calls": 0,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, sort_keys=True))


if __name__ == "__main__":
    main()
