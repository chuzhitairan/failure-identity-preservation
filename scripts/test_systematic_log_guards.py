"""Exercise Go log guards without executing a framework or changing raw logs."""
import json
import re
import tempfile
from pathlib import Path
from validate_systematic_failure_matrix import ROOT, parse_go_log

base = ROOT / "artifact/systematic-validation"
matrix = json.loads((base / "generated/matrix.json").read_text())["maf_go"]
original = (base / "raw/maf-go-baseline.log").read_text(encoding="utf-8")
first = next(line for line in original.splitlines() if "MATRIX_RESULT" in line)
cases = {
    "intact": original,
    "wrong_sequence": re.sub(r"sequence=\S+", "sequence=INVALID", original),
    "wrong_threshold": re.sub(r"threshold=\d+", "threshold=999", original),
    "duplicate": original + "\n" + first,
    "no_completion": re.sub(r"^PASS\s*$", "", original, flags=re.MULTILINE),
}
with tempfile.TemporaryDirectory(prefix="go-log-guard-") as directory:
    for name, content in cases.items():
        path = Path(directory) / f"{name}.log"
        path.write_text(content, encoding="utf-8")
        try:
            parse_go_log(path, False, matrix)
        except RuntimeError as error:
            if name == "intact":
                raise
            print(f"PASS: {name} rejected: {error}")
        else:
            if name != "intact":
                raise AssertionError(f"Corrupt {name} log accepted")
            print("PASS: intact log accepted")
