#!/usr/bin/env python3
"""Validate the frozen three-project reuse extension and emit its receipt.

Boundary disposition and relation-test outcome are deliberately separate.  The
shared schema and original six-case validator are hash-locked; this driver only
normalizes native probe outputs and applies the already-frozen relations.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "artifact" / "reuse-validation"
RAW = BASE / "raw"
DECISION_SCHEMA = ROOT / "protocol" / "failure-status-boundary-decision-v2.schema.json"
DECISIONS_V2 = BASE / "decisions-v2.jsonl"
EXPECTED_HASHES = {
    "protocol/failure-status-preservation-test-case.schema.json": "B84DDE533FA619305021A689CB75C0314EA2D89840632C16959C560CBDF50820",
    "scripts/validate_failure_status_protocol.py": "A6739CAB90229B33B6B98C1F585E89C820F2113D56035A9D83058C48CE370AAB",
    "data/protocol/cases.jsonl": "FDCD336DF4532975F5FC3DE39361DA82AE7721555520385B588BFCC5F63627A4",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rows_by_condition(payload: dict) -> dict[str, dict]:
    return {row["condition"]: row for row in payload["rows"]}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def nonblank_lines(path: Path) -> int:
    return sum(bool(line.strip()) for line in path.read_text(encoding="utf-8").splitlines())


def main() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        actual = sha256(ROOT / relative)
        require(actual == expected, f"frozen shared artifact changed: {relative}: {actual}")

    schema = read_json(ROOT / "protocol" / "failure-status-preservation-test-case.schema.json")
    declarations = [
        json.loads(line)
        for line in (BASE / "cases.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    require([row["case_id"] for row in declarations] == ["R1", "R2", "R3"], "reuse declaration roster drift")
    validator = Draft202012Validator(schema)
    for declaration in declarations:
        errors = sorted(validator.iter_errors(declaration), key=lambda error: list(error.path))
        require(not errors, f"schema error in {declaration['case_id']}: {errors[0].message if errors else ''}")

    decision_schema = read_json(DECISION_SCHEMA)
    decision_validator = Draft202012Validator(decision_schema)
    decisions = [json.loads(line) for line in DECISIONS_V2.read_text(encoding="utf-8").splitlines() if line.strip()]
    require([row["case_id"] for row in decisions] == ["R1", "R2", "R3-D", "R3-R", "R3-H"],
            "clarified decision roster drift")
    for decision in decisions:
        errors = sorted(decision_validator.iter_errors(decision), key=lambda error: list(error.path))
        require(not errors, f"decision-v2 schema error in {decision['case_id']}: {errors[0].message if errors else ''}")

    sk = read_json(RAW / "semantic-kernel.json")
    agno = read_json(RAW / "agno.json")
    current = read_json(RAW / "mastra-1.17.3.json")
    historical = read_json(RAW / "mastra-1.12.0.json")
    historical_intervened = read_json(RAW / "mastra-1.12.0-intervened.json")
    skr, ar, cr, hr, hir = map(rows_by_condition, (sk, agno, current, historical, historical_intervened))

    require(sk["disposition"] == "INELIGIBLE", "Semantic Kernel disposition drift")
    require(all(not row["target_has_failure_channel"] for row in sk["rows"]), "Semantic Kernel unexpectedly exposes a target failure channel")
    require(skr["observed_failure"]["diagnostic_text_preserved"], "Semantic Kernel diagnostic drift")

    require(agno["disposition"] == "LEGAL_TRANSFER", "Agno disposition drift")
    require(ar["observed_failure"]["source_is_error"] is True, "Agno source flag drift")
    require(not ar["observed_failure"]["target_has_failure_channel"], "Agno target ownership drift")
    require("permission denied" in ar["observed_failure"]["target_content"], "Agno diagnostic drift")
    require("Error from MCP tool" in ar["empty_failure"]["target_content"], "Agno empty-failure transfer drift")
    require("error budget healthy" in ar["ordinary_success"]["target_content"], "Agno success control drift")

    require(current["package_version"] == "1.17.3", "Mastra current package drift")
    require(historical["package_version"] == "1.12.0", "Mastra historical package drift")
    require(current["disposition"] == "LEGAL_PRESERVATION", "Mastra current disposition drift")
    require(historical["disposition"] == "HISTORICAL_STATUS_LOSS", "Mastra historical disposition drift")
    require(cr["observed_failure"]["consumer_class"] == "REJECTED", "Mastra current failure no longer rejects")
    require(cr["empty_failure"]["consumer_class"] == "REJECTED", "Mastra current empty failure no longer rejects")
    require(cr["ordinary_success"]["consumer_class"] == "RESOLVED", "Mastra current success no longer resolves")
    require(cr["explicit_transfer"]["consumer_class"] == "RESOLVED" and cr["explicit_transfer"]["returned_is_error"] is True,
            "Mastra explicit transfer drift")
    require(hr["observed_failure"]["consumer_class"] == hr["ordinary_success"]["consumer_class"] == "RESOLVED",
            "Mastra historical status-loss relation drift")
    require(hr["observed_failure"]["returned_is_error"] is True, "Mastra historical source envelope drift")
    require(hir["observed_failure"]["consumer_class"] == "REJECTED",
            "Mastra historical intervention does not restore failure")
    require(hir["empty_failure"]["consumer_class"] == "REJECTED",
            "Mastra historical empty-failure intervention drift")
    require(hir["ordinary_success"]["consumer_class"] == "RESOLVED",
            "Mastra historical success control drift")

    outcomes = [
        {
            "case_id": "R1",
            "project": "Semantic Kernel",
            "boundary_disposition": "INELIGIBLE_STOP",
            "gate_outcome": "STOP_NO_TARGET",
            "relation_outcome": "NOT_APPLICABLE",
            "reason": "The reconstructed target list exposes no machine-readable failure carrier, so the target gate stops the chain.",
        },
        {
            "case_id": "R2",
            "project": "Agno",
            "boundary_disposition": "TRANSFER_STOP",
            "gate_outcome": "STOP_EXPLICIT_TRANSFER",
            "relation_outcome": "NOT_APPLICABLE",
            "reason": "First-party code and regression tests assign MCP execution failures to ordinary model-loop traffic.",
        },
        {
            "case_id": "R3-D",
            "project": "Mastra 1.17.3",
            "boundary_disposition": "CONFORMING",
            "gate_outcome": "ELIGIBLE",
            "relation_outcome": "FAILURE_PRESERVATION + SUCCESS_STABILITY",
            "reason": "Default mode rejects failed MCP results while false and omitted status resolve.",
        },
        {
            "case_id": "R3-R",
            "project": "Mastra 1.17.3",
            "boundary_disposition": "TRANSFER_STOP",
            "gate_outcome": "STOP_EXPLICIT_TRANSFER",
            "relation_outcome": "NOT_APPLICABLE",
            "reason": "The explicit return option retains the raw isError envelope and transfers handling to the caller.",
        },
        {
            "case_id": "R3-H",
            "project": "Mastra 1.12.0",
            "boundary_disposition": "HISTORICAL_AFFECTED",
            "gate_outcome": "ELIGIBLE",
            "relation_outcome": "FAILURE_LOSS + SUCCESS_STABILITY",
            "reason": "Failure and success both resolve; a status-only mapper intervention reverses failure and retains success.",
        },
    ]
    adapter_paths = [
        BASE / "adapters" / "python_reuse_probe.py",
        BASE / "adapters" / "mastra_reuse_probe.mjs",
    ]
    receipt = {
        "status": "PASS",
        "freeze_date": "2026-09-11",
        "projects_preselected": 3,
        "current_dispositions": {"INELIGIBLE_STOP": 1, "TRANSFER_STOP": 2, "CONFORMING": 1},
        "historical_version_contrast": {"affected": 1, "conforming": 1},
        "historical_mapper_intervention": "PASS",
        "native_condition_executions": 18,
        "external_api_calls": 0,
        "frozen_v1_schema_or_relation_changes": 0,
        "post_freeze_reporting_amendment": True,
        "post_freeze_rule_amendment": True,
        "case_specific_adapter_nonblank_lines": sum(nonblank_lines(path) for path in adapter_paths),
        "frozen_shared_hashes": EXPECTED_HASHES,
        "raw_sha256": {path.name: sha256(path) for path in sorted(RAW.glob("*.json")) if path.name != "mastra.json"},
        "package_entry_sha256": {
            "mastra-1.12.0": historical["package_entry_sha256"],
            "mastra-1.17.3": current["package_entry_sha256"],
        },
        "outcomes": outcomes,
        "interpretation": "A post-freeze rule amendment moved explicit transfer outside the conjunctive target/consumer gate. The reuse roster and native observations are unchanged; a separate row-level audit applies the amended rule to the original census. The Mastra historical public-entry contrast is causally reversed by a status-only mapper intervention.",
    }
    (BASE / "RESULTS.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
