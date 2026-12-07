import copy
import unittest
from validate_focused_followup import BASE, read, check_pydantic, check_native, validate


class Guards(unittest.TestCase):
    def test_saved_observations(self):
        self.assertEqual(validate()["go_target_cells"], 90)

    def test_disconnected_mapper_rejected(self):
        result = copy.deepcopy(read(BASE / "raw/pydantic-connected.json"))
        result["rows"][0]["actual_mapper_output_used"] = False
        with self.assertRaises(AssertionError):
            check_pydantic(result)

    def test_insensitive_consumer_rejected(self):
        result = copy.deepcopy(read(BASE / "raw/pydantic-connected.json"))
        result["rows"][2]["request_block"]["is_error"] = True
        with self.assertRaises(AssertionError):
            check_pydantic(result)

    def test_missing_success_rejected(self):
        log = (BASE / "raw/native-go-control.log").read_text(encoding="utf-8")
        log = "\n".join(line for line in log.splitlines() if "FOCUSED_CONTROL failed=false limit=1" not in line)
        with self.assertRaises(AssertionError):
            check_native(log)


if __name__ == "__main__":
    unittest.main()
