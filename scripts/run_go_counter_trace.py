#!/usr/bin/env python3
"""Run native MAF Go consecutive-error counter traces across all 90 sequence-limit cells.

Executes three isolated disposable checkouts at pinned revision
86079f91803314c1f3a6bbc249b6f3ed0c933854:
  1. original: unmodified mapper + read-only counter trace hook
  2. wrapper_edit: wrapper error intervention + read-only counter trace hook
  3. target_edit: target-construction projection + read-only counter trace hook
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

EXPECTED_REVISION = "86079f91803314c1f3a6bbc249b6f3ed0c933854"
ROOT = Path(__file__).resolve().parents[1]
TRACE_DIR = ROOT / "artifact" / "go-counter-trace"
RAW_DIR = TRACE_DIR / "raw"
MATRIX_JSON = ROOT / "artifact" / "systematic-validation" / "generated" / "matrix.json"
TRACE_PATCH = TRACE_DIR / "autocall-counter-trace.patch"
TRACE_TEST = TRACE_DIR / "counter_trace_test.go"
WRAPPER_PATCH = ROOT / "artifact" / "repairs" / "maf-go-mcp-inband-error.patch"
TARGET_PATCH = ROOT / "artifact" / "repairs" / "maf-go-target-construction-projection.patch"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def prepare_checkout(source_repo: Path, dest: Path) -> None:
    res = run_cmd(["git", "clone", "--no-hardlinks", str(source_repo), str(dest)], cwd=dest.parent)
    if res.returncode != 0:
        raise RuntimeError(f"git clone failed:\n{res.stdout}")
    res = run_cmd(["git", "checkout", "--force", EXPECTED_REVISION], cwd=dest)
    if res.returncode != 0:
        raise RuntimeError(f"git checkout failed:\n{res.stdout}")
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=dest, text=True).strip()
    if rev != EXPECTED_REVISION:
        raise RuntimeError(f"Unexpected revision: {rev}")


def apply_patch(checkout: Path, patch_path: Path) -> None:
    res = run_cmd(["git", "apply", "--ignore-whitespace", str(patch_path)], cwd=checkout)
    if res.returncode != 0:
        raise RuntimeError(f"git apply {patch_path.name} failed:\n{res.stdout}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-repo", type=Path, required=True, help="Local pinned agent-framework-go repository")
    parser.add_argument("--go", type=Path, required=True, help="Path to go executable")
    parser.add_argument("--go-cache", type=Path, default=None, help="Optional GOCACHE path")
    parser.add_argument(
        "--go-mod-cache",
        type=Path,
        default=None,
        help="Optional GOMODCACHE path (must already contain modules downloaded via `go mod download` in the pinned checkout; defaults to inheriting GOMODCACHE)",
    )
    args = parser.parse_args()

    source_repo = args.source_repo.resolve()
    go_exe = args.go.resolve()
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    base_env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOTELEMETRY="off",
        FAILURE_MATRIX_JSON=str(MATRIX_JSON),
    )
    if args.go_cache:
        args.go_cache.mkdir(parents=True, exist_ok=True)
        base_env["GOCACHE"] = str(args.go_cache.resolve())
    if args.go_mod_cache:
        base_env["GOMODCACHE"] = str(args.go_mod_cache.resolve())

    toolchain = subprocess.check_output([str(go_exe), "version"], env=base_env, text=True).strip()

    variants = [
        ("original", None, True),
        ("wrapper_edit", WRAPPER_PATCH, False),
        ("target_edit", TARGET_PATCH, True),
    ]

    variant_metadata: dict[str, dict] = {}
    with tempfile.TemporaryDirectory(prefix="maf-go-counter-trace-") as tmp:
        tmp_path = Path(tmp)
        for variant, intervention_patch, run_native_suites in variants:
            checkout = tmp_path / variant
            prepare_checkout(source_repo, checkout)
            if intervention_patch is not None:
                apply_patch(checkout, intervention_patch)
            apply_patch(checkout, TRACE_PATCH)
            shutil.copy2(TRACE_TEST, checkout / "agent" / "harness" / "toolautocall" / "counter_trace_test.go")

            out_json = RAW_DIR / f"{variant}-traces.json"
            out_log = RAW_DIR / f"{variant}-traces.log"
            env = dict(base_env, TRACE_VARIANT=variant, COUNTER_TRACE_OUT=str(out_json))
            cmd = [str(go_exe), "test", "./agent/harness/toolautocall", "-run", "^TestNativeConsecutiveErrorCounterTraces$", "-count=1", "-v"]
            res = run_cmd(cmd, cwd=checkout, env=env)
            out_log.write_text(res.stdout, encoding="utf-8")
            if res.returncode != 0:
                raise RuntimeError(f"Trace run failed for {variant}:\n{res.stdout[-2000:]}")

            pkg_log_rel = None
            pkg_passed = None
            if run_native_suites:
                pkg_cmd = [str(go_exe), "test", "./tool/mcptool", "./agent/harness/toolautocall", "-skip", "^TestNativeConsecutiveErrorCounterTraces$", "-count=1"]
                pkg_res = run_cmd(pkg_cmd, cwd=checkout, env=env)
                pkg_log = RAW_DIR / f"{variant}-native-packages.log"
                pkg_log.write_text(pkg_res.stdout, encoding="utf-8")
                if pkg_res.returncode != 0:
                    raise RuntimeError(f"Native packages failed for {variant}:\n{pkg_res.stdout[-2000:]}")
                pkg_log_rel = pkg_log.relative_to(ROOT).as_posix()
                pkg_passed = True

            tracked_diff = subprocess.check_output(["git", "diff", "--name-only"], cwd=checkout, text=True).splitlines()
            variant_metadata[variant] = {
                "tracked_changed_files": tracked_diff,
                "traces_json": out_json.relative_to(ROOT).as_posix(),
                "traces_json_sha256": sha256(out_json),
                "traces_log": out_log.relative_to(ROOT).as_posix(),
                "traces_log_sha256": sha256(out_log),
                "native_packages_log": pkg_log_rel,
                "native_packages_passed": pkg_passed,
            }
            print(f"[OK] {variant}: traced 90 cells -> {out_json.name}")

    # Load and summarize representative + aggregate verification results
    loaded = {
        v: json.loads((RAW_DIR / f"{v}-traces.json").read_text(encoding="utf-8"))
        for v, _, _ in variants
    }
    by_key = {
        v: {(c["sequence"], c["threshold"]): c for c in loaded[v]["cells"]}
        for v, _, _ in variants
    }

    representative_specs = [
        ("F", 1),
        ("F-S-F", 1),
        ("F-F-F", 3),
        ("F-F-S-F", 3),
        ("F-S-F-F", 3),
        ("F-S-F-F", 1),
    ]
    representatives = []
    for seq_dash, limit in representative_specs:
        seq = seq_dash.replace("-", "")
        orig = by_key["original"][(seq, limit)]
        wrap = by_key["wrapper_edit"][(seq, limit)]
        targ = by_key["target_edit"][(seq, limit)]
        representatives.append({
            "sequence": seq_dash,
            "limit": limit,
            "original": {
                "decision": "continue" if orig["final_reached"] else f"stop@{orig['observed_stop']}",
                "counters": orig["counter_sequence"],
                "final_counter": orig["final_err_count"],
                "stop_paths": [s["stop_path"] for s in orig["steps"]],
            },
            "wrapper_edit": {
                "decision": "continue" if wrap["final_reached"] else f"stop@{wrap['observed_stop']}",
                "counters": wrap["counter_sequence"],
                "final_counter": wrap["final_err_count"],
                "stop_paths": [s["stop_path"] for s in wrap["steps"]],
            },
            "target_edit": {
                "decision": "continue" if targ["final_reached"] else f"stop@{targ['observed_stop']}",
                "counters": targ["counter_sequence"],
                "final_counter": targ["final_err_count"],
                "stop_paths": [s["stop_path"] for s in targ["steps"]],
            },
        })

    # Compute exact aggregate counts on the 39 identical-decision failure-containing cells
    same_decision_fail_cells = 0
    same_decision_divergent_final_counter = 0
    same_decision_divergent_any_step = 0
    for key, orig in by_key["original"].items():
        seq, limit = key
        if "F" not in seq:
            continue
        wrap = by_key["wrapper_edit"][key]
        targ = by_key["target_edit"][key]
        if orig["final_reached"] and wrap["final_reached"] and targ["final_reached"]:
            same_decision_fail_cells += 1
            if wrap["counter_sequence"] != orig["counter_sequence"] and targ["counter_sequence"] == wrap["counter_sequence"]:
                same_decision_divergent_any_step += 1
            if wrap["final_err_count"] != orig["final_err_count"] and targ["final_err_count"] == wrap["final_err_count"]:
                same_decision_divergent_final_counter += 1

    summary = {
        "status": "PASS",
        "revision": EXPECTED_REVISION,
        "toolchain": toolchain,
        "cells_per_variant": 90,
        "total_traced_executions": 270,
        "matrix_sha256": sha256(MATRIX_JSON),
        "trace_patch_sha256": sha256(TRACE_PATCH),
        "same_decision_failure_cells": same_decision_fail_cells,
        "same_decision_divergent_any_step": same_decision_divergent_any_step,
        "same_decision_divergent_final_counter": same_decision_divergent_final_counter,
        "representatives": representatives,
        "variants": variant_metadata,
    }
    results_path = TRACE_DIR / "RESULTS.json"
    results_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
