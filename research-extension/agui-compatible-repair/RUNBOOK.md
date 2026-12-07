# Recompute or rerun the bounded follow-up

No model/API credentials. Use Python dependencies matching native.json and pinned
MAF checkout; pytest 9.1.1 and pytest-asyncio 1.4.0 were supplied from a local test
environment. The recorded package versions are evidence, not a complete resolver
lock. Node 24.19.0 and Zod 3.25.67 were used for the TS schema.

Saved-output checks (standard-library Python):

```powershell
python validate.py
python -m unittest discover -s . -p 'test_*.py' -v
```

Fresh execution; use a **new**, nonexisting result directory:

```powershell
& '<maf-python>' run_study.py --maf-repo '<maf-checkout>' --agui-repo '<agui-git-repository>' --output '<new-results>'
node schema_check.mjs '<new-results>' '<zod-package-directory>'
& '<maf-python>' run_native_tests.py --repo '<maf-checkout>' --results '<new-results>' --pytest-tools '<pytest-and-plugin-directory>' --variant original
& '<maf-python>' run_native_tests.py --repo '<maf-checkout>' --results '<new-results>' --pytest-tools '<pytest-and-plugin-directory>' --variant candidate
```

The MAF checkout must be clean at the pin; AG-UI files are read directly from git
objects at the recorded pin. Inputs and native sources are checked against their
fixed versions. The test harness compiles source edits into isolated modules;
it does not patch the checkout or installed dependencies. Sources copied into
the results directory retain their first-party notices.

The archive includes the corresponding MAF and AG-UI license files under
`research-extension/contract-guided-checks/human-review-v2/sources/maf/LICENSE`
and `sources/agui/LICENSE`, respectively (the latter shares the same prefix).

Generated metadata.mjs/types.mjs contain machine-local resolved dependency URLs.
They are transient and excluded from the anonymous package; schema_check.mjs
recreates them from the unchanged pinned TypeScript files. Both receipts and the
transform are retained. The initial failed run is described in EXECUTION-NOTES;
it is not counted among successful results. The candidate patch has not been
submitted upstream and does not guarantee production safety.
