#!/usr/bin/env python3
"""Validate native MAF Go consecutive-error counter traces against the frozen matrix and recurrence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE_DIR = ROOT / "artifact" / "go-counter-trace"
RESULTS_PATH = TRACE_DIR / "RESULTS.json"
MATRIX_PATH = ROOT / "artifact" / "systematic-validation" / "generated" / "matrix.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected_recurrence(sequence: str, limit: int, variant: str) -> tuple[list[int], int]:
    """Compute exact expected native errCount trace and stopping call (0 if continues)."""
    c = 0
    trace: list[int] = []
    for idx, sym in enumerate(sequence, start=1):
        if variant == "original":
            c = 0
            trace.append(c)
            continue
        if sym == "F":
            if variant == "wrapper_edit" and c >= limit:
                # processFunctionCalls short-circuits when captureCurrentIterationErrors is false
                # (errCount >= maximumConsecutiveErrorsPerRequest) before incrementing errCount.
                trace.append(c)
                return trace, idx
            c += 1
            trace.append(c)
            if c > limit:
                return trace, idx
        else:
            c = 0
            trace.append(c)
    return trace, 0


def main() -> None:
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))["maf_go"]
    assert results["status"] == "PASS"
    assert results["matrix_sha256"] == sha256(MATRIX_PATH)
    assert results["trace_patch_sha256"] == sha256(TRACE_DIR / "autocall-counter-trace.patch")
    assert len(matrix) == 90

    matrix_by_id = {row["cell_id"]: row for row in matrix}
    variants_data: dict[str, dict[str, dict]] = {}

    for variant in ("original", "wrapper_edit", "target_edit"):
        meta = results["variants"][variant]
        json_path = ROOT / meta["traces_json"]
        log_path = ROOT / meta["traces_log"]
        assert sha256(json_path) == meta["traces_json_sha256"], f"hash mismatch: {json_path}"
        assert sha256(log_path) == meta["traces_log_sha256"], f"hash mismatch: {log_path}"

        payload = json.loads(json_path.read_text(encoding="utf-8"))
        assert payload["variant"] == variant
        cells = payload["cells"]
        assert len(cells) == 90
        cell_map = {c["cell_id"]: c for c in cells}
        assert set(cell_map) == set(matrix_by_id)
        variants_data[variant] = cell_map

        for cid, mrow in matrix_by_id.items():
            cell = cell_map[cid]
            seq = mrow["sequence"]
            limit = mrow["threshold"]
            assert cell["sequence"] == seq
            assert cell["threshold"] == limit
            exp_trace, exp_stop = expected_recurrence(seq, limit, variant)
            assert cell["counter_sequence"] == exp_trace, (
                f"{variant} {cid} ({seq}, L={limit}): got {cell['counter_sequence']}, want {exp_trace}"
            )
            assert cell["observed_stop"] == exp_stop, (
                f"{variant} {cid}: got stop={cell['observed_stop']}, want {exp_stop}"
            )
            assert cell["final_reached"] == (exp_stop == 0)
            matrix_stop = mrow["expected_baseline_stop"] if variant == "original" else mrow["expected_intervened_stop"]
            assert (0 if matrix_stop is None else matrix_stop) == exp_stop

            # Check exact stop_path mechanics
            for s_idx, step in enumerate(cell["steps"]):
                is_last = s_idx == len(cell["steps"]) - 1
                if exp_stop != 0 and is_last:
                    expected_path = "short_circuit_exception" if variant == "wrapper_edit" else "threshold_exceeded"
                    assert step["stopped"] is True and step["stop_path"] == expected_path
                else:
                    assert step["stopped"] is False and step["stop_path"] == "continue"

    # Cross-check key Reviewer-3 reset example: F-S-F-F at limit 3
    fsff_l3 = [c for c, r in matrix_by_id.items() if r["sequence"] == "FSFF" and r["threshold"] == 3]
    assert len(fsff_l3) == 1
    cid_l3 = fsff_l3[0]
    assert variants_data["original"][cid_l3]["counter_sequence"] == [0, 0, 0, 0]
    assert variants_data["wrapper_edit"][cid_l3]["counter_sequence"] == [1, 0, 1, 2]
    assert variants_data["target_edit"][cid_l3]["counter_sequence"] == [1, 0, 1, 2]
    assert variants_data["original"][cid_l3]["final_reached"] is True
    assert variants_data["wrapper_edit"][cid_l3]["final_reached"] is True
    assert variants_data["target_edit"][cid_l3]["final_reached"] is True

    # Cross-check reset-to-zero mid-trace excursion: F-F-S at limit 3
    ffs_l3 = [c for c, r in matrix_by_id.items() if r["sequence"] == "FFS" and r["threshold"] == 3]
    assert len(ffs_l3) == 1
    cid_ffs_l3 = ffs_l3[0]
    assert variants_data["original"][cid_ffs_l3]["counter_sequence"] == [0, 0, 0]
    assert variants_data["wrapper_edit"][cid_ffs_l3]["counter_sequence"] == [1, 2, 0]
    assert variants_data["target_edit"][cid_ffs_l3]["counter_sequence"] == [1, 2, 0]

    # Cross-check F-S-F-F at limit 1 (reset on call 2, stops on call 4)
    fsff_l1 = [c for c, r in matrix_by_id.items() if r["sequence"] == "FSFF" and r["threshold"] == 1]
    assert len(fsff_l1) == 1
    cid_l1 = fsff_l1[0]
    assert variants_data["original"][cid_l1]["counter_sequence"] == [0, 0, 0, 0]
    assert variants_data["wrapper_edit"][cid_l1]["counter_sequence"] == [1, 0, 1, 1]
    assert variants_data["target_edit"][cid_l1]["counter_sequence"] == [1, 0, 1, 2]
    assert variants_data["wrapper_edit"][cid_l1]["observed_stop"] == 4
    assert variants_data["target_edit"][cid_l1]["observed_stop"] == 4

    # Verify identical-decision failure-cell divergence stats
    same_decision_fail = 0
    divergent_any_step = 0
    divergent_final = 0
    reset_to_zero_at_end = 0
    for cid, mrow in matrix_by_id.items():
        if "F" not in mrow["sequence"]:
            continue
        o = variants_data["original"][cid]
        w = variants_data["wrapper_edit"][cid]
        t = variants_data["target_edit"][cid]
        if o["final_reached"] and w["final_reached"] and t["final_reached"]:
            same_decision_fail += 1
            assert w["counter_sequence"] == t["counter_sequence"]
            if w["counter_sequence"] != o["counter_sequence"]:
                divergent_any_step += 1
            if w["final_err_count"] != o["final_err_count"]:
                divergent_final += 1
            elif w["counter_sequence"] != o["counter_sequence"]:
                reset_to_zero_at_end += 1

    assert same_decision_fail == results["same_decision_failure_cells"] == 39
    assert divergent_any_step == results["same_decision_divergent_any_step"] == 39
    assert divergent_final == results["same_decision_divergent_final_counter"] == 21
    assert reset_to_zero_at_end == 18

    print(json.dumps({
        "status": "PASS",
        "variants_checked": 3,
        "cells_per_variant": 90,
        "total_traced_executions": 270,
        "same_decision_failure_cells": same_decision_fail,
        "same_decision_divergent_any_step": divergent_any_step,
        "same_decision_divergent_final_counter": divergent_final,
        "same_decision_reset_to_zero_at_end": reset_to_zero_at_end,
        "fsff_limit_3": {
            "original": variants_data["original"][cid_l3]["counter_sequence"],
            "wrapper_edit": variants_data["wrapper_edit"][cid_l3]["counter_sequence"],
            "target_edit": variants_data["target_edit"][cid_l3]["counter_sequence"],
        },
        "ffs_limit_3": {
            "original": variants_data["original"][cid_ffs_l3]["counter_sequence"],
            "wrapper_edit": variants_data["wrapper_edit"][cid_ffs_l3]["counter_sequence"],
            "target_edit": variants_data["target_edit"][cid_ffs_l3]["counter_sequence"],
        },
        "fsff_limit_1": {
            "original": variants_data["original"][cid_l1]["counter_sequence"],
            "wrapper_edit": variants_data["wrapper_edit"][cid_l1]["counter_sequence"],
            "target_edit": variants_data["target_edit"][cid_l1]["counter_sequence"],
        },
    }, indent=2))


if __name__ == "__main__":
    main()
