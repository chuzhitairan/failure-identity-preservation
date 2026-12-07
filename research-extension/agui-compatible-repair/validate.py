"""Recompute bounded follow-up claims from saved observations, not new execution."""
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def check_native(native, schema, original_tests, candidate_tests):
    rows = native["cells"]
    assert len(rows) == 8 and len({r["id"] for r in rows}) == 8
    assert {(r["source_exception"], r["source_result"]) for r in rows} == {
        (e, t) for e in (None, "", "permission denied", "权限不足") for t in ("", "error failed permission denied")}
    for row in rows:
        assert set(row["observations"]) == {"original", "outbound", "inbound", "candidate", "historical"}
        error, text = row["source_exception"], row["source_result"]
        for condition, observation in row["observations"].items():
            assert observation["input_unchanged"] is True
            assert len(observation["wire"]) == len(observation["states"]) == 1
            wire, state = observation["wire"][0], observation["states"][0]
            assert wire["content"] == state["result"] == text
            assert wire["toolCallId"] == state["call_id"] == state["bedrock"]["toolResult"]["toolUseId"] == "call-1"
            has_wire_error = condition == "historical" or (condition in {"outbound", "candidate"} and error is not None)
            assert ("error" in wire) == has_wire_error
            if has_wire_error:
                assert wire["error"] == error
            expected_exception = error if condition in {"candidate", "historical"} else None
            assert state["exception"] == expected_exception
            assert state["bedrock"]["toolResult"]["status"] == ("error" if expected_exception else "success")
        if error is None:
            assert row["observations"]["original"] == row["observations"]["candidate"]
        assert row["candidate_preserves_exception"] is True
        assert row["candidate_bedrock_matches_error_presence"] == (error != "")
    mixed = native["mixed"]
    assert len(mixed["wire"]) == len(mixed["states"]) == 4
    assert len({w["id"] for w in mixed["wire"]}) == 4
    assert [s["exception"] for s in mixed["states"]] == ["permission denied", None, "", None]
    assert [s["call_id"] for s in mixed["states"]] == [f"call-{i}" for i in range(4)]
    assert [s["bedrock"]["toolResult"]["status"] for s in mixed["states"]] == ["error", "success", "success", "success"]
    assert len(native["passthrough"]) == 2 and all(r["unchanged"] for r in native["passthrough"])
    observations = schema["observations"]
    assert len(observations) == 46
    expected_keys = {(r["id"], condition, "m-1") for r in rows for condition in r["observations"]}
    expected_keys |= {("mixed", "candidate", w["id"]) for w in mixed["wire"]}
    expected_keys |= {("passthrough", "candidate", p["wire"]["id"]) for p in native["passthrough"]}
    assert {(r["cell"], r["condition"], r["message_id"]) for r in observations} == expected_keys
    recomputed = {}
    for r in observations:
        counts = recomputed.setdefault(r["condition"], {"valid": 0, "invalid": 0})
        counts["valid" if r["valid"] else "invalid"] += 1
        expected_valid = not (r["condition"] == "historical" and r["cell"].startswith("none-"))
        assert r["valid"] == expected_valid
        if not expected_valid:
            assert any(issue["path"] == ["error"] for issue in r["issues"])
    assert recomputed == schema["counts"]
    test_ids = []
    for receipt in (original_tests, candidate_tests):
        assert receipt["exit_code"] == 0
        calls = [e for e in receipt["events"] if e["phase"] == "call"]
        assert len(calls) == len({e["nodeid"] for e in calls}) == 128
        assert all(e["outcome"] == "passed" for e in receipt["events"])
        assert receipt["counts"] == {"passed": 128, "failed": 0, "skipped": 0}
        test_ids.append({e["nodeid"] for e in calls})
    assert test_ids[0] == test_ids[1]
    assert original_tests["inputs"] == candidate_tests["inputs"]
    return {"status": "PASS", "source_cells": 8, "schema_checks": 46,
            "historical_null_rejections": 2, "candidate_schema_checks": 14,
            "same_native_tests_per_variant": 128, "empty_error_consumer_counterexamples": 2}


def validate(root=ROOT):
    out = root / "results/run-2"
    native, schema, original, candidate = [json.loads((out / f).read_text(encoding="utf-8")) for f in
        ("native.json", "schema.json", "pytest-original.json", "pytest-candidate.json")]
    assert schema["input_sha256"] == sha((out / "native.json").read_bytes())
    assert native["tool_sha256"] == sha((root / "run_study.py").read_bytes())
    assert native["plan_sha256"] == sha((root / "PLAN.md").read_bytes())
    assert original["runner_sha256"] == candidate["runner_sha256"] == sha((root / "run_native_tests.py").read_bytes())
    assert original["mapper_sha256"] == sha((out / "pinned/_message_adapters.py").read_text(encoding="utf-8").encode())
    assert candidate["mapper_sha256"] == sha((out / "candidate_message_adapters.py").read_text(encoding="utf-8").encode())
    for record in schema["sources"]:
        assert record["pinned_sha256"] == sha((out / "pinned" / record["file"]).read_bytes())
    for record in original["inputs"]:
        assert record["sha256"] == sha((out / "pinned-native-tests" / Path(record["path"]).name).read_bytes())
    return check_native(native, schema, original, candidate)


if __name__ == "__main__":
    print(json.dumps(validate()))
