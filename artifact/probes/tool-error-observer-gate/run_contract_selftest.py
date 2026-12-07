from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TEST_FILE = HERE / "tests" / "test_observer_contract.py"

spec = importlib.util.spec_from_file_location("observer_contract_selftest", TEST_FILE)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Cannot load {TEST_FILE}")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

tests = [
    value
    for name, value in vars(module).items()
    if name.startswith("test_") and callable(value)
]
for test in tests:
    test()

print(f"PASS: {len(tests)} observer-contract tests")
