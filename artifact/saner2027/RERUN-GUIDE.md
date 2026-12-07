# Verification and native reruns

Run `validate-core.ps1` before regenerating anything. It verifies the delivered
files and their references. `scripts/audit_packaged_evidence.py` checks the
saved observations by recomputing the bounded matrix and three validation
receipts in a disposable copy. It requires Python 3.12 and jsonschema 4.26.0;
it needs neither framework installations nor network access.

Native executions are separate from those checks. Dependencies and pinned
upstream repositories are not vendored. Install them in disposable environments;
setup can require downloads, but probes make no external model/provider calls.
Save new outputs outside the archive, so its integrity manifest remains valid.
Historical reports retain their original labels, dates, and laboratory commands;
the instructions below take precedence as the archive entry point.

## Python mapper interventions

The nine original environment directories contain `pyproject.toml` and `uv.lock`,
not installed environments. Use `uv sync --frozen --python 3.12` inside the
chosen directory. The following commands assume its interpreter is on PATH and
the current directory is the extracted archive root:

```powershell
# Environment: artifact/environments/maf-agui-provider
python artifact/probes/minimal-repair-validation/python_repair_validation.py maf-python --output <new-output-directory>/maf-python.json
# Environment: artifact/environments/google-adk
python artifact/probes/minimal-repair-validation/python_repair_validation.py google-adk --output <new-output-directory>/google-adk.json
# Environment: artifact/environments/llamaindex
python artifact/probes/minimal-repair-validation/python_repair_validation.py llamaindex --output <new-output-directory>/llamaindex.json
```

Replace angle-bracket placeholders with real paths. The probe loads the installed
source, constructs modified sibling modules in memory, and reports both original
and intervened conditions; it does not overwrite the installed packages. Compare
semantic fields with `artifact/runs/minimal-repair-validation/raw/`. Dependency
paths and timings need not be byte-identical in a new environment.

For the broader historical path audit, `artifact/probe-execution-plan.csv` maps
each path to its environment, probe, and case/test names. Original probe sources
and two documented portable variants are included. Some historical drivers
assume laboratory checkout paths: they are provenance, not a one-command
portable rerun. The first clean-run receipts are independently inspectable via
`formal_clean_locator`; the second-environment summary links six additional
receipts. Its historical local orchestration command is not a packaged runner.

## MAF Go: keep the two edits separate

Use Go 1.26.0 and separate disposable checkouts at revision
`86079f91803314c1f3a6bbc249b6f3ed0c933854` of
`https://github.com/microsoft/agent-framework-go`.

For the wrapper experiment, copy
`artifact/probes/minimal-repair-validation/maf_go_repair_validation_test.go`
into `agent/harness/toolautocall/` in a checkout. With `EXPECT_PATCHED=0`, run
`go test ./agent/harness/toolautocall -run '^TestRepairValidation' -count=1 -v`.
Apply `artifact/repairs/maf-go-mcp-inband-error.patch`, set `EXPECT_PATCHED=1`,
and rerun. Commands run at the checkout root; patch/probe paths refer to the
archive. The full 90-condition enumeration uses its separate adapter and
required environment variables in `artifact/systematic-validation/RUNBOOK.md`.

For the target-construction alternative, use a fresh checkout without the wrapper
patch. Apply `artifact/repairs/maf-go-target-construction-projection.patch` and
copy `artifact/probes/target-construction-validation/maf_go_target_projection_validation_test.go`
into `agent/harness/toolautocall/`. Run:

```powershell
go test ./tool/mcptool ./agent/harness/toolautocall -run 'TestCallPreservesMCPErrorResult|TestTargetProjection' -count=1 -v
go test ./tool/mcptool ./agent/harness/toolautocall -count=1
```

Compare these initial checks with `artifact/target-construction-validation/raw/`.
The separate full 90-condition target-projection follow-up, including native
error/success controls, is reproduced by `artifact/focused-followup/README.md`.
The camera-ready native consecutive-error counter traces (270 runs across
`original`, `wrapper_edit`, and `target_edit` using a read-only `autocall.go`
hook) are reproduced by `artifact/go-counter-trace/README.md`. Because the runner
sets `GOPROXY=off`, first populate `GOMODCACHE` once inside the pinned upstream
checkout (`go mod download`), then invoke the runner with the same `GOMODCACHE`
(inherited by default, or passed via `--go-mod-cache <path>`):

```powershell
# One-time dependency download in the pinned agent-framework-go checkout:
Push-Location <pinned-agent-framework-go>; & <go.exe> mod download; Pop-Location

# Offline native trace execution and validation:
python scripts/run_go_counter_trace.py --source-repo <pinned-agent-framework-go> --go <go.exe>
python scripts/validate_go_counter_trace.py
```

## BeeAI and the later reuse study

The BeeAI revision is in `protocol/independent-replication-extension-freeze.json`.
Place that checkout at `<archive-root>/.tmp/extension-beeai` because the retained
TypeScript probe uses explicit relative imports. Install the checkout's locked
dependencies with `yarn install --immutable` in its `typescript` directory.
From there, run `yarn tsx <absolute-archive-path>/artifact/extension/probes/beeai_mcp_public_entry_probe.ts`.
Set `OUTPUT_PATH` to a new JSON output and `BEEAI_SOURCE_PATCHED=0` for baseline.
In a separate copy at the same location, apply
`artifact/extension/patches/beeai-typescript-mcp-error-projection.patch`, set
`BEEAI_SOURCE_PATCHED=1`, and rerun. The fixed relative import layout is an
explicit setup requirement, not automatic source discovery.

For Semantic Kernel, Agno, and the historical/current Mastra contrast, use
`artifact/reuse-validation/RUNBOOK.md`. Replace its `.venv/Scripts/python.exe`
with the Python interpreter containing jsonschema. The accompanying validators
recompute evidence from saved outputs; they do not execute the native adapters.

## Figures and Paper Availability

Vector figures (`paper/figures/operational-model.pdf`, `study-design.pdf`, and
`maf-go-error-budget-trace.pdf`) can be regenerated directly from the frozen data
and native Go traces via `python scripts/make_paper_figures.py`. In accordance
with IEEE conference article-sharing policies, the accepted manuscript PDF and
full LaTeX prose are intentionally not hosted in this public GitHub artifact.
