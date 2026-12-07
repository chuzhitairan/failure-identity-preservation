# Focused follow-up: connected controls and wrapper-compatible projection

This finite follow-up was specified in `PLAN.json` before execution on
2026-09-16. Selection used known probe scopes and available environments, not
an independent or representative sample. The purpose is to close a specific
missing connection and compare two intervention locations, not find new bugs.

## Results and scope

- Go target-construction projection: all 90 existing sequence/limit conditions
  match the wrapper intervention's stopping point and final-provider-turn
  observation. Changes from the saved original implementation are 26/12/1 at
  limits 0/1/3. These are separate new runs; the historical 216-run receipt
  remains unchanged. Counters are not independently traced in every cell.
- FC1: AG-UI loader output is passed directly into the Anthropic request mapper.
  Failure yields `is_error=true`; success with the same text yields false;
  erasing the intermediate outcome yields false. Text and call ID are held.
  This adds a connected execution for the P4-09 scope without replacing its
  historical disconnected receipt. No model call is made.
- FC2: native Go error/success at limits 0/1 executes the real auto-call policy
  on unmodified source. Failure stops at limit 0, so target state is not observed
  at the later provider hook in that cell. Failure at limit 1 continues with
  `Error` populated; both successes continue with `Error=nil`. All four cells
  also pass after target projection as regression checks.
- The pinned wrapper contract tests and both full Go native packages pass.
  Wrapper source hashes are identical before/after; only `autocall.go` changes.

These checks do not establish all 31 comparison records as conforming, validate
all four descriptive designs, settle the interpretation of Go's budget contract,
or test multi-tool iterations. They establish the declared observations for
two selected preservation scopes and one compatible intervention.

## Exact implementation anchors

Go revision: `86079f91803314c1f3a6bbc249b6f3ed0c933854`.
The registered mapper is invocation classification and
`createFunctionResultContent` in `agent/harness/toolautocall/autocall.go`;
the consumer is the same module's consecutive-error budget. FC2 uses native
`functool` errors already assigned to that channel, so it needs no cross-type
MCP correspondence. The tested target patch is
`artifact/repairs/maf-go-target-construction-projection.patch`.

PydanticAI distribution version: 2.40.0; AG-UI protocol 0.1.22; Anthropic 1.4.0.
The actual installed source has `AGUIAdapter.load_messages` at
`pydantic_ai/ui/ag_ui/_adapter.py:396`, the ToolReturnPart construction at
547--552, and the request consumer's
`is_error=request_part.outcome == 'failed'` at
`pydantic_ai/models/anthropic.py:2184`. The lockfile is
`artifact/environments/pydantic-ai/uv.lock`; it fixes the distribution artifacts.
The status-erasure condition deliberately changes the loaded outcome, while the
failure and success conditions pass the actual loaded request unchanged.

## Reproduce

From the artifact root, with the locked PydanticAI environment:

```powershell
python artifact/focused-followup/pydantic_connected_probe.py --output artifact/focused-followup/raw/pydantic-connected.json
```

For Go, create a disposable checkout at the revision above and copy these tests
into `agent/harness/toolautocall/` (names must end in `_test.go`):

1. `artifact/focused-followup/native_go_control_test.go`
2. `artifact/systematic-validation/adapters/maf_go_systematic_test.go`
3. `artifact/probes/target-construction-validation/maf_go_target_projection_validation_test.go`

Run FC2 **before applying the patch**:

```powershell
python scripts/run_focused_go_followup.py native --checkout <checkout> --go <go.exe>
```

Apply the supplied target-construction patch in the disposable checkout, then:

```powershell
python scripts/run_focused_go_followup.py target --checkout <checkout> --go <go.exe>
python scripts/validate_focused_followup.py
python scripts/test_focused_followup_guards.py
```

The runner disables Go module downloads; prepare dependencies first if needed.
This follow-up used Go 1.26.5 on Windows/amd64 and Python 3.12.14, not the older
toolchain named in the initial experiment runbook. It uses no model/provider
credentials. All conditions and package tests completed successfully. One initial
PydanticAI launch was blocked before imports by sandbox DLL access; rerunning
with local runtime access succeeded. A first runner command used an unsupported
`--phase` option and exited before running tests; the documented positional
argument invocation is the executed command. Neither startup attempt is counted
as a tested condition or omitted experimental failure.

`raw/` contains native outputs and command/hash metadata; `RESULTS.json` is
recomputed from these outputs. The validator compares all 90 cell identities and
observations against the frozen matrix and saved wrapper/original runs, checks
source/command hashes, and verifies all seven control conditions. Its tests
reject a disconnected mapper record, a status-insensitive request result, and
a missing successful control. Saved-output validation is not a fresh native run.
