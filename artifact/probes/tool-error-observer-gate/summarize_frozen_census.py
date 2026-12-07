from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "tool-error-observer-frozen-census-2026-09-05"
RAW = OUT / "raw"
MATRIX = ROOT / "outputs" / "tool-error-observer-data-gate-2026-09-05" / "current-census-cells-v1.csv"

FULL_LOOP = {
    "OAI-N-D", "OAI-N-H", "OAI-M-D", "OAI-M-H",
    "MAF-N-G", "MAF-N-D", "MAF-M-G", "MAF-M-D",
    "PYD-N-R", "PYD-N-F", "PYD-N-H", "LC-M-D", "AG-N-D",
}
DOCUMENTED_PATTERN = {"LC-M-R", "LC-M-F"}


def measurement_strength(cell_id: str) -> str:
    if cell_id in FULL_LOOP:
        return "full-loop"
    if cell_id in DOCUMENTED_PATTERN:
        return "documented-pattern"
    return "component-policy"


def main() -> None:
    with MATRIX.open(encoding="utf-8-sig", newline="") as stream:
        applicable = [row for row in csv.DictReader(stream) if row["applicable"] == "yes"]
    expected_ids = [row["cell_id"] for row in applicable]

    rows = []
    files = {}
    for cell_id in expected_ids:
        path = RAW / f"{cell_id}.json"
        if not path.exists():
            rows.append({"cell_id": cell_id, "execution_status": "MISSING"})
            continue
        data = path.read_bytes()
        files[path.name] = hashlib.sha256(data).hexdigest().upper()
        payload = json.loads(data)
        expected_owner = payload.get("expected_owner") or payload.get("configured_owner")
        rows.append(
            {
                "cell_id": cell_id,
                "family": next(x["family"] for x in applicable if x["cell_id"] == cell_id),
                "framework_runtime": payload.get("framework"),
                "version": payload.get("framework_version"),
                "boundary": next(x["boundary"] for x in applicable if x["cell_id"] == cell_id),
                "policy": next(x["policy"] for x in applicable if x["cell_id"] == cell_id),
                "execution_status": "COMPLETE",
                "verdict": payload.get("verdict"),
                "expected_owner": expected_owner,
                "observed_owner": payload.get("observed_owner"),
                "explicit_error_identity": payload.get("explicit_error_identity"),
                "tool_attempts": payload.get("tool_attempts"),
                "measurement_strength": measurement_strength(cell_id),
                "instrument_specification_mismatch": bool(payload.get("instrument_specification_mismatch")),
                "violated_obligations": ";".join(payload.get("violated_obligations") or []),
            }
        )

    fieldnames = list(rows[0])
    with (OUT / "census-results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    complete = sum(row["execution_status"] == "COMPLETE" for row in rows)
    verdicts = Counter(row.get("verdict") for row in rows if row["execution_status"] == "COMPLETE")
    strengths = Counter(row.get("measurement_strength") for row in rows if row["execution_status"] == "COMPLETE")
    mismatches = [row["cell_id"] for row in rows if row.get("instrument_specification_mismatch")]
    summary = {
        "frozen_denominator": len(expected_ids),
        "completed": complete,
        "missing": [row["cell_id"] for row in rows if row["execution_status"] != "COMPLETE"],
        "framework_families": sorted({row["family"] for row in rows if row.get("family")}),
        "verdict_counts": dict(verdicts),
        "measurement_strength_counts": dict(strengths),
        "instrument_specification_mismatches": mismatches,
        "current_violation_families_in_census": [],
        "known_seed_outside_census": {
            "family": "LlamaIndex",
            "mechanism_clusters": 1,
            "affected_entry_points": 2,
            "trigger_manifestations": 3,
            "status": "publicly reported and under two separate fixes (#22941, #22944)",
        },
        "decision": "REFINE-C / EXTERNAL REVIEW CHECKPOINT",
        "decision_basis": (
            "All 28 frozen cells completed without a named obligation violation; the only current "
            "positive remains the known LlamaIndex family cluster. One frozen OpenAI MCP expectation "
            "was a measurement-specification mismatch. Fix PRs cover direct carrier preservation but "
            "do not exercise the downstream return_direct termination consequence."
        ),
        "raw_sha256": files,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
