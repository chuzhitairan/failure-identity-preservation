# MAF Go Native Consecutive-Error Counter Traces (Camera-Ready Addition)

This experiment directly instruments `errCount` inside `agent/harness/toolautocall/autocall.go`
at the pinned revision `86079f91803314c1f3a6bbc249b6f3ed0c933854` using a read-only
package-internal hook (`autocall-counter-trace.patch`). When `consecutiveErrorTraceHook` is
`nil`, control flow and outputs are completely unchanged; both unmodified (`original`) and
`target_edit` builds pass the full native `./tool/mcptool` and `./agent/harness/toolautocall`
test suites.

## What Was Measured

All 90 frozen sequence–limit combinations (30 non-empty `F`/`S` sequences of length 1–4 across
error limits 0, 1, and 3) were traced natively across all three implementations (270 traced
executions total):

1. **`original`**: unmodified mapper + read-only trace hook.
2. **`wrapper_edit`**: `artifact/repairs/maf-go-mcp-inband-error.patch` + read-only trace hook.
3. **`target_edit`**: `artifact/repairs/maf-go-target-construction-projection.patch` + read-only trace hook.

## Key Directly Observed Results

- **100% agreement with stopping points and recurrence**: Across all 270 native executions,
  observed stopping points match the frozen 90-cell matrix and every non-stopping step matches
  the consecutive-error recurrence.
- **Identical final decisions conceal native state divergence**: Across all 39 failure-containing
  combinations where both original and intervened runs continue to completion, **all 39** diverge
  in native `errCount` on at least one step: **21** end with a nonzero final counter (`1`–`3` vs
  `0`), while **18** end with a success `S` that resets `errCount` back to `0` after an earlier
  nonzero peak (e.g., `F-F-S` at limit 3 traces `[1, 2, 0]` vs `[0, 0, 0]`).
- **Reviewer-requested reset example (`F-S-F-F`, limit 3)**: Both `wrapper_edit` and `target_edit`
  natively trace `[1, 0, 1, 2]` while `original` traces `[0, 0, 0, 0]`; all three continue.
- **Stopping-path distinction (`F-S-F-F`, limit 1)**: Both interventions stop on call 4 after
  resetting on call 2, via distinct native paths: `wrapper_edit` short-circuits in
  `processFunctionCalls` (`short_circuit_exception`, `errCount = 1` before increment), whereas
  `target_edit` increments in `updateConsecutiveErrorCountOrThrow` (`threshold_exceeded`,
  `errCount = 2 > 1`).

## Reproduce and Validate

To validate saved outputs offline:

```powershell
python scripts/validate_go_counter_trace.py
```

To rerun natively on a local checkout of `microsoft/agent-framework-go` pinned to
`86079f91803314c1f3a6bbc249b6f3ed0c933854` (Go 1.26.5):

1. **First-time prerequisite (populate Go module cache once).** Because `run_go_counter_trace.py`
   enforces `GOPROXY=off` and `GOSUMDB=off` during execution so runs make no network calls,
   first download Go module dependencies inside the pinned upstream checkout into your
   `GOMODCACHE`:

   ```powershell
   git clone https://github.com/microsoft/agent-framework-go.git <path-to-agent-framework-go>
   git -C <path-to-agent-framework-go> checkout 86079f91803314c1f3a6bbc249b6f3ed0c933854
   Push-Location <path-to-agent-framework-go>
   & <path-to-go.exe> mod download
   Pop-Location
   ```

2. **Execute all 270 native traced runs offline** using the same `GOMODCACHE` (inherited from
   your environment by default, or pass `--go-mod-cache <path>` explicitly if you populated a
   custom module cache):

   ```powershell
   python scripts/run_go_counter_trace.py --source-repo <path-to-agent-framework-go> --go <path-to-go.exe>
   python scripts/validate_go_counter_trace.py
   ```
