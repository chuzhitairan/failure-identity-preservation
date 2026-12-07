# Reproduce the MAF Go target-construction experiment

This is the initial threshold/reset experiment. The subsequent full 90-cell
enumeration is separately documented in `artifact/focused-followup/README.md`;
its raw runs do not replace this initial receipt.

1. Check out `microsoft/agent-framework-go` at
   `86079f91803314c1f3a6bbc249b6f3ed0c933854` in a disposable worktree.
2. From that checkout, apply
   `artifact/repairs/maf-go-target-construction-projection.patch`.
3. Copy
   `artifact/probes/target-construction-validation/maf_go_target_projection_validation_test.go`
   to
   `agent/harness/toolautocall/target_projection_validation_test.go`.
4. Run `gofmt` on the copied test, then execute:

```powershell
go test ./tool/mcptool ./agent/harness/toolautocall -run "TestCallPreservesMCPErrorResult|TestTargetProjection" -count=1 -v
go test ./tool/mcptool ./agent/harness/toolautocall -count=1
```

The first command checks the pinned wrapper contract, target projection,
budgets 0/1/3, success behavior, and the success-reset sequence. The second
command runs both complete native packages. No provider or model API is used.
