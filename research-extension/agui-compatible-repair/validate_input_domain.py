"""Check Table VIII-B against existing receipts; do not run framework code."""
import hashlib
import json
from pathlib import Path

from validate import validate

ROOT = Path(__file__).resolve().parent
PACKET = ROOT.parent / "contract-guided-checks/human-review-v2"


def main():
    validate()
    native = json.loads((ROOT / "results/run-2/native.json").read_text(encoding="utf-8"))
    manifest = json.loads((PACKET / "SOURCE-MANIFEST.json").read_text(encoding="utf-8"))
    wanted = [
        "sources/maf/python/packages/core/agent_framework/_types.py",
        "sources/maf/python/packages/bedrock/agent_framework_bedrock/_chat_client.py",
        "sources/agui/docs/concepts/messages.mdx",
    ]
    sources = {}
    for name in wanted:
        entry = next(row for row in manifest if row["path"] == name)
        raw = (PACKET / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == entry["sha256"], name
        sources[name] = raw.decode("utf-8")
    for entry in native["loaded_sources"]:
        name = "sources/maf/" + entry["path"]
        if name in sources:
            assert hashlib.sha256((PACKET / name).read_bytes()).hexdigest() == entry["pinned_sha256"]
    assert "exception: str | None = None" in sources[wanted[0]]
    assert '"status": "error" if content.exception else "success"' in sources[wanted[1]]
    assert "error?: string" in sources[wanted[2]]
    schema_source = (ROOT / "results/run-2/pinned/types.ts").read_text(encoding="utf-8")
    assert "error: z.string().optional()" in schema_source
    checked = 0
    for error, status in [(None, "success"), ("", "success"), ("permission denied", "error")]:
        rows = [row for row in native["cells"] if row["source_exception"] == error]
        assert len(rows) == 2
        for row in rows:
            result = row["observations"]["candidate"]
            wire, state = result["wire"][0], result["states"][0]
            assert ("error" in wire) == (error is not None)
            assert wire.get("error") == state["exception"] == error
            assert state["bedrock"]["toolResult"]["status"] == status
            checked += 1
    print(json.dumps({"status": "PASS", "table_rows": 3, "saved_native_cells": checked,
                      "source_hashes_checked": len(wanted), "new_framework_executions": 0,
                      "empty_message_contract": "not separately specified in inspected documentation"}))


if __name__ == "__main__":
    main()
