"""Recompute the finite follow-up receipt from raw observations, not PASS labels."""
import hashlib
import json
from pathlib import Path
import re

from validate_systematic_failure_matrix import parse_go_log

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "artifact/focused-followup"


def require(value, message):
    if not value:
        raise AssertionError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_native(log):
    pattern = (r"FOCUSED_CONTROL failed=(true|false) limit=([01]) stopped=(true|false) "
               r"continued=(true|false) target_error=(\S+)")
    rows = re.findall(pattern, log)
    require(len(rows) == 4 and len({r[:2] for r in rows}) == 4, "native control roster")
    require(re.search(r"^PASS\s*$", log, re.M), "native completion")
    for failed, limit, stopped, continued, target in rows:
        stop = failed == "true" and limit == "0"
        require((stopped == "true") == stop and (continued == "true") != stop, "native policy")
        require(target == ("not_observed_before_stop" if stop else failed), "native target")


def check_pydantic(result):
    rows = result["rows"]
    require([r["condition"] for r in rows] == ["failed", "success", "status_erased"], "FC1 roster")
    require(result["versions"]["pydantic-ai"] == "2.40.0", "FC1 version")
    require(result["model_or_provider_requests"] == 0, "FC1 scope")
    for row, expected, outcome, direct in zip(rows, [True, False, False], ["failed", "success", "success"], [True, True, False]):
        block = row["request_block"]
        require(block["is_error"] is expected, "FC1 consumer")
        require(block["tool_use_id"] == "call-1" and block["content"] == [{"text": "permission denied", "type": "text"}], "FC1 held observations")
        require(row["consumer_input_outcome"] == outcome and row["actual_mapper_output_used"] is direct, "FC1 connection")
    require(rows[0]["loaded_outcome"] == rows[2]["loaded_outcome"] == "failed", "FC1 failure source")
    require(rows[1]["source_error"] is None and rows[1]["loaded_outcome"] == "success", "FC1 success source")


def validate():
    matrix_path = ROOT / "artifact/systematic-validation/generated/matrix.json"
    matrix = read(matrix_path)["maf_go"]
    rows = parse_go_log(BASE / "raw/go-target-matrix.log", True, matrix)
    original = parse_go_log(ROOT / "artifact/systematic-validation/raw/maf-go-baseline.log", False, matrix)
    wrapper = parse_go_log(ROOT / "artifact/systematic-validation/raw/maf-go-intervened.log", True, matrix)
    require(rows == wrapper, "target and wrapper observations differ")
    target = read(BASE / "raw/go-target-run.json")
    native = read(BASE / "raw/go-native-run.json")
    require(target["revision"] == native["revision"] == "86079f91803314c1f3a6bbc249b6f3ed0c933854", "revision")
    require(target["tracked_changed_files"] == ["agent/harness/toolautocall/autocall.go"] and native["tracked_changed_files"] == [], "edit scope")
    require(target["wrapper_sha256"] == native["wrapper_sha256"], "wrapper changed")
    for meta, count in [(target, 3), (native, 1)]:
        require(len(meta["commands"]) == count and meta["matrix_sha256"] == sha(matrix_path), "commands/matrix")
        for command in meta["commands"]:
            path = ROOT / command["log"]
            require(command["exit_code"] == 0 and command["sha256"] == sha(path), "command/hash")
            require(not re.search(r"^(FAIL|--- FAIL:)", path.read_text(encoding="utf-8"), re.M), "native test failure")
    check_native((BASE / "raw/native-go-control.log").read_text(encoding="utf-8"))
    check_native((BASE / "raw/go-target-controls.log").read_text(encoding="utf-8"))
    check_pydantic(read(BASE / "raw/pydantic-connected.json"))
    changes = {str(limit): sum(row["threshold"] == limit and row["final"] != original[key]["final"] for key, row in rows.items()) for limit in [0, 1, 3]}
    require(changes == {"0": 26, "1": 12, "3": 1}, "decision counts")
    return {"status": "PASS", "go_target_cells": len(rows), "same_as_wrapper": 90,
            "decision_changes_by_limit": changes, "wrapper_unchanged": True,
            "FC1_connected_conditions": 3, "FC2_original_conditions": 4,
            "FC2_target_regression_conditions": 4, "native_packages_passed": 2,
            "scope": "Two known preservation scopes; no upgrade of all 31 historical records; no discovery or annotation accuracy evaluation",
            "raw_sha256": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted((BASE / "raw").iterdir()) if p.is_file()}}


if __name__ == "__main__":
    result = validate()
    (BASE / "RESULTS.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
