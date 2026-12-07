#!/usr/bin/env python3
"""Join historical comparison labels to an explicit execution-scope audit.

A PASS receipt or a nonempty consumer name does not prove consumer execution.
This script checks the manual audit's links and counts, not its judgments.
"""
from __future__ import annotations
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_csv(relative):
    with (ROOT / relative).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    historical = {r["path_id"]: r for r in read_csv("data/current/boundaries-final.csv") if r["result_level"] == "LEGAL"}
    registry = {r["path_id"]: r for r in read_csv("artifact/current-reproduction-registry.csv")}
    designs = {r["path_id"]: r for r in read_csv("data/current/conforming-design-audit.csv")}
    audit = {r["path_id"]: r for r in read_csv("data/current/consumer-execution-audit.csv")}
    assert len(historical) == 31 and historical.keys() == designs.keys() == audit.keys()
    rows = []
    for path_id in sorted(historical):
        receipt, design, scope = registry[path_id], designs[path_id], audit[path_id]
        assert receipt["formal_clean_status"] == "CLEAN_RERUN_01_PASS"
        assert (ROOT / scope["probe"]).is_file(), scope["probe"]
        rows.append(dict(scope, historical_label="LEGAL", strategy=design["strategy"],
                         clean_receipt=receipt["formal_clean_locator"], native_test_scope=design["native_test_scope"],
                         formal_closed_loop_classification="NOT_REESTABLISHED_BY_THIS_SCOPE_AUDIT"))
    counts = dict(sorted(Counter(r["execution_scope"] for r in rows).items()))
    assert counts == {"DOWNSTREAM_EXECUTED": 8, "PARTIAL_DOWNSTREAM": 4, "TARGET_ONLY": 17, "UNCONFIRMED": 2}, counts
    native = Counter(r["native_test_scope"] for r in rows)
    assert native == {"CONSUMER": 12, "CARRIER_ONLY": 13, "ALTERNATE_PATH": 5, "NONE": 1}
    payload = {
        "status": "PASS",
        "scope": "31 historical LEGAL comparison records; not 31 validated closed-loop conforming paths",
        "audit_source": "data/current/consumer-execution-audit.csv",
        "study_evidence": {"records_with_clean_receipts": 31, "execution_scope": counts,
                           "matched_restored_failure_comparisons": 0, "real_mapper_interventions": 0,
                           "ordinary_success_controls": "case-level; not path-exhaustive"},
        "native_test_scope": {"registered_or_nearby_consumer": native["CONSUMER"],
                              "target_or_carrier_only": native["CARRIER_ONLY"],
                              "alternate_path": native["ALTERNATE_PATH"], "none": native["NONE"]},
        "interpretation": "Execution scope and outcome labels are distinct. Twelve records execute downstream code in at least part of the registered chain; four omit another registered component. P5-01 executes a framework loop but its scripted model does not branch on error status. Seventeen stop at target-level observations. Two remain unconfirmed. These counts do not establish a new closed-loop conforming denominator. Design categories are source/probe-based mapper descriptions.",
        "paths": rows,
    }
    base = ROOT / "artifact/protocol/CONFORMING-EVIDENCE-COVERAGE"
    base.with_suffix(".json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = ["# Historical comparison-record execution scope", "", payload["interpretation"], "",
             "This supersedes the former unsupported 31/31 consumer-execution summary. Original labels and receipts remain unchanged. PASS validates coverage bookkeeping, not the semantic audit itself.", "",
             "| Scope | Records |", "|---|---:|"]
    lines += [f"| {key} | {value} |" for key, value in counts.items()]
    lines += ["", "Per-path probe, receipt, limitation and historical label: `CONFORMING-EVIDENCE-COVERAGE.json`. Audit and amendment: `../saner2027/EXECUTION-SCOPE-AMENDMENT.md`. Native test scope (12/13/5/1) is a separate first-party test inventory, not the study's consumer coverage."]
    base.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(payload["study_evidence"], indent=2))


if __name__ == "__main__":
    main()
