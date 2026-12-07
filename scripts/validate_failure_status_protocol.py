#!/usr/bin/env python3
"""Validate the six-case unified failure-status evidence protocol."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "data" / "protocol" / "cases.jsonl"
SCHEMA = ROOT / "protocol" / "failure-status-preservation-test-case.schema.json"
RAW_EXTENSION = ROOT / "artifact" / "extension" / "raw"
RAW_REPAIR = ROOT / "artifact" / "runs" / "minimal-repair-validation" / "raw"
MUTATION = ROOT / "artifact" / "protocol" / "mutation" / "strands-status-projection.json"
SUITE_METRICS = ROOT / "artifact" / "protocol" / "SUITE-METRICS.json"
OUT = ROOT / "artifact" / "protocol" / "VALIDATION-RECEIPT.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def indexed(rows: list[dict], key: str = "condition") -> dict[str, dict]:
    return {row[key]: row for row in rows}


def main() -> None:
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    require(len(cases) == 6, "protocol case count drift")
    require(len({case["case_id"] for case in cases}) == len(cases), "duplicate protocol case ID")
    for case in cases:
        errors = sorted(validator.iter_errors(case), key=lambda item: list(item.absolute_path))
        require(not errors, f"schema validation failed for {case.get('case_id')}: {errors[0].message if errors else ''}")
        require((ROOT / case["evidence_locator"]).exists(), f"missing evidence: {case['case_id']}")

        conditions = case["conditions"]
        observed = conditions["observed_failure"]
        preserved = conditions["preserved_failure"]
        success = conditions["ordinary_success"]
        repaired = conditions["repaired_failure"]
        disposition = case["disposition"]
        if disposition == "STRICT_STATUS_LOSS":
            require(observed["consumer_class"] == success["consumer_class"], f"strict success match failed: {case['case_id']}")
            require(observed["consumer_class"] != preserved["consumer_class"], f"strict failure contrast failed: {case['case_id']}")
            require(repaired["applicable"], f"strict repair missing: {case['case_id']}")
            require(repaired["consumer_class"] == preserved["consumer_class"], f"strict repair relation failed: {case['case_id']}")
        elif disposition == "LEGAL_PRESERVATION":
            require(observed["consumer_class"] == preserved["consumer_class"], f"legal preservation mismatch: {case['case_id']}")
            require(observed["consumer_class"] != success["consumer_class"], f"legal success separation failed: {case['case_id']}")
            require(not repaired["applicable"], f"legal preservation should not require repair: {case['case_id']}")

    require(
        sum(case["disposition"] == "STRICT_STATUS_LOSS" for case in cases) == 5
        and sum(case["disposition"] == "LEGAL_PRESERVATION" for case in cases) == 1,
        "protocol disposition drift",
    )
    require(
        {case["evidence_tier"] for case in cases}
        == {"NORMATIVE", "FIRST_PARTY_TYPED", "IMPLEMENTATION_DERIVED"},
        "evidence-tier coverage drift",
    )
    control_names = list(schema["properties"]["extra_controls"]["required"])
    control_counts = {
        name: {
            status: sum(case["extra_controls"][name] == status for case in cases)
            for status in ("PASS", "NOT_APPLICABLE", "NOT_TESTED")
        }
        for name in control_names
    }

    # New-project legal control: status, not diagnostic wording, determines the branch.
    strands = json.loads((RAW_EXTENSION / "strands-mcp-boundary.json").read_text(encoding="utf-8"))
    s = indexed(strands["rows"])
    require(s["failed"]["target_status"] == "error", "Strands failure projection drift")
    require(s["failed-empty"]["target_status"] == "error", "Strands empty failure control drift")
    require(s["success-error-words"]["target_status"] == "success", "Strands text control drift")
    require(all(row["diagnostic_text_preserved"] for row in s.values()), "Strands diagnostic loss")

    # New-project strict case: payload and call ID survive, but the target error channel does not.
    bee_current = json.loads((RAW_EXTENSION / "beeai-mcp-baseline.json").read_text(encoding="utf-8"))
    bee_repaired = json.loads((RAW_EXTENSION / "beeai-mcp-source-patched.json").read_text(encoding="utf-8"))
    bc = indexed(bee_current["tool_calling_agent_rows"])
    br = indexed(bee_current["requirement_agent_rows"])
    bp = indexed(bee_repaired["requirement_agent_rows"])
    require(bc["observed-failure"]["source_is_error"] is True, "BeeAI source failure drift")
    require(bc["observed-failure"]["target_tool_message_output_type"] == "text", "BeeAI target drift")
    require(bc["observed-failure"]["target_tool_call_id"] == "call_mcp", "BeeAI call ID drift")
    require(bc["observed-failure"]["diagnostic_text_preserved"], "BeeAI diagnostic drift")
    require(br["observed-failure"]["step_error"] is None, "BeeAI current branch drift")
    require(br["failed-empty"]["step_error"] is None, "BeeAI empty failure current branch drift")
    require(br["success-error-words"]["step_error"] is None, "BeeAI text-only false positive")
    require(bp["observed-failure"]["step_error"] == "ToolError", "BeeAI repair drift")
    require(bp["failed-empty"]["step_error"] == "ToolError", "BeeAI empty failure repair drift")
    require(bp["success-error-words"]["step_error"] is None, "BeeAI repaired success drift")

    # Original clusters: real mapper interventions and the stateful Go policy control.
    repair_payloads = {}
    for filename in ("maf-python.json", "google-adk.json", "llamaindex.json"):
        payload = json.loads((RAW_REPAIR / filename).read_text(encoding="utf-8"))
        repair_payloads[filename] = payload
        require(payload["repair_validation"] == "PASS", f"repair validation drift: {filename}")
        require(payload["api_calls"] == 0, f"external API use: {filename}")
    maf_controls = repair_payloads["maf-python.json"]["controls"]
    require(
        set(maf_controls["call_id_preserved"].values()) == {"call-1"}
        and maf_controls["diagnostic_word_success"]["consumer_status"] == "success"
        and maf_controls["public_entry"]["released_failure_wire_error"] is None
        and maf_controls["public_entry"]["repaired_failure_wire_error"] == "permission denied"
        and maf_controls["public_entry"]["repaired_success_wire_error"] is None,
        "MAF Python identity/text/public-entry controls drift",
    )
    adk_controls = repair_payloads["google-adk.json"]["controls"]
    require(
        adk_controls["empty_failure"]["consumer_is_error"] is True
        and adk_controls["diagnostic_word_success"]["consumer_is_error"] is False
        and set(adk_controls["call_identity"].values()) == {"call-1"}
        and adk_controls["public_entry"]["released"]["forwarded_is_error"] is False
        and adk_controls["public_entry"]["repaired"]["forwarded_is_error"] is True,
        "Google ADK empty/text/identity/public-entry controls drift",
    )
    llama_controls = repair_payloads["llamaindex.json"]["controls"]
    require(
        llama_controls["empty_failure"]["is_error"] is True
        and llama_controls["empty_failure"]["direct_finalization_result"] == "AgentInput"
        and llama_controls["diagnostic_word_success"]["is_error"] is False
        and llama_controls["diagnostic_word_success"]["consumer_raised"] is None
        and "permission denied" in llama_controls["diagnostic_text_preserved"]["mcp_failure"],
        "LlamaIndex empty/text/diagnostic controls drift",
    )
    go_current = (RAW_REPAIR / "maf-go-current.log").read_text(encoding="utf-8")
    go_repaired = (RAW_REPAIR / "maf-go-patched.log").read_text(encoding="utf-8")
    require(
        "sequence=[true false true] threshold=1 tool_attempts=3 stream_error=false final_turn=true"
        in go_repaired,
        "MAF Go consecutive-error reset control drift",
    )
    require(
        "sequence=[true false true true] threshold=1 tool_attempts=4 stream_error=true final_turn=false"
        in go_repaired,
        "MAF Go post-reset stop control drift",
    )
    require("diagnostic_preserved=true patched=false" in go_current, "MAF Go baseline diagnostic drift")
    require("diagnostic_preserved=true patched=true" in go_repaired, "MAF Go repaired diagnostic drift")
    require(
        "public_entry=Agent.RunText case=empty-failure patched=false is_error=true attempts=1 stopped=false second_turn=true call_id=empty-call"
        in go_current
        and "public_entry=Agent.RunText case=empty-failure patched=true is_error=true attempts=1 stopped=true second_turn=false call_id=empty-call"
        in go_repaired
        and "public_entry=Agent.RunText case=error-words-success patched=false is_error=false attempts=1 stopped=false second_turn=true call_id=words-call"
        in go_current
        and "public_entry=Agent.RunText case=error-words-success patched=true is_error=false attempts=1 stopped=false second_turn=true call_id=words-call"
        in go_repaired,
        "MAF Go public entry/empty/text/call-ID controls drift",
    )

    mutation = json.loads(MUTATION.read_text(encoding="utf-8"))
    require(
        mutation["purpose"] == "SEEDED_REGRESSION_SENSITIVITY_ONLY"
        and mutation["mutation"]["operator"] == "DELETE_FAILURE_STATUS_PROJECTION"
        and mutation["mutation"]["replacement_count"] == 1
        and mutation["released"]["failed"]["consumer_tool_success"] is False
        and mutation["mutant"]["failed"]["consumer_tool_success"] is True
        and mutation["mutant"]["success"]["consumer_tool_success"] is True
        and mutation["shared_relation"]["mutant_failure_equals_success"] is True
        and mutation["shared_relation"]["mutant_differs_from_preserved_release"] is True
        and mutation["verdict"] == "MUTANT_DETECTED"
        and mutation["external_api_calls"] == 0,
        "Strands status-projection mutation sensitivity drift",
    )
    suite_metrics = json.loads(SUITE_METRICS.read_text(encoding="utf-8"))
    require(
        suite_metrics["status"] == "PASS"
        and suite_metrics["case_declarations"] == 6
        and suite_metrics["core_condition_executions"] == 23
        and suite_metrics["control_case_applications"]
        == {"PASS": 32, "NOT_APPLICABLE": 25, "NOT_TESTED": 3}
        and suite_metrics["case_specific_adapter_total_nonblank_loc"] == 1158
        and suite_metrics["shared_relation_validator_nonblank_loc"] >= 180,
        "generated suite metrics drift",
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "status": "PASS",
        "registered_cases": len(cases),
        "original_strict_clusters": 4,
        "independent_extension_strict_clusters": 1,
        "independent_extension_legal_controls": 1,
        "core_conditions": 4,
        "schema_validation": "PASS_DRAFT_2020_12",
        "supported_dispositions": schema["properties"]["disposition"]["enum"],
        "shared_relations_checked": ["STRICT_STATUS_LOSS", "LEGAL_PRESERVATION"],
        "executed_extra_control_families": sorted(
            name for name in control_names
            if any(case["extra_controls"][name] == "PASS" for case in cases)
        ),
        "control_coverage": control_counts,
        "external_api_calls": 0,
        "seeded_regression_sensitivity": "STRANDS_STATUS_PROJECTION_MUTANT_DETECTED",
        "core_condition_executions": suite_metrics["core_condition_executions"],
        "control_case_applications": suite_metrics["control_case_applications"],
        "inputs_sha256": {
            str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path)
            for path in (
                CASES,
                SCHEMA,
                RAW_EXTENSION / "strands-mcp-boundary.json",
                RAW_EXTENSION / "beeai-mcp-baseline.json",
                RAW_EXTENSION / "beeai-mcp-source-patched.json",
                RAW_REPAIR / "maf-python.json",
                RAW_REPAIR / "google-adk.json",
                RAW_REPAIR / "llamaindex.json",
                RAW_REPAIR / "maf-go-current.log",
                RAW_REPAIR / "maf-go-patched.log",
                MUTATION,
                SUITE_METRICS,
            )
        },
    }
    OUT.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
