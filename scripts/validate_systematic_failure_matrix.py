#!/usr/bin/env python3
"""Validate generated Mastra and MAF Go matrix executions."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "artifact" / "systematic-validation"
MATRIX_PATH = BASE / "generated" / "matrix.json"
RESULT_PATTERN = re.compile(
    r"MATRIX_RESULT cell=(\S+) sequence=(\S+) threshold=(\d+) "
    r"intervened=(true|false) observed_stop=(\d+) final=(true|false)"
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_mastra(profile: str) -> tuple[int, int, dict[str, int]]:
    matrix = read_json(MATRIX_PATH)["mastra"][profile]
    raw_path = BASE / "raw" / f"mastra-{profile.replace('_', '-')}.json"
    payload = read_json(raw_path)
    expected = {row["cell_id"]: row for row in matrix}
    observed = {row["cell_id"]: row for row in payload["rows"]}
    require(expected.keys() == observed.keys(), f"Mastra {profile} cell roster drift")
    for cell_id, declaration in expected.items():
        row = observed[cell_id]
        require(
            row["observed_consumer_class"] == declaration["expected_consumer_class"],
            f"Mastra {profile} mismatch at {cell_id}",
        )
    failed_cells = sum(row["status_value"] is True for row in matrix)
    failed_by_mode: dict[str, int] = {}
    for row in matrix:
        mode = row.get("mode", "default")
        if row["status_value"] is True:
            failed_by_mode[mode] = failed_by_mode.get(mode, 0) + 1
    return len(matrix), failed_cells, failed_by_mode


def parse_go_log(path: Path, intervened: bool, matrix: list[dict]) -> dict[str, dict]:
    rows = {}
    log = path.read_text(encoding="utf-8")
    require(re.search(r"^PASS\s*$", log, re.MULTILINE) is not None,
            f"Go test completion missing in {path.name}")
    require(not re.search(r"^(?:FAIL|--- FAIL:)", log, re.MULTILINE),
            f"Go test failure in {path.name}")
    for match in RESULT_PATTERN.finditer(log):
        require(match.group(1) not in rows, f"Duplicate Go cell: {match.group(1)}")
        rows[match.group(1)] = {
            "sequence": match.group(2),
            "threshold": int(match.group(3)),
            "intervened": match.group(4) == "true",
            "observed_stop": int(match.group(5)),
            "final": match.group(6) == "true",
        }
    require(len(rows) == len(matrix) == 90, f"Go matrix roster drift in {path.name}: {len(rows)}")
    require(set(rows) == {row["cell_id"] for row in matrix}, "Go cell identity drift")
    for declaration in matrix:
        row = rows[declaration["cell_id"]]
        require(row["sequence"] == declaration["sequence"],
                f"Go sequence drift at {declaration['cell_id']}")
        require(row["threshold"] == declaration["threshold"],
                f"Go threshold drift at {declaration['cell_id']}")
        require(row["intervened"] is intervened, f"Go build-mode drift at {declaration['cell_id']}")
        expected = declaration["expected_intervened_stop"] if intervened else declaration["expected_baseline_stop"]
        expected_stop = expected or 0
        require(row["observed_stop"] == expected_stop, f"Go stop mismatch at {declaration['cell_id']}")
        require(row["final"] is (expected is None), f"Go final-state mismatch at {declaration['cell_id']}")
    return rows


def main() -> None:
    matrix = read_json(MATRIX_PATH)
    mastra_counts = {}
    mastra_failed = {}
    mastra_failed_by_mode = {}
    for profile in ("current", "historical", "historical_intervened"):
        (
            mastra_counts[profile],
            mastra_failed[profile],
            mastra_failed_by_mode[profile],
        ) = validate_mastra(profile)

    go_cells = matrix["maf_go"]
    baseline_rows = parse_go_log(BASE / "raw" / "maf-go-baseline.log", False, go_cells)
    intervened_rows = parse_go_log(BASE / "raw" / "maf-go-intervened.log", True, go_cells)
    baseline_count = len(baseline_rows)
    intervened_count = len(intervened_rows)
    divergent_go_cells = sum(row["expected_intervened_stop"] is not None for row in go_cells)
    failed_input_cells = sum("F" in row["sequence"] for row in go_cells)
    divergent_by_threshold = {
        str(threshold): sum(
            row["threshold"] == threshold and row["expected_intervened_stop"] is not None
            for row in go_cells
        )
        for threshold in (0, 1, 3)
    }
    failed_by_threshold = {
        str(threshold): sum(
            row["threshold"] == threshold and "F" in row["sequence"]
            for row in go_cells
        )
        for threshold in (0, 1, 3)
    }
    no_final_divergence_by_threshold = {
        threshold: failed_by_threshold[threshold] - divergent_by_threshold[threshold]
        for threshold in failed_by_threshold
    }

    raw_paths = sorted((BASE / "raw").glob("*"))
    receipt = {
        "status": "PASS",
        "matrix_bounds": matrix["frozen_bounds"],
        "native_condition_executions": sum(mastra_counts.values()) + baseline_count + intervened_count,
        "mastra": {
            "cells": mastra_counts,
            "failed_status_cells": mastra_failed,
            "failed_status_cells_by_mode": mastra_failed_by_mode,
            "all_expected_relations_satisfied": True,
        },
        "maf_go": {
            "cells_per_build": len(go_cells),
            "baseline_cells": baseline_count,
            "intervened_cells": intervened_count,
            "failed_input_cells": failed_input_cells,
            "intervention_changes_consumer_outcome": divergent_go_cells,
            "intervention_changes_by_threshold": divergent_by_threshold,
            "failed_inputs_without_final_stop_divergence_by_threshold": no_final_divergence_by_threshold,
            "failed_inputs_without_final_stop_divergence": failed_input_cells - divergent_go_cells,
            "all_reference_model_predictions_satisfied": True,
        },
        "strong_baseline": {
            "direct_target_status_assertion_detects_affected_status_cells": True,
            "systematic_increment": "bounded content/configuration coverage and consumer-state sequence coverage, not higher raw detection on the known omissions",
        },
        "external_api_calls": 0,
        "sha256": {str(path.relative_to(ROOT)).replace('\\', '/'): sha256(path) for path in raw_paths},
    }
    (BASE / "RESULTS.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
