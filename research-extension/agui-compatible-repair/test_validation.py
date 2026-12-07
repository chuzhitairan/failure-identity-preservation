from copy import deepcopy
import json
from pathlib import Path
import unittest
from validate import check_native, validate

OUT = Path(__file__).resolve().parent / "results/run-2"


class Tests(unittest.TestCase):
    def test_saved_receipts(self):
        self.assertEqual(validate()["status"], "PASS")

    def test_mutations_rejected(self):
        receipts = [json.loads((OUT / f).read_text(encoding="utf-8")) for f in
                    ("native.json", "schema.json", "pytest-original.json", "pytest-candidate.json")]
        def remove_cell(v):
            v[0]["cells"].pop()
        def fake_empty_recovery(v):
            row = next(r for r in v[0]["cells"] if r["id"] == "empty-empty")
            row["observations"]["candidate"]["states"][0]["bedrock"]["toolResult"]["status"] = "error"
        def fake_schema(v):
            v[1]["counts"]["historical"]["invalid"] = 0
        def delete_native_test(v):
            v[3]["events"] = v[3]["events"][3:]
        def swap_input(v):
            v[0]["cells"][0]["observations"]["candidate"]["wire"][0]["toolCallId"] = "other"
        for mutate in (remove_cell, fake_empty_recovery, fake_schema, delete_native_test, swap_input):
            with self.subTest(mutate=mutate.__name__):
                changed = deepcopy(receipts)
                mutate(changed)
                with self.assertRaises(AssertionError):
                    check_native(*changed)


if __name__ == "__main__":
    unittest.main()
