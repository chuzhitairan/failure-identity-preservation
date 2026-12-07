"""Run finite, offline follow-up tests in a disposable pinned Go checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("phase", choices=["native", "target"])
parser.add_argument("--checkout", type=Path, required=True)
parser.add_argument("--go", type=Path, required=True)
args = parser.parse_args()
checkout, go = args.checkout.resolve(), args.go.resolve()
out = ROOT / "artifact/focused-followup/raw"
out.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local", GOTELEMETRY="off",
           GOCACHE=str(ROOT / "tmp/go-build-cache"), EXPECT_PATCHED="1",
           FAILURE_MATRIX_JSON=str(ROOT / "artifact/systematic-validation/generated/matrix.json"))
revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
assert revision == "86079f91803314c1f3a6bbc249b6f3ed0c933854"
tracked_diff = subprocess.check_output(["git", "diff", "--name-only"], cwd=checkout, text=True).splitlines()
assert tracked_diff == ([] if args.phase == "native" else ["agent/harness/toolautocall/autocall.go"]), tracked_diff
commands = ([("native-go-control", ["test", "./agent/harness/toolautocall", "-run", "^TestFocusedNativeControl$", "-count=1", "-v"])]
            if args.phase == "native" else [
                ("go-target-matrix", ["test", "./agent/harness/toolautocall", "-run", "^TestSystematicFailureSequences$", "-count=1", "-v"]),
                ("go-target-controls", ["test", "./tool/mcptool", "./agent/harness/toolautocall", "-run", "TestCallPreservesMCPErrorResult|TestTargetProjection|TestFocusedNativeControl", "-count=1", "-v"]),
                ("go-target-packages", ["test", "./tool/mcptool", "./agent/harness/toolautocall", "-count=1"]),
            ])
results = []
for label, command in commands:
    result = subprocess.run([str(go), *command], cwd=checkout, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    path = out / f"{label}.log"
    path.write_text(result.stdout, encoding="utf-8")
    results.append({"label": label, "command": ["go", *command], "exit_code": result.returncode,
                    "log": path.relative_to(ROOT).as_posix(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    print(label, result.returncode, result.stdout[-1500:], flush=True)
    if result.returncode:
        break
metadata = {"phase": args.phase, "revision": revision,
            "toolchain": subprocess.check_output([str(go), "version"], env=env, text=True).strip(),
            "tracked_changed_files": tracked_diff, "commands": results,
            "matrix_sha256": hashlib.sha256((ROOT / "artifact/systematic-validation/generated/matrix.json").read_bytes()).hexdigest(),
            "wrapper_sha256": hashlib.sha256((checkout / "tool/mcptool/mcp.go").read_bytes()).hexdigest(),
            "target_constructor_sha256": hashlib.sha256((checkout / "agent/harness/toolautocall/autocall.go").read_bytes()).hexdigest()}
(out / f"go-{args.phase}-run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
if len(results) != len(commands) or any(r["exit_code"] for r in results):
    raise SystemExit(1)
