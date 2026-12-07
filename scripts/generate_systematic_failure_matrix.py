#!/usr/bin/env python3
"""Generate the bounded status/content/configuration and state-sequence matrix."""

from __future__ import annotations

import itertools
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "artifact" / "systematic-validation" / "generated" / "matrix.json"


def mastra_cells(profile: str) -> list[dict]:
    modes = ["throw", "return"] if profile == "current" else ["throw"]
    cells: list[dict] = []
    for status_name, status_present, status_value in (
        ("failed", True, True),
        ("success", True, False),
        ("omitted", False, None),
    ):
        for content_name, text in (
            ("empty", ""),
            ("diagnostic", "permission denied"),
            ("success_words", "success completed"),
        ):
            for mode in modes:
                if profile == "current":
                    expected = "REJECTED" if status_value is True and mode == "throw" else "RESOLVED"
                elif profile == "historical":
                    expected = "RESOLVED"
                else:
                    expected = "REJECTED" if status_value is True else "RESOLVED"
                cells.append(
                    {
                        "cell_id": f"mastra-{profile}-{status_name}-{content_name}-{mode}",
                        "status_name": status_name,
                        "status_present": status_present,
                        "status_value": status_value,
                        "content_name": content_name,
                        "text": text,
                        "mode": mode,
                        "expected_consumer_class": expected,
                    }
                )
    return cells


def first_stop(sequence: str, threshold: int) -> int | None:
    consecutive = 0
    for index, symbol in enumerate(sequence, start=1):
        consecutive = consecutive + 1 if symbol == "F" else 0
        if consecutive > threshold:
            return index
    return None


def maf_go_cells() -> list[dict]:
    cells: list[dict] = []
    for length in range(1, 5):
        for symbols in itertools.product("FS", repeat=length):
            sequence = "".join(symbols)
            for threshold in (0, 1, 3):
                cells.append(
                    {
                        "cell_id": f"maf-go-{sequence}-limit-{threshold}",
                        "sequence": sequence,
                        "threshold": threshold,
                        "expected_baseline_stop": None,
                        "expected_intervened_stop": first_stop(sequence, threshold),
                    }
                )
    return cells


def main() -> None:
    payload = {
        "schema_version": "1.0",
        "frozen_bounds": {
            "mastra_statuses": ["failed", "success", "omitted"],
            "mastra_contents": ["empty", "diagnostic", "success_words"],
            "mastra_modes_current": ["throw", "return"],
            "maf_go_alphabet": ["F", "S"],
            "maf_go_max_sequence_length": 4,
            "maf_go_thresholds": [0, 1, 3],
        },
        "relations": {
            "failure_preservation": "failed input reaches the declared failure consumer class",
            "failure_loss": "failed input reaches the ordinary-success class and the status-restored input does not",
            "success_stability": "ordinary success keeps its consumer class after intervention",
            "declared_transfer_stop": "the target/consumer gate is not evaluated after an explicit ownership transfer",
        },
        "mastra": {
            "current": mastra_cells("current"),
            "historical": mastra_cells("historical"),
            "historical_intervened": mastra_cells("historical_intervened"),
        },
        "maf_go": maf_go_cells(),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT),
        "mastra_cells": sum(len(rows) for rows in payload["mastra"].values()),
        "maf_go_cells_per_build": len(payload["maf_go"]),
    }, indent=2))


if __name__ == "__main__":
    main()
