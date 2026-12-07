# Execution-scope correction — 2026-09-16

This amendment supersedes the blanket claims that all 39 retained paths were
closed-loop executions and that all 31 historical LEGAL records were verified
conforming paths. It does not alter original receipts, frozen labels, revisions,
or the eight affected-path experiments.

## What was wrong

The former coverage generator inferred consumer execution from a PASS receipt
and a nonempty registered consumer field. Neither establishes execution of that
consumer. Probe fields such as `downstream_owner` and `downstream_status` can be
computed by the study harness rather than emitted by a framework policy.

An AI-assisted review in a separate, same-model context inspected all 31 probe
and receipt pairs without access to earlier self-review ratings. The authoring
agent checked the reported gaps and reconciled missing sources. This is a
post hoc code/evidence audit, not an independent human replication or a new
framework experiment. The model's rating is not a validation result.

## Current scope

`data/current/consumer-execution-audit.csv` records each path's scope, probe and
limitation. `artifact/protocol/CONFORMING-EVIDENCE-COVERAGE.json` joins those
judgments to the original receipt locators and mapper-design labels.

| Evidence scope | Records | Interpretation |
|---|---:|---|
| DOWNSTREAM_EXECUTED | 8 | Recorded chain includes downstream execution; this alone is not a new formal conformance verdict |
| PARTIAL_DOWNSTREAM | 4 | P5-05 and P6-01/02/03 execute a retry/failure policy, not every registered component |
| TARGET_ONLY | 17 | Target construction, exception generation or state inspection; no registered downstream consumer |
| UNCONFIRMED | 2 | P2-09 endpoint is imprecise; P4-09 executes two components separately, not as the registered chain |

P5-01 runs a real StateGraph/ToolNode loop, but its scripted model branches on
message presence rather than error status. P5-07 observes a provider result
block rather than the ledger's ToolMessage; P7-02 observes an MCP result dict
rather than the registered FunctionResponse. These limitations remain explicit.

The 10/8/10/3 design categories describe source/probe-based mapper actions. They
do not establish correctness of 31 consumer paths. The separate first-party
test inventory (12/13/5/1) also does not measure study consumer execution.

## Packaging and validation changes

The previous archive omitted `maf_runner.py` and `langchain_runner.py`, imported
by its census runners. The original files are now included without substantive
changes; their local dependency `observer_contract.py` was already packaged.
They make the saved P2-01/P2-04/P5-01 chains inspectable, not newly executed.
The archive guard now requires those local dependencies. Third-party dependency
installation remains separate, as described in the rerun guide.

The Go matrix validator now checks unique cell IDs, sequence and threshold
against each declaration, plus test completion. Saved native outputs are not
edited. Its observed outcomes are stopping points and final decisions; counter
values in the explanatory recurrence are model-derived, not recorded traces
for all 90 cells.

## Historical review provenance

The archive contains a second 60-row label set and a template that omits author
labels and totals. It does not identify the labeler or independently document
blinding. Until provenance is supplied, the paper treats these as recorded
second-pass judgments, not verified independent human review. The historical
kappa values concern those labels and do not validate this new scope audit.

Historical file names and labels (`LEGAL`, `conforming`, `closed-loop`) are
retained for traceability. This amendment and the new coverage audit govern the
current manuscript's interpretation. No new denominator of fully conforming
paths is asserted, and no newly found code is counted as a new execution.
