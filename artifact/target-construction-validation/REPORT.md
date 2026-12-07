# MAF Go target-construction projection validation

Historical initial experiment. Its scope statements describe those runs only.
For the subsequent 90-cell enumeration and connected controls, see
`artifact/focused-followup/README.md`; original receipts below are unchanged.

## Question

Can the composed MAF Go path preserve `mcpWrapper.Call`'s pinned local convention—returning a nil Go error while retaining the complete MCP result—and still restore the host failure state consumed by the auto-call error budget?

## Frozen subject and change

- Repository: `microsoft/agent-framework-go`
- Revision: `86079f91803314c1f3a6bbc249b6f3ed0c933854`
- Production file changed for the experiment: `agent/harness/toolautocall/autocall.go`
- Probe: `artifact/probes/target-construction-validation/maf_go_target_projection_validation_test.go`
- Experimental patch: `artifact/repairs/maf-go-target-construction-projection.patch`

The patch leaves `mcpWrapper.Call` unchanged. During `FunctionResultContent` construction, the experimental helper `mcpInBandExecutionError` inspects the raw `mcp.CallToolResult` already retained by the wrapper and sets `FunctionResultContent.Error` when `IsError` is true. This is a mechanism-validating alternative, not a proposed merge-ready repair: the generic auto-call package gains an MCP-specific dependency that a production design may avoid through a narrower interface.

## Results

At the frozen revision with the experimental patch:

1. The pinned wrapper test `TestCallPreservesMCPErrorResult` passes.
2. A failed MCP result returns a nil Go error, retains the raw `CallToolResult`, and retains `IsError=true`.
3. The target-construction path populates the host error state. With limits 0, 1, and 3, consecutive failures stop after 1, 2, and 4 attempts, respectively.
4. A successful result at limit 0 continues with a nil host error.
5. In the sequence failure–success–failure, the success resets the consecutive-failure state and execution continues; adding one more failure stops the run at limit 1.
6. The full native packages `./tool/mcptool` and `./agent/harness/toolautocall` pass.

This targeted experiment did not repeat the primary intervention's full 90-cell
enumeration. It covered the public path, the three consecutive-failure thresholds,
the two registered reset sequences, a success at limit zero, and both native
packages.

The experiment therefore resolves the local-contract tension identified in the paper: restoring budget semantics does not require changing the wrapper's nil-error behavior. It strengthens location and repair-feasibility evidence for the composed path, while leaving production design and broader regression safety out of scope.

## Executed commands

```powershell
go test ./tool/mcptool ./agent/harness/toolautocall -run "TestCallPreservesMCPErrorResult|TestTargetProjection" -count=1 -v
go test ./tool/mcptool ./agent/harness/toolautocall -count=1
```

See `RESULTS.json` and `raw/go-test-targeted.txt` for the reported observations.
