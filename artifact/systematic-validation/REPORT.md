# Systematic failure-status validation

## Purpose

This bounded experiment tests whether the evidence procedure can move beyond
one hand-written negative example per implementation. It does not claim a new
bug detector. The strongest simple baseline remains a direct assertion on the
target control channel.

## Generated spaces

### Mastra

The generator crosses three source statuses (`true`, `false`, omitted), three
content classes (empty, diagnostic, success-like words), and two current
configurations (`throw`, explicit `return`). It executes:

- 18 cells on current `@mastra/mcp` 1.17.3;
- 9 cells on historical 1.12.0;
- 9 cells on historical 1.12.0 after the recorded status-only mapper edit.

All 36 cells match their declared reference, but those references have different
roles. Current default and the status-edited historical build are checked
against host-policy behavior; explicit return is checked against its declared
responsibility transfer; unedited 1.12.0 is checked against the observed loss
mechanism and therefore reproduces a defect rather than demonstrating contract
compliance. Each mode/build slice contains three `isError=true` inputs. Current
default and edited 1.12.0 reject those three; explicit return resolves its three
failed envelopes; unedited 1.12.0 resolves all nine status/content combinations.

### Microsoft Agent Framework Go

The generator enumerates every non-empty success/failure sequence of length
one through four (30 sequences) at error-budget thresholds 0, 1, and 3. The 90
cells run once against the pinned mapper and once after the recorded real-source
intervention, for 180 native condition executions.

- Baseline: 90/90 cells match the observed reference that in-band MCP failures
  do not advance the host error budget.
- Intervened: 90/90 cells match the documented consecutive-error model,
  including reset on success.
- Consumer outcome changes in 39/90 sequence/threshold cells.
- Of the 90 cells, 78 contain at least one failure. The intervention changes the
  final stop/continue decision in 26, 12, and 1 cells at limits 0, 1, and 3;
  another 0, 14, and 25 failure-containing cells have the same final decision.
  Equal final decisions do not imply identical counters or traces.

## Result

The full experiment comprises 216 native condition executions and zero external
API calls. A direct target assertion remains sufficient to flag each affected
status cell. The incremental evidence is instead:

1. content does not control the outcome;
2. explicit transfer configuration is separable from preservation;
3. the same mapper omission changes a stateful consumer over a complete bounded
   sequence space; and
4. the status-only source intervention matches an independently specified
   reference model, rather than merely flipping one curated example.

The machine-readable summary is `RESULTS.json`; raw outputs and the generated
matrix are retained under `raw/` and `generated/`.
