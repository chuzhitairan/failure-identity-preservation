# Systematic validation runbook

The retained results can be regenerated and checked without external model or
provider calls.

## Generate and validate declarations

```powershell
.venv/Scripts/python.exe scripts/generate_systematic_failure_matrix.py
.venv/Scripts/python.exe scripts/validate_systematic_failure_matrix.py
```

## Mastra native executions

Create clean current and historical package environments using the versions in
`artifact/reuse-validation/RUNBOOK.md`. Run
`adapters/mastra_matrix_probe.mjs` against each package. For the intervened
historical cell, apply
`artifact/reuse-validation/mastra-1.12.0-status-intervention.patch` to a clean
1.12.0 package entry before running the same adapter.

## MAF Go native executions

At commit `86079f91803314c1f3a6bbc249b6f3ed0c933854`, copy
`adapters/maf_go_systematic_test.go` into `agent/harness/toolautocall/` (its
declared package is `toolautocall_test`). Set `FAILURE_MATRIX_JSON` to the
absolute path of `artifact/systematic-validation/generated/matrix.json`, set
`EXPECT_PATCHED=0`, and run
`go test ./agent/harness/toolautocall -run '^TestSystematicFailureSequences$' -count=1 -v`.
Then apply the same three-line status intervention used by
the main study to `tool/mcptool/mcp.go`, set `EXPECT_PATCHED=1`, and rerun the
same command. Preserve the two logs as
`raw/maf-go-baseline.log` and `raw/maf-go-intervened.log`.

The validator parses the `MATRIX_RESULT` records, checks all 216 cells against
the generated reference semantics, and writes `RESULTS.json`.
