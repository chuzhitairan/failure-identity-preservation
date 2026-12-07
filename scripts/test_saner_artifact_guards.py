"""Negative tests of the archived evidence checks, using disposable copies."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def manifest(root: Path) -> None:
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest().upper()}  {p.relative_to(root).as_posix()}"
             for p in sorted(root.rglob("*")) if p.is_file() and p.name != "SANER2027-MANIFEST.sha256"]
    (root / "SANER2027-MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive_root", type=Path)
    args = parser.parse_args()
    source = args.archive_root.resolve()
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        raise RuntimeError("PowerShell is required")
    tests = ("intact", "missing_receipt", "wrong_coverage_link", "changed_receipt", "stale_count", "missing_helper", "wrong_scope")
    for name in tests:
        with tempfile.TemporaryDirectory(prefix="saner-guard-") as directory:
            root = Path(directory) / "artifact-copy"
            shutil.copytree(source, root)
            coverage_path = root / "artifact/protocol/CONFORMING-EVIDENCE-COVERAGE.json"
            coverage = json.loads(coverage_path.read_text(encoding="utf-8"))
            receipt = root / coverage["paths"][0]["clean_receipt"].split("|")[0]
            if name == "missing_receipt":
                receipt.unlink()
            elif name == "wrong_coverage_link":
                coverage["paths"][0]["clean_receipt"] = coverage["paths"][1]["clean_receipt"]
                coverage_path.write_text(json.dumps(coverage), encoding="utf-8")
            elif name == "changed_receipt":
                receipt.write_bytes(receipt.read_bytes() + b"\n")
            elif name == "stale_count":
                coverage["study_evidence"]["records_with_clean_receipts"] = 30
                coverage_path.write_text(json.dumps(coverage), encoding="utf-8")
            elif name == "missing_helper":
                (root / "artifact/probes/tool-error-observer-gate/runners/langchain_runner.py").unlink()
            elif name == "wrong_scope":
                coverage["paths"][0]["execution_scope"] = "INVALID_SCOPE"
                coverage_path.write_text(json.dumps(coverage), encoding="utf-8")
            # Regenerate manifest deliberately: test semantic/reference guards,
            # not merely the trivial detection of altered packaged bytes.
            manifest(root)
            result = subprocess.run([shell, "-NoProfile", "-File", str(root / "artifact/saner2027/validate-core.ps1")],
                                    capture_output=True, text=True, encoding="utf-8", errors="replace")
            expected = {"intact": "PASS: manifest", "missing_receipt": "Missing transitive evidence",
                        "wrong_coverage_link": "Conforming receipt link differs",
                        "changed_receipt": "Registry receipt hash mismatch",
                        "stale_count": "Conforming-path evidence coverage drifted",
                        "missing_helper": "Missing transitive evidence",
                        "wrong_scope": "Execution-scope record drifted"}[name]
            output = result.stdout + result.stderr
            if (result.returncode == 0) != (name == "intact") or expected not in output:
                raise RuntimeError(f"Unexpected outcome for {name}: {output}")
            print(f"PASS: {name}: {'accepted' if name == 'intact' else 'rejected for expected reason'}")


if __name__ == "__main__":
    main()
