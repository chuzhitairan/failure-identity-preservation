"""Recompute saved-output validations in a disposable copy, without native runs.

Requires Python 3.12 and jsonschema. The archive and its manifest remain intact.
This checks recorded observations; it does not independently reproduce them.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    if not (ROOT / "SANER2027-MANIFEST.sha256").is_file():
        raise RuntimeError("Run this auditor from an extracted anonymous archive")
    jobs = [
        ("validate_systematic_failure_matrix.py", "artifact/systematic-validation/RESULTS.json"),
        ("validate_reuse_extension.py", "artifact/reuse-validation/RESULTS.json"),
        ("validate_failure_status_protocol.py", "artifact/protocol/VALIDATION-RECEIPT.json"),
    ]
    with tempfile.TemporaryDirectory(prefix="saner-evidence-audit-") as folder:
        scratch = Path(folder)
        for name in ("artifact", "data", "protocol", "scripts"):
            shutil.copytree(ROOT / name, scratch / name,
                            ignore=shutil.ignore_patterns("__pycache__"))
        matrix = "artifact/systematic-validation/generated/matrix.json"
        def run(script: str) -> None:
            result = subprocess.run([sys.executable, str(scratch / "scripts" / script)],
                                    capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(f"{script} failed:\n{result.stdout}\n{result.stderr}")
        run("generate_systematic_failure_matrix.py")
        if json.loads((scratch / matrix).read_text()) != json.loads((ROOT / matrix).read_text()):
            raise RuntimeError("Generated bounded matrix differs from packaged declarations")
        for script, receipt in jobs:
            run(script)
            original = json.loads((ROOT / receipt).read_text(encoding="utf-8-sig"))
            recomputed = json.loads((scratch / receipt).read_text(encoding="utf-8-sig"))
            if original != recomputed:
                keys = sorted(k for k in original.keys() | recomputed.keys()
                              if original.get(k) != recomputed.get(k))
                raise RuntimeError(f"Recomputed receipt differs: {receipt}: {keys}")
            print(f"MATCH: {receipt}")
    print("PASS: bounded matrix and three validation receipts recomputed from saved outputs; no native or external API execution.")


if __name__ == "__main__":
    main()
