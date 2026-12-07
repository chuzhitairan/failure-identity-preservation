"""Run one pinned upstream test file in a fresh process per variant."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout, redirect_stderr
import inspect
import io
import json
import os
from pathlib import Path
import sys
import types

from run_study import MAF, ADAPTER, edits, git, sha


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--pytest-tools", type=Path, required=True)
    p.add_argument("--variant", choices=("original", "candidate"), required=True)
    args = p.parse_args()
    out = args.results.resolve()
    report_path = out / ("pytest-" + args.variant + ".json")
    if report_path.exists():
        raise SystemExit("Refusing to replace native test receipt")
    repo = args.repo.resolve()
    sys.path[:0] = [str(args.pytest_tools.resolve())] + [str(repo / "python/packages" / name)
                    for name in ("core", "ag-ui", "bedrock")]
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    import pytest
    from agent_framework_ag_ui import _message_adapters as original
    raw = git(repo, "show", f"{MAF}:{ADAPTER}")
    source = raw.decode().replace("\r\n", "\n")
    if Path(inspect.getfile(original)).read_text(encoding="utf-8") != source:
        raise RuntimeError("Native mapper not pinned")
    if args.variant == "candidate":
        code = edits(source, True, True)
        mod = types.ModuleType(original.__name__)
        mod.__package__ = original.__package__
        mod.__file__ = str(out / "candidate_message_adapters.py")
        exec(compile(code, mod.__file__, "exec"), mod.__dict__)
        sys.modules[original.__name__] = mod
        sys.modules[original.__package__]._message_adapters = mod
    else:
        code = source

    test_dir = out / "pinned-native-tests"
    test_dir.mkdir(exist_ok=True)
    inputs = []
    # Preserve fixtures/config as well as tests; no source or assertion edits.
    for name, relative in (
        ("test_message_adapters.py", "python/packages/ag-ui/tests/ag_ui/test_message_adapters.py"),
        ("conftest.py", "python/packages/ag-ui/tests/ag_ui/conftest.py"),
        ("pyproject.toml", "python/packages/ag-ui/pyproject.toml"),
    ):
        content = git(repo, "show", f"{MAF}:{relative}")
        target = test_dir / name
        if target.exists() and target.read_bytes() != content:
            raise RuntimeError("Previously saved native input differs")
        target.write_bytes(content)
        inputs.append({"path": relative, "sha256": sha(content)})

    events = []

    class Collector:
        def pytest_runtest_logreport(self, report):
            events.append({"nodeid": report.nodeid, "phase": report.when,
                           "outcome": report.outcome, "longrepr": str(report.longrepr) if report.failed else None})

    output = io.StringIO()
    with redirect_stdout(output), redirect_stderr(output):
        exit_code = pytest.main([str(test_dir / "test_message_adapters.py"), "-q",
                                "-c", str(test_dir / "pyproject.toml"), "--rootdir", str(test_dir),
                                "--confcutdir", str(test_dir), "-p", "no:cacheprovider",
                                "-p", "pytest_asyncio.plugin",
                                "--basetemp", str(out / ("pytest-tmp-" + args.variant))], plugins=[Collector()])
    calls = [event for event in events if event["phase"] == "call"]
    receipt = {"variant": args.variant, "maf_revision": MAF, "pytest_version": pytest.__version__,
               "mapper_sha256": sha(code.encode()), "runner_sha256": sha(Path(__file__).read_bytes()),
               "inputs": inputs, "exit_code": int(exit_code),
               "counts": {key: sum(row["outcome"] == key for row in calls) for key in ("passed", "failed", "skipped")},
               "events": events, "stdout": output.getvalue(),
               "scope": "Pinned message-adapter test file and its conftest; not full project CI"}
    report_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"variant": args.variant, "exit_code": int(exit_code), "counts": receipt["counts"]}))
    if exit_code:
        print(output.getvalue()[-6000:])
    raise SystemExit(int(exit_code))


if __name__ == "__main__":
    main()
